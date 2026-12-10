"""Cross-encoder reranking order and the evaluation score cache."""

from rag.reranking import RerankingRetriever, RerankScoreCache


class FakeCrossEncoder:
    """Scores a pair by how many query words the passage contains."""

    max_length = 512

    def __init__(self):
        self.scored_pairs = []

    def compute_score(self, pairs, normalize=True):
        self.scored_pairs.extend(pairs)
        scores = [sum(w in p.lower() for w in q.lower().split()) / 10 for q, p in pairs]
        return scores[0] if len(scores) == 1 else scores


class FakeHybrid:
    def __init__(self, texts):
        self.texts = texts

    def hybrid_search(self, query, top_k, trace=None):
        return [{"chunk_id": f"c{i}", "rrf_score": 1 / (60 + i), "payload": {"text": t}}
                for i, t in enumerate(self.texts[:top_k])]


def make_retriever(texts, cache_path=None):
    retriever = RerankingRetriever.__new__(RerankingRetriever)  # skip loading real models
    retriever.hybrid_retriever = FakeHybrid(texts)
    retriever.enabled = True
    retriever.reranker = FakeCrossEncoder()
    retriever.score_cache = RerankScoreCache(cache_path, "fake|max_length=512|normalize") if cache_path else None
    return retriever


TEXTS = ["unrelated text", "the route leak lasted 25 minutes", "route change"]


def test_reranker_reorders_by_cross_encoder_score():
    results = make_retriever(TEXTS).retrieve_and_rerank("how long did the route leak last", top_n=3)
    assert [r["chunk_id"] for r in results] == ["c1", "c2", "c0"]
    assert results[0]["rerank_score"] >= results[1]["rerank_score"]


def test_cache_gives_identical_results_and_skips_known_pairs(tmp_path):
    query = "how long did the route leak last"
    path = tmp_path / "scores.json"

    uncached = make_retriever(TEXTS).retrieve_and_rerank(query, top_n=3)

    first = make_retriever(TEXTS, path)
    cached = first.retrieve_and_rerank(query, top_n=3)
    first.score_cache.save()
    assert [r["chunk_id"] for r in cached] == [r["chunk_id"] for r in uncached]
    assert first.score_cache.misses == 3

    # A new run with one new candidate scores only that pair.
    second = make_retriever(TEXTS + ["route leak cause"], path)
    second.retrieve_and_rerank(query, top_n=4)
    assert second.reranker.scored_pairs == [[query, "route leak cause"]]
    assert (second.score_cache.hits, second.score_cache.misses) == (3, 1)


def test_cache_is_ignored_when_the_model_or_settings_change(tmp_path):
    path = tmp_path / "scores.json"
    cache = RerankScoreCache(path, "model-a|max_length=512|normalize")
    cache.scores[cache.key("q", "p")] = 0.5
    cache.save()
    assert RerankScoreCache(path, "model-a|max_length=512|normalize").scores
    assert RerankScoreCache(path, "model-b|max_length=512|normalize").scores == {}


def test_cache_keys_distinguish_query_and_passage(tmp_path):
    cache = RerankScoreCache(tmp_path / "s.json", "ns")
    assert cache.key("ab", "c") != cache.key("a", "bc")


def test_cross_encoder_sees_the_title_and_date_header():
    retriever = make_retriever([])
    retriever.hybrid_retriever.hybrid_search = lambda query, top_k, trace=None: [{
        "chunk_id": "c0", "rrf_score": 0.1,
        "payload": {"text": "Body.", "title": "Cloudflare outage", "date": "2019-07-02", "section_heading": "Timeline"},
    }]
    results = retriever.retrieve_and_rerank("q", top_n=1)
    assert retriever.reranker.scored_pairs == [["q", "Cloudflare outage. Published July 2, 2019. Section: Timeline\n\nBody."]]
    assert results[0]["payload"]["text"] == "Body."  # the LLM still gets the bare passage


def test_saved_cache_keeps_only_scores_used_in_the_run(tmp_path):
    path = tmp_path / "scores.json"
    stale = RerankScoreCache(path, "fake|max_length=512|normalize")
    stale.scores[stale.key("old question", "old passage")] = 0.9
    stale.save()

    retriever = make_retriever(TEXTS, path)
    retriever.retrieve_and_rerank("route leak", top_n=3)
    retriever.score_cache.save()
    assert len(RerankScoreCache(path, "fake|max_length=512|normalize").scores) == 3


def test_only_the_top_candidates_are_reranked_and_the_rest_keep_hybrid_order(monkeypatch):
    import rag.reranking as reranking
    monkeypatch.setattr(reranking, "RERANK_CANDIDATES", 2)
    texts = ["nothing", "route leak", "route leak lasted", "route leak lasted 25 minutes"]
    retriever = make_retriever(texts)
    results = retriever.retrieve_and_rerank("route leak lasted 25 minutes", top_n=4)
    assert [r["chunk_id"] for r in results] == ["c1", "c0", "c2", "c3"]
    assert len(retriever.reranker.scored_pairs) == 2   # c2 and c3 were not scored
    assert "rerank_score" not in results[2]


def test_cache_namespace_names_every_setting_that_changes_scores():
    from rag.reranking import CrossEncoder
    encoder = CrossEncoder.__new__(CrossEncoder)  # skip loading the model
    encoder.model_name, encoder.max_length, encoder.int8 = "m", 384, True
    assert encoder.settings == "m|max_length=384|int8|normalize"


def test_trace_records_hybrid_rank_rerank_score_and_selection():
    retriever = make_retriever(TEXTS)
    retriever.reranker.model_name = "fake-reranker"
    trace = {"timings_ms": {}}
    retriever.retrieve_and_rerank("how long did the route leak last", top_n=1, trace=trace)
    first, *rest = trace["reranked"]
    assert first["chunk_id"] == "c1" and first["hybrid_rank"] == 2 and first["selected"]
    assert not any(hit["selected"] for hit in rest)
    assert first["score"] == round(first["score"], 4) and first["score"] > rest[0]["score"]
    assert trace["reranker"] == {"model": "fake-reranker", "candidates": 3, "kept": 1}
    assert "rerank" in trace["timings_ms"]
