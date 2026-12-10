"""Reciprocal Rank Fusion, the in-memory vector store and hybrid retrieval."""

import numpy as np
import pytest

from rag.retrieval import (
    FUSION_WEIGHTS,
    QUERY_INSTRUCTION,
    RRF_K,
    HybridRetriever,
    InMemoryVectorStore,
    chunk_payload,
    reciprocal_rank_fusion,
)


def results(*chunk_ids):
    return [{"chunk_id": cid, "payload": {"chunk_id": cid}} for cid in chunk_ids]


# --- reciprocal_rank_fusion -------------------------------------------------------

def test_scores_follow_the_rrf_formula():
    fused = reciprocal_rank_fusion([results("a", "b"), results("b", "c")])
    scores = {r["chunk_id"]: r["rrf_score"] for r in fused}
    assert scores["a"] == pytest.approx(1 / RRF_K)
    assert scores["b"] == pytest.approx(1 / (RRF_K + 1) + 1 / RRF_K)
    assert scores["c"] == pytest.approx(1 / (RRF_K + 1))


def test_agreement_between_retrievers_wins():
    # "b" is only second in each list, but appears in both.
    fused = reciprocal_rank_fusion([results("a", "b", "x"), results("c", "b", "y")])
    assert fused[0]["chunk_id"] == "b"


def test_output_is_sorted_by_score():
    fused = reciprocal_rank_fusion([results("a", "b", "c", "d"), results("d", "c", "e")])
    scores = [r["rrf_score"] for r in fused]
    assert scores == sorted(scores, reverse=True)


def test_top_k_truncates():
    fused = reciprocal_rank_fusion([results("a", "b", "c"), results("d", "e")], top_k=2)
    assert len(fused) == 2


def test_ties_keep_the_earlier_list_first():
    fused = reciprocal_rank_fusion([results("vector-hit"), results("bm25-hit")])
    assert [r["chunk_id"] for r in fused] == ["vector-hit", "bm25-hit"]


def test_payload_comes_from_the_first_list():
    first = [{"chunk_id": "a", "payload": {"source": "vector"}}]
    second = [{"chunk_id": "a", "payload": {"source": "bm25"}}]
    assert reciprocal_rank_fusion([first, second])[0]["payload"] == {"source": "vector"}


def test_damping_constant_controls_rank_spread():
    lists = [results("a", "b")]
    sharp = reciprocal_rank_fusion(lists, k=1)
    flat = reciprocal_rank_fusion(lists, k=1000)
    ratio = lambda fused: fused[0]["rrf_score"] / fused[1]["rrf_score"]  # noqa: E731
    assert ratio(sharp) > ratio(flat) > 1


def test_empty_input():
    assert reciprocal_rank_fusion([]) == []
    assert reciprocal_rank_fusion([[], []]) == []


def test_duplicate_within_a_list_counts_each_rank():
    fused = reciprocal_rank_fusion([results("a", "a")])
    assert fused[0]["rrf_score"] == pytest.approx(1 / RRF_K + 1 / (RRF_K + 1))


def test_weights_scale_each_list():
    fused = reciprocal_rank_fusion([results("a"), results("b")], weights=[1.0, 2.0])
    assert [r["chunk_id"] for r in fused] == ["b", "a"]
    assert fused[0]["rrf_score"] == pytest.approx(2.0 / RRF_K)


def test_weights_must_match_the_lists():
    with pytest.raises(ValueError):
        reciprocal_rank_fusion([results("a"), results("b")], weights=[1.0])


# --- in-memory vector store and hybrid retriever ------------------------------------

def make_chunk(node_id, text, embedding, doc_id="doc"):
    return {
        "node_id": node_id,
        "text": text,
        "embedding": embedding,
        "metadata": {
            "doc_id": doc_id, "title": f"{doc_id.title()} incident", "date": "2019-07-02",
            "section_heading": "S", "source_url": "u",
        },
    }


CHUNKS = [
    make_chunk("leak-000", "The route leak discarded 12 Gbps of traffic in Miami.", [1.0, 0.0, 0.0], "leak"),
    make_chunk("waf-000", "A WAF regex exhausted CPU across the network.", [0.0, 1.0, 0.0], "waf"),
    make_chunk("power-000", "A data center lost power and failed over.", [0.0, 0.0, 1.0], "power"),
]
CHUNKS[2]["metadata"]["date"] = "2020-11-02"


class KeywordEmbedder:
    """Stands in for the embedding model: maps topic words to fixed vectors."""

    TOPICS = {"routing": [1.0, 0.0, 0.0], "cpu": [0.0, 1.0, 0.0], "electricity": [0.0, 0.0, 1.0]}

    def __init__(self):
        self.seen = []

    def encode(self, texts):
        self.seen.extend(texts)
        return np.asarray([
            next((v for word, v in self.TOPICS.items() if word in t.lower()), [0.3, 0.3, 0.3])
            for t in texts
        ])


def test_in_memory_store_ranks_by_cosine_not_magnitude():
    chunks = [
        make_chunk("near", "x", [10.0, 1.0]),   # large vector, nearly the query direction
        make_chunk("far", "y", [0.1, 0.9]),
    ]
    store = InMemoryVectorStore(chunks)
    hits = store.search([1.0, 0.0], top_k=2)
    assert [h["chunk_id"] for h in hits] == ["near", "far"]
    assert hits[0]["payload"] == chunk_payload(chunks[0])


@pytest.fixture
def retriever():
    return HybridRetriever(vector_backend="memory", embed_model=KeywordEmbedder(), chunks=CHUNKS)


def test_bm25_catches_exact_figures(retriever):
    assert retriever.bm25_search("how many gbps were discarded? 12", top_k=1)[0]["chunk_id"] == "leak-000"


def test_bm25_ignores_attached_punctuation(retriever):
    # Whitespace splitting would leave "power?" and never match "power".
    assert retriever.bm25_search("power?", top_k=1)[0]["chunk_id"] == "power-000"


def test_bm25_matches_title_and_date_header(retriever):
    # Neither the post title nor its date appear in the passage text itself.
    assert retriever.bm25_search("Power incident, November 2, 2020", top_k=1)[0]["chunk_id"] == "power-000"
    assert retriever.bm25_search("waf incident", top_k=1)[0]["chunk_id"] == "waf-000"


def test_payload_text_stays_the_bare_passage(retriever):
    hit = retriever.bm25_search("power", top_k=1)[0]
    assert hit["payload"]["text"] == "A data center lost power and failed over."


def test_vector_search_matches_meaning(retriever):
    assert retriever.vector_search("why did cpu usage spike", top_k=1)[0]["chunk_id"] == "waf-000"


def test_queries_get_the_bge_instruction(retriever):
    retriever.vector_search("why did cpu usage spike")
    assert retriever.embed_model.seen[-1] == QUERY_INSTRUCTION + "why did cpu usage spike"


def test_hybrid_search_is_rrf_of_vector_and_bm25(retriever):
    query = "electricity failure: data center lost power"
    expected = reciprocal_rank_fusion(
        [retriever.vector_search(query), retriever.bm25_search(query)], top_k=3, weights=FUSION_WEIGHTS
    )
    fused = retriever.hybrid_search(query, top_k=3)
    assert [r["chunk_id"] for r in fused] == [r["chunk_id"] for r in expected]
    assert fused[0]["chunk_id"] == "power-000"
    assert fused[0]["payload"]["doc_id"] == "power"


def test_unknown_vector_backend_is_rejected():
    with pytest.raises(ValueError):
        HybridRetriever(vector_backend="pinecone", embed_model=KeywordEmbedder(), chunks=CHUNKS)


def test_hybrid_search_trace_records_each_retriever_with_scores(retriever):
    trace = {}
    fused = retriever.hybrid_search("electricity failure: data center lost power", top_k=3, trace=trace)
    assert trace["vector"][0]["chunk_id"] == "power-000" and trace["vector"][0]["score"] > 0.9
    assert trace["bm25"][0]["chunk_id"] == "power-000" and trace["bm25"][0]["score"] > 0
    assert trace["bm25"][0]["title"] == "Power incident" and "text" not in trace["bm25"][0]
    assert trace["fusion"]["weights"] == {"vector": FUSION_WEIGHTS[0], "bm25": FUSION_WEIGHTS[1]}
    assert set(trace["timings_ms"]) == {"vector", "bm25"}
    assert trace["passages"] == len(retriever.chunks)
    assert fused == retriever.hybrid_search("electricity failure: data center lost power", top_k=3)
