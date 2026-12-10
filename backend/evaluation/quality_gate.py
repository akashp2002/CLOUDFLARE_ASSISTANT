"""
Retrieval quality gate
----------------------
Compares a retrieval metrics summary (written by evaluate_retrieval.py) with
the minimums in quality_thresholds.json, and exits non-zero if any metric is
below its minimum. CI runs this after every change, so a change that makes
retrieval worse -- a new chunking setting, a different embedding model, a
broken fusion step -- fails the build instead of reaching production.

Usage:
    python -m evaluation.evaluate_retrieval --vector-backend memory --output-dir eval-results
    python -m evaluation.quality_gate --summary eval-results/retrieval_metrics_summary.json

On GitHub Actions the result table is also written to the job summary.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path

THRESHOLDS_PATH = Path(__file__).with_name("quality_thresholds.json")


@dataclass
class CheckResult:
    name: str
    value: float | None
    minimum: float
    baseline: float | None

    @property
    def passed(self) -> bool:
        return self.value is not None and self.value >= self.minimum


def lookup(summary: dict, path: list[str]):
    node = summary
    for key in path:
        if not isinstance(node, dict) or key not in node:
            return None
        node = node[key]
    return node


def run_checks(summary: dict, thresholds: dict) -> list[CheckResult]:
    results = [
        CheckResult("Queries evaluated", lookup(summary, ["num_queries"]), thresholds["min_queries"], None)
    ]
    for check in thresholds["checks"]:
        value = lookup(summary, check["path"])
        results.append(CheckResult(
            check["name"],
            float(value) if isinstance(value, (int, float)) else None,
            float(check["min"]),
            check.get("baseline"),
        ))
    return results


def format_table(results: list[CheckResult]) -> str:
    def fmt(value):
        if value is None:
            return "missing"
        return str(int(value)) if float(value).is_integer() and value > 1 else f"{value:.4f}"

    lines = [
        "| Check | Value | Minimum | Baseline | Result |",
        "|---|---:|---:|---:|:---:|",
    ]
    for r in results:
        lines.append(
            f"| {r.name} | {fmt(r.value)} | {fmt(r.minimum)} | "
            f"{fmt(r.baseline) if r.baseline is not None else '-'} | {'PASS' if r.passed else 'FAIL'} |"
        )
    return "\n".join(lines)


def cache_note(summary: dict) -> str:
    cache = summary.get("rerank_cache")
    if not cache:
        return "Reranker scores: all computed in this run."
    return (
        f"Reranker scores: {cache['scored']} computed in this run, "
        f"{cache['reused']} reused from the score cache."
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fail if retrieval metrics drop below set minimums.")
    parser.add_argument("--summary", required=True, help="retrieval_metrics_summary.json to check.")
    parser.add_argument("--thresholds", default=str(THRESHOLDS_PATH))
    args = parser.parse_args(argv)

    summary = json.loads(Path(args.summary).read_text(encoding="utf-8"))
    thresholds = json.loads(Path(args.thresholds).read_text(encoding="utf-8"))
    results = run_checks(summary, thresholds)
    failed = [r for r in results if not r.passed]

    corpus = summary.get("corpus", {})
    title = "Retrieval quality gate: " + ("FAILED" if failed else "passed")
    report = (
        f"## {title}\n\n"
        f"Corpus: {corpus.get('documents', '?')} documents, {corpus.get('chunks', '?')} chunks. "
        f"{cache_note(summary)}\n\n"
        f"{format_table(results)}\n"
    )
    if failed:
        report += "\nBelow minimum: " + ", ".join(r.name for r in failed) + "\n"
    print(report)

    step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if step_summary:
        with open(step_summary, "a", encoding="utf-8") as f:
            f.write(report + "\n")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
