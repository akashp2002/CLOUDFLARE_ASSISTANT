"""
Phase 7: Cross-encoder reranking
------------------------------------
Takes the candidate chunks from Phase 6's hybrid retrieval and re-scores them
using a cross-encoder model (BAAI/bge-reranker-v2-m3), which reads the query
and each chunk TOGETHER (unlike the bi-encoder used for vector search, which
scores them separately). This is slower but far more precise, so we only run
it on the small shortlist hybrid retrieval already narrowed things down to --
not the full 290-chunk corpus.

Install first:
    pip install FlagEmbedding
"""

import hashlib
import json
import os
from pathlib import Path

from rag.retrieval import HybridRetriever
from rag.text import contextual_text
from FlagEmbedding import FlagReranker
from langsmith import traceable

RERANK_CANDIDATES = 15   # how many chunks to pull from hybrid retrieval before reranking
FINAL_TOP_N = 3          # how many reranked chunks to keep for the LLM (Phase 8)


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
        model_name: str = "BAAI/bge-reranker-base",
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
            # RERANK_DEVICE pins the device ("cpu", "cuda"); unset lets FlagEmbedding choose.
            device = os.environ.get("RERANK_DEVICE") or None
            self.reranker = FlagReranker(model_name, use_fp16=False, devices=device)
            print("Cross-encoder reranker ready.\n")
        else:
            self.reranker = None
            print("Cross-encoder reranker disabled (passing hybrid results directly).\n")

        self.score_cache = None
        if self.enabled and score_cache_path:
            namespace = f"{model_name}|max_length={getattr(self.reranker, 'max_length', 'default')}|normalize"
            self.score_cache = RerankScoreCache(score_cache_path, namespace)
            print(f"Rerank score cache: {len(self.score_cache.scores)} scores loaded from {score_cache_path}")

    @traceable(name="retrieve_and_rerank", run_type="chain")
    def retrieve_and_rerank(self, query: str, top_n: int = FINAL_TOP_N) -> list[dict]:
        # Step 1: get a shortlist of candidates from hybrid retrieval (fast, approximate)
        candidates = self.hybrid_retriever.hybrid_search(query, top_k=max(RERANK_CANDIDATES, top_n))

        if not candidates or not self.enabled or self.reranker is None:
            return candidates[:top_n]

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
        return reranked[:top_n]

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