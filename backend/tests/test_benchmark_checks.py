"""Held-out split and selection rule, and the review sample of generated questions (no models)."""

from collections import Counter

from evaluation.heldout_retrieval import (
    SHIPPED,
    UNTUNED,
    configs,
    score_rankings,
    selection_key,
    split_by_post,
)
from evaluation.review_sample import normalize, quote_in_text, select_review_sample


def question(post, origin="generated:x", chunks=("c1",)):
    return {"source_doc_id": post, "origin": origin, "relevant_chunk_ids": list(chunks)}


ITEMS = (
    [question(f"hand-{i}", "hand_written") for i in range(6) for _ in range(i + 1)]
    + [question(f"gen-{i}") for i in range(20) for _ in range(2 + i % 3)]
)


# --- held-out split ---------------------------------------------------------------------

def test_every_post_lands_in_exactly_one_half():
    assignment = split_by_post(ITEMS, seed=3)
    assert set(assignment) == {i["source_doc_id"] for i in ITEMS}
    assert set(assignment.values()) == {"A", "B"}


def test_halves_are_balanced_within_each_origin():
    assignment = split_by_post(ITEMS, seed=3)
    for origin in ("hand_written", "generated:x"):
        counts = Counter(assignment[i["source_doc_id"]] for i in ITEMS if i["origin"] == origin)
        biggest_post = max(Counter(i["source_doc_id"] for i in ITEMS if i["origin"] == origin).values())
        assert abs(counts["A"] - counts["B"]) <= biggest_post


def test_split_is_reproducible_and_depends_on_the_seed():
    assert split_by_post(ITEMS, seed=3) == split_by_post(ITEMS, seed=3)
    assert split_by_post(ITEMS, seed=3) != split_by_post(ITEMS, seed=4)


# --- selection and metrics ---------------------------------------------------------------

def test_selection_prefers_document_mrr_then_passage_mrr_then_the_defaults():
    better_doc = {"doc_mrr": 0.9, "passage_mrr": 0.1}
    better_passage = {"doc_mrr": 0.8, "passage_mrr": 0.9}
    assert selection_key(SHIPPED, better_doc) > selection_key(SHIPPED, better_passage)
    tie = {"doc_mrr": 0.9, "passage_mrr": 0.5}
    assert selection_key(UNTUNED, tie) > selection_key(SHIPPED, tie)  # same score: fewer changes win


def test_grid_contains_the_untuned_and_shipped_settings():
    assert UNTUNED in configs() and SHIPPED in configs()


def test_score_rankings():
    def hit(chunk, doc):
        return {"chunk_id": chunk, "payload": {"doc_id": doc}}

    item = {"source_doc_id": "d1", "relevant_chunk_ids": ["c2"]}
    metrics = score_rankings([(item, [hit("c9", "d2"), hit("c2", "d1")])])
    assert metrics == {"n": 1, "doc_p1": 0.0, "doc_mrr": 0.5, "passage_p1": 0.0,
                       "passage_mrr": 0.5, "passage_hit5": 1.0}


# --- review sample -----------------------------------------------------------------------

GENERATED = (
    [{"generated_by": "big", "source_doc_id": f"p{i}"} for i in range(30)]
    + [{"generated_by": "small", "source_doc_id": f"q{i}"} for i in range(10)]
    + [{"generated_by": "big", "source_doc_id": "p0"} for _ in range(5)]  # repeats of one post
)


def test_review_sample_keeps_the_model_ratio_and_one_question_per_post():
    chosen = select_review_sample(GENERATED, n=12, seed=1)
    models = Counter(GENERATED[i]["generated_by"] for i in chosen)
    assert len(chosen) == 12 and models == {"big": 9, "small": 3}
    posts = [GENERATED[i]["source_doc_id"] for i in chosen]
    assert len(posts) == len(set(posts))
    assert chosen == select_review_sample(GENERATED, n=12, seed=1)


def test_quotes_shortened_with_ellipses_are_found_in_order():
    article = normalize("We looked at **every** IP that [hit](http://x) a page. Later, we found 7 IPs.")
    assert quote_in_text("we looked at every IP... we found 7 IPs.", article)
    assert quote_in_text("We looked at every IP that hit a page…", article)
    assert not quote_in_text("we found 7 IPs... we looked at every IP", article)  # wrong order
    assert not quote_in_text("we found 8 IPs", article)
