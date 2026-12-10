"""The CI retrieval quality gate."""

import json

from evaluation.quality_gate import THRESHOLDS_PATH, lookup, main, run_checks

THRESHOLDS = {
    "min_queries": 100,
    "checks": [
        {"name": "Reranked chunk MRR", "path": ["chunk_level", "Reranked", "MRR"], "min": 0.80},
        {"name": "Hybrid doc Hit@5", "path": ["doc_level", "Hybrid", "Hit@5"], "min": 0.95},
    ],
}


def summary(reranked_mrr=0.82, hybrid_hit5=0.97, queries=322):
    return {
        "num_queries": queries,
        "corpus": {"documents": 99, "chunks": 1204},
        "chunk_level": {"Reranked": {"MRR": reranked_mrr}},
        "doc_level": {"Hybrid": {"Hit@5": hybrid_hit5}},
    }


def test_passes_when_every_metric_meets_its_minimum():
    assert all(r.passed for r in run_checks(summary(), THRESHOLDS))


def test_fails_when_mrr_drops_below_the_minimum():
    failed = [r.name for r in run_checks(summary(reranked_mrr=0.79), THRESHOLDS) if not r.passed]
    assert failed == ["Reranked chunk MRR"]


def test_metric_exactly_at_the_minimum_passes():
    assert all(r.passed for r in run_checks(summary(reranked_mrr=0.80), THRESHOLDS))


def test_too_few_queries_fails():
    # A sampled or truncated run must not be able to pass the gate.
    results = run_checks(summary(queries=10), THRESHOLDS)
    assert not results[0].passed


def test_missing_metric_fails():
    broken = summary()
    del broken["chunk_level"]
    assert lookup(broken, ["chunk_level", "Reranked", "MRR"]) is None
    assert not all(r.passed for r in run_checks(broken, THRESHOLDS))


def test_exit_code_and_step_summary(tmp_path, monkeypatch):
    thresholds = tmp_path / "thresholds.json"
    thresholds.write_text(json.dumps(THRESHOLDS))
    good, bad = tmp_path / "good.json", tmp_path / "bad.json"
    good.write_text(json.dumps(summary()))
    bad.write_text(json.dumps(summary(reranked_mrr=0.5)))
    step_summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(step_summary))

    assert main(["--summary", str(good), "--thresholds", str(thresholds)]) == 0
    assert main(["--summary", str(bad), "--thresholds", str(thresholds)]) == 1
    assert "FAILED" in step_summary.read_text()


def test_committed_thresholds_are_well_formed():
    config = json.loads(THRESHOLDS_PATH.read_text())
    assert config["min_queries"] > 0
    for check in config["checks"]:
        assert 0 < check["min"] <= 1
        assert check["path"][0] in {"chunk_level", "doc_level", "by_origin"}
        if "baseline" in check:
            assert check["min"] <= check["baseline"], check["name"]
