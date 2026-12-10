"""
heldout_retrieval.py
--------------------
Held-out check for the retrieval settings that were tuned on the benchmark:
the BM25 fusion weight, the RRF constant, the depth of each retriever's list
and the number of candidates the cross-encoder reranks. The shipped values
were chosen by looking at all 322 answerable questions, so their score on
those questions is optimistic.

This script splits the questions into two halves by source post: every
question about a post lands in the same half, so the scored half never shares
a post (and its wording) with the half used for tuning. Hand-written and
generated questions are balanced across the halves. Then, in both directions:

  1. sweep the settings grid on one half,
  2. pick the best setting by a fixed rule (highest reranked document MRR,
     then passage MRR, then the setting closest to the untuned defaults),
  3. score that setting on the other half.

The untuned starting point (equal weights, k=60, top 10 from each retriever,
15 reranked candidates) and the shipped setting are scored on each half too.

Usage (from backend/; a GPU makes the reranking sweep much faster):
    python -m evaluation.heldout_retrieval
Writes data/eval/heldout_retrieval.json.
"""

import argparse
import itertools
import json
import os
import random
import shutil
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

os.environ.setdefault("LANGCHAIN_TRACING_V2", "false")
os.environ.setdefault("LANGSMITH_TRACING", "false")

from rag.paths import EVAL_DIR  # noqa: E402

DATASET_PATH = EVAL_DIR / "eval_dataset.json"
OUTPUT_PATH = EVAL_DIR / "heldout_retrieval.json"
SCORE_CACHE_PATH = EVAL_DIR / "rerank_score_cache.json"

GRID = {
    "bm25_weight": [1.0, 1.25, 1.5, 2.0, 2.5, 3.0],  # vector weight stays 1.0
    "rrf_k": [20, 40, 60, 80],
    "depth": [10, 20],                               # results taken from each retriever
    "candidates": [5, 8, 10, 15],                    # fused results the reranker scores
}
UNTUNED = {"bm25_weight": 1.0, "rrf_k": 60, "depth": 10, "candidates": 15}
SHIPPED = {"bm25_weight": 1.5, "rrf_k": 60, "depth": 10, "candidates": 8}
FINAL_K = 10  # results scored per question, as in evaluate_retrieval


# --- split ----------------------------------------------------------------------------

def split_by_post(items: list[dict], seed: int = 7) -> dict[str, str]:
    """
    Assigns each source post to half "A" or "B". Posts are shuffled with the
    seed, then each goes to whichever half has fewer questions of its kind so
    far (posts with hand-written questions and posts with generated ones are
    balanced separately).
    """
    questions_per_post: dict[str, int] = defaultdict(int)
    hand_written_posts: set[str] = set()
    for item in items:
        questions_per_post[item["source_doc_id"]] += 1
        if item["origin"] == "hand_written":
            hand_written_posts.add(item["source_doc_id"])

    rng = random.Random(seed)
    assignment: dict[str, str] = {}
    for stratum in (sorted(hand_written_posts), sorted(set(questions_per_post) - hand_written_posts)):
        posts = list(stratum)
        rng.shuffle(posts)
        load = {"A": 0, "B": 0}
        for post in posts:
            half = min(load, key=lambda h: (load[h], h))
            assignment[post] = half
            load[half] += questions_per_post[post]
    return assignment


# --- metrics ---------------------------------------------------------------------------

def reciprocal_rank(ranked: list[str], relevant: set[str]) -> float:
    for rank, item in enumerate(ranked, 1):
        if item in relevant:
            return 1.0 / rank
    return 0.0


def score_rankings(rankings: list[tuple[dict, list[dict]]]) -> dict:
    """Document and passage metrics over (question item, final ranked results) pairs."""
    n = len(rankings)
    totals = defaultdict(float)
    for item, results in rankings:
        docs = [r["payload"].get("doc_id", "") for r in results]
        chunks = [r["chunk_id"] for r in results]
        relevant_doc = {item["source_doc_id"]}
        relevant_chunks = set(item.get("relevant_chunk_ids", []))
        totals["doc_p1"] += float(docs[:1] == [item["source_doc_id"]])
        totals["doc_mrr"] += reciprocal_rank(docs, relevant_doc)
        totals["passage_p1"] += float(bool(chunks[:1]) and chunks[0] in relevant_chunks)
        totals["passage_mrr"] += reciprocal_rank(chunks, relevant_chunks)
        totals["passage_hit5"] += float(bool(relevant_chunks & set(chunks[:5])))
    return {"n": n, **{name: round(value / n, 4) if n else None for name, value in totals.items()}}


def selection_key(config: dict, metrics: dict) -> tuple:
    """Fixed rule: document MRR, then passage MRR, then closeness to the untuned defaults."""
    distance = sum(config[name] != UNTUNED[name] for name in UNTUNED)
    return (metrics["doc_mrr"], metrics["passage_mrr"], -distance)


# --- retrieval under a setting ---------------------------------------------------------

class Sweep:
    """Runs both retrievers once per question, then fuses and reranks under any setting."""

    def __init__(self, items: list[dict], retriever, reranker):
        from rag.reranking import passage_with_header

        self.reranker = reranker
        self.passage_with_header = passage_with_header
        deepest = max(GRID["depth"])
        self.lists = {}
        for item in items:
            question = item["question"]
            self.lists[question] = (
                retriever.vector_search(question, top_k=deepest),
                retriever.bm25_search(question, top_k=deepest),
            )

    def rank(self, item: dict, config: dict) -> list[dict]:
        from rag.retrieval import reciprocal_rank_fusion

        vector, bm25 = self.lists[item["question"]]
        depth, candidates = config["depth"], config["candidates"]
        fused = reciprocal_rank_fusion(
            [vector[:depth], bm25[:depth]], k=config["rrf_k"],
            top_k=max(candidates, FINAL_K), weights=(1.0, config["bm25_weight"]),
        )
        head, tail = fused[:candidates], fused[candidates:]
        pairs = [[item["question"], self.passage_with_header(c["payload"])] for c in head]
        scores = self.reranker._score(pairs)
        reranked = [c for _, c in sorted(zip(scores, head), key=lambda pair: pair[0], reverse=True)]
        return (reranked + tail)[:FINAL_K]

    def evaluate(self, items: list[dict], config: dict) -> dict:
        return score_rankings([(item, self.rank(item, config)) for item in items])


def configs() -> list[dict]:
    names = list(GRID)
    return [dict(zip(names, values)) for values in itertools.product(*(GRID[n] for n in names))]


def describe(config: dict) -> str:
    return (f"BM25 x{config['bm25_weight']}, k={config['rrf_k']}, "
            f"top {config['depth']} each, rerank {config['candidates']}")


def run_fold(sweep: Sweep, tune: list[dict], held_out: list[dict]) -> dict:
    sweep_results = [(config, sweep.evaluate(tune, config)) for config in configs()]
    best_config, best_on_tune = max(sweep_results, key=lambda pair: selection_key(*pair))
    hand_written = [i for i in held_out if i["origin"] == "hand_written"]
    report = {"selected": best_config, "selected_label": describe(best_config),
              "selected_on_tuning_half": best_on_tune, "held_out": {}, "held_out_hand_written": {}}
    for name, config in (("untuned", UNTUNED), ("shipped", SHIPPED), ("selected", best_config)):
        report["held_out"][name] = sweep.evaluate(held_out, config)
        report["held_out_hand_written"][name] = sweep.evaluate(hand_written, config)
    # How sensitive is the tuning half to the setting? Spread of document MRR across the grid.
    mrrs = sorted(metrics["doc_mrr"] for _, metrics in sweep_results)
    report["tuning_half_doc_mrr_range"] = [mrrs[0], mrrs[-1]]
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--vector-backend", choices=["qdrant", "memory"], default="memory")
    args = parser.parse_args(argv)

    from rag.reranking import RerankingRetriever
    from rag.retrieval import HybridRetriever

    items = [i for i in json.loads(DATASET_PATH.read_text(encoding="utf-8"))
             if i["expected_behavior"] == "should_answer"]
    assignment = split_by_post(items, args.seed)
    halves = {h: [i for i in items if assignment[i["source_doc_id"]] == h] for h in ("A", "B")}

    # Scores for settings the CI cache doesn't cover go to a temporary copy,
    # so the committed cache keeps only what the quality gate uses.
    with tempfile.TemporaryDirectory() as tmp:
        cache_path = Path(tmp) / "scores.json"
        shutil.copy(SCORE_CACHE_PATH, cache_path)
        retriever = HybridRetriever(vector_backend=args.vector_backend)
        reranker = RerankingRetriever(hybrid_retriever=retriever, score_cache_path=cache_path)
        print(f"Running both retrievers for {len(items)} questions...")
        sweep = Sweep(items, retriever, reranker)
        print(f"Sweeping {len(configs())} settings on each half...")
        folds = {
            "tune_on_A_score_on_B": run_fold(sweep, halves["A"], halves["B"]),
            "tune_on_B_score_on_A": run_fold(sweep, halves["B"], halves["A"]),
        }
        sanity = {"shipped_on_all": sweep.evaluate(items, SHIPPED)}

    summary = {
        "method": "split by source post, balanced by question origin; tune on one half, score the other",
        "seed": args.seed,
        "grid": GRID,
        "untuned": UNTUNED,
        "shipped": SHIPPED,
        "halves": {h: {"posts": sorted(p for p, a in assignment.items() if a == h),
                       "questions": len(halves[h]),
                       "hand_written": sum(i["origin"] == "hand_written" for i in halves[h])}
                   for h in ("A", "B")},
        "folds": folds,
        **sanity,
    }
    OUTPUT_PATH.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    for name, fold in folds.items():
        print(f"\n{name}: selected {fold['selected_label']}")
        for label, metrics in fold["held_out"].items():
            print(f"  held out, {label:8s} doc P@1 {metrics['doc_p1']:.3f}  doc MRR {metrics['doc_mrr']:.3f}  "
                  f"passage P@1 {metrics['passage_p1']:.3f}  passage MRR {metrics['passage_mrr']:.3f}")
    print(f"\nShipped setting on all questions: {sanity['shipped_on_all']}")
    print(f"Wrote {OUTPUT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
