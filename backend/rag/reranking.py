"""
Phase 7: Cross-encoder reranking
------------------------------------
Takes the candidate chunks from Phase 6's hybrid retrieval and re-scores them
using a cross-encoder model (BAAI/bge-reranker-base), which reads the query
and each chunk TOGETHER (unlike the bi-encoder used for vector search, which
scores them separately). This is slower but far more precise, so we only run
it on the short list hybrid retrieval already narrowed things down to.

Reranking is the slowest retrieval step, so its cost is configurable and
measured (README, "Reranker latency"):
  RERANK_CANDIDATES  hybrid candidates to rerank (default 8)
  RERANK_MAX_LENGTH  tokens per query+passage pair (default 512)
  RERANK_INT8        "1" quantizes the model's linear layers to int8 (CPU only)
"""

import hashlib
import json
import os
import time
from pathlib import Path

import torch
from langsmith import traceable
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from rag.retrieval import HybridRetriever, trace_hit
from rag.text import contextual_text

RERANK_MODEL = "BAAI/bge-reranker-base"
# 8 candidates score the same as 15 on the eval set at half the cost.
RERANK_CANDIDATES = int(os.environ.get("RERANK_CANDIDATES", "8"))
RERANK_MAX_LENGTH = int(os.environ.get("RERANK_MAX_LENGTH", "512"))
RERANK_INT8 = os.environ.get("RERANK_INT8", "0").strip().lower() in {"1", "true", "yes"}
FINAL_TOP_N = 3          # how many reranked chunks to keep for the LLM (Phase 8)


class CrossEncoder:
    """
    Scores (query, passage) pairs with a sequence-classification cross-encoder.
    Same scores as FlagEmbedding's FlagReranker (within 1e-6) at about half
    its CPU time, with control over input length and int8 quantization.
    """

    def __init__(self, model_name: str = RERANK_MODEL, max_length: int = RERANK_MAX_LENGTH,
                 int8: bool = RERANK_INT8, device: str | None = None):
        self.model_name = model_name
        self.max_length = max_length
        self.int8 = int8
        if device is None:
            device = os.environ.get("RERANK_DEVICE") or ("cuda" if torch.cuda.is_available() else "cpu")
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        model = AutoModelForSequenceClassification.from_pretrained(model_name).eval()
        if int8:
            # Dynamic quantization: int8 weights for the Linear layers, which
            # dominate a BERT-style model's compute. CPU-only in PyTorch.
            model = torch.quantization.quantize_dynamic(model, {torch.nn.Linear}, dtype=torch.qint8)
            device = "cpu"
        self.device = device
        self.model = model.to(device)

    @property
    def settings(self) -> str:
        """Everything that changes the scores; names the evaluation score cache."""
        return f"{self.model_name}|max_length={self.max_length}|{'int8' if self.int8 else 'fp32'}|normalize"

    @torch.inference_mode()
    def compute_score(self, pairs: list[list[str]], normalize: bool = True) -> list[float]:
        batch = self.tokenizer(
            [list(pair) for pair in pairs], padding=True, truncation="only_second",
            max_length=self.max_length, return_tensors="pt",
        ).to(self.device)
        logits = self.model(**batch).logits.view(-1).float()
        return (torch.sigmoid(logits) if normalize else logits).cpu().tolist()


def passage_with_header(payload: dict) -> str:
    """The text the cross-encoder scores: header + passage (payload holds the header fields)."""
    return contextual_text({"text": payload["text"], "metadata": payload})


class RerankScoreCache:
    """
    Cross-encoder scores keyed by (model, settings, query, passage). The model
    is deterministic, so a cached score is the score the model would return;
    only pairs not in the cache are scored. Used by offline evaluation (CI
    runs on CPU, where scoring every pair takes over an hour), never by the
    API. Scores are rounded to 6 decimals, far finer than ranking differences.
    """

    def __init__(self, path: str | Path, namespace: str):
        self.path = Path(path)
        self.namespace = namespace
        data = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
        self.scores: dict[str, float] = data.get("scores", {}) if data.get("namespace") == namespace else {}
        self.hits = self.misses = 0
        self.used: set[str] = set()

    def key(self, query: str, passage: str) -> str:
        return hashlib.sha256(f"{self.namespace}\x00{query}\x00{passage}".encode()).hexdigest()[:20]

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Keep only the scores this run used, so entries for passages or
        # candidates that no longer occur don't pile up.
        kept = {key: score for key, score in self.scores.items() if key in self.used} if self.used else self.scores
        payload = {"namespace": self.namespace, "scores": dict(sorted(kept.items()))}
        self.path.write_text(json.dumps(payload, indent=0), encoding="utf-8")


class RerankingRetriever:
    def __init__(
        self,
        model_name: str = RERANK_MODEL,
        enabled: bool = True,
        hybrid_retriever: HybridRetriever | None = None,
        score_cache_path: str | Path | None = None,
    ):
        # Reuse an existing first-stage retriever (BM25 index, embedding model,
        # vector store) if one is passed, instead of loading a second copy.
        self.hybrid_retriever = hybrid_retriever or HybridRetriever()
        self.enabled = enabled

        if self.enabled:
            print(f"Loading cross-encoder reranker ({model_name})...")
            # RERANK_DEVICE pins the device ("cpu", "cuda"); unset picks CUDA if available.
            self.reranker = CrossEncoder(model_name)
            print(f"Cross-encoder reranker ready ({self.reranker.settings} on {self.reranker.device}, "
                  f"{RERANK_CANDIDATES} candidates).\n")
        else:
            self.reranker = None
            print("Cross-encoder reranker disabled (passing hybrid results directly).\n")

        self.score_cache = None
        if self.enabled and score_cache_path:
            self.score_cache = RerankScoreCache(score_cache_path, self.reranker.settings)
            print(f"Rerank score cache: {len(self.score_cache.scores)} scores loaded from {score_cache_path}")

    @traceable(name="retrieve_and_rerank", run_type="chain")
    def retrieve_and_rerank(self, query: str, top_n: int = FINAL_TOP_N, trace: dict | None = None) -> list[dict]:
        """
        Hybrid retrieval, then cross-encoder reranking. If trace is a dict, every
        stage's hits, scores and timings are recorded in it.
        """
        # Step 1: get a short list of candidates from hybrid retrieval (fast, approximate)
        hybrid = self.hybrid_retriever.hybrid_search(query, top_k=max(RERANK_CANDIDATES, top_n), trace=trace)

        if not hybrid or not self.enabled or self.reranker is None:
            if trace is not None:
                trace["reranked"] = [
                    {**trace_hit(c, None), "hybrid_rank": i, "rrf_score": round(c["rrf_score"], 4),
                     "selected": i <= top_n}
                    for i, c in enumerate(hybrid, 1)
                ][:RERANK_CANDIDATES]
                trace["reranker"] = None
            return hybrid[:top_n]
        rerank_start = time.perf_counter()

        # Only the top RERANK_CANDIDATES are reranked. If more results are asked
        # for (evaluation asks for 10), the rest follow in hybrid order.
        candidates, tail = hybrid[:RERANK_CANDIDATES], hybrid[RERANK_CANDIDATES:]

        # Step 2: build (query, chunk_text) pairs -- the cross-encoder scores each pair jointly
        # The passage is scored with its title/date/section header, so questions
        # that name an incident or date can match the right post (+4 points
        # document P@1 over scoring the bare passage).
        pairs = [[query, passage_with_header(c["payload"])] for c in candidates]

        # Step 3: get one relevance score per pair directly from the cross-encoder
        scores = self._score(pairs)

        # Step 4: attach the rerank score to each candidate and sort by it, best first
        for candidate, score in zip(candidates, scores):
            candidate["rerank_score"] = float(score)

        reranked = sorted(candidates, key=lambda c: c["rerank_score"], reverse=True)
        if trace is not None:
            hybrid_rank = {c["chunk_id"]: i for i, c in enumerate(candidates, 1)}
            trace["reranked"] = [
                {**trace_hit(c, c["rerank_score"]), "hybrid_rank": hybrid_rank[c["chunk_id"]],
                 "rrf_score": round(c["rrf_score"], 4), "selected": i <= top_n}
                for i, c in enumerate(reranked, 1)
            ]
            trace["reranker"] = {"model": self.reranker.model_name, "candidates": len(candidates), "kept": top_n}
            trace.setdefault("timings_ms", {})["rerank"] = round((time.perf_counter() - rerank_start) * 1000)
        return (reranked + tail)[:top_n]

    def _compute(self, pairs: list[list[str]]) -> list[float]:
        scores = self.reranker.compute_score(pairs, normalize=True)  # normalize -> scores in [0, 1]
        # compute_score returns a single float (not a list) for a single pair
        return [float(scores)] if isinstance(scores, (int, float)) else [float(s) for s in scores]

    def _score(self, pairs: list[list[str]]) -> list[float]:
        cache = self.score_cache
        if cache is None:
            return self._compute(pairs)
        keys = [cache.key(query, passage) for query, passage in pairs]
        missing = [i for i, key in enumerate(keys) if key not in cache.scores]
        if missing:
            for i, score in zip(missing, self._compute([pairs[i] for i in missing])):
                cache.scores[keys[i]] = round(score, 6)
        cache.used.update(keys)
        cache.misses += len(missing)
        cache.hits += len(pairs) - len(missing)
        return [cache.scores[key] for key in keys]


if __name__ == "__main__":
    retriever = RerankingRetriever()

    test_query = "How many Gbps of traffic were discarded during the Miami route leak?"
    print(f"Query: {test_query}\n")

    results = retriever.retrieve_and_rerank(test_query)
    for i, r in enumerate(results, 1):
        print(f"--- Reranked Result {i} (rerank score: {r['rerank_score']:.4f}, "
              f"original RRF score: {r['rrf_score']:.4f}) ---")
        print(f"Title: {r['payload'].get('title', '')}")
        print(f"Section: {r['payload'].get('section_heading', '')}")
        print(f"Text preview: {r['payload'].get('text', '')[:200]}...")
        print()