"""Answer-quality evaluation: question sampling, grading flow and summary math (no API calls)."""

from types import SimpleNamespace

import evaluation.evaluate_answers as ea


def q(question, behavior="should_answer", origin="hand_written", category=None):
    return {"question": question, "expected_behavior": behavior, "origin": origin, "category": category,
            "ground_truth_answer": "ref", "source_doc_id": "doc-a"}


DATASET = (
    [q(f"h{i}") for i in range(10)]
    + [q(f"g{i}", origin="generated:x") for i in range(10)]
    + [q(f"u{i}", "should_decline", origin=None, category="near_miss") for i in range(3)]
)


def test_sample_is_half_hand_written_half_generated_plus_all_unanswerable():
    items = ea.select_questions(DATASET, 6, seed=1)
    answerable = [i for i in items if i["expected_behavior"] == "should_answer"]
    assert sum(i["origin"] == "hand_written" for i in answerable) == 3
    assert sum(i["origin"] != "hand_written" for i in answerable) == 3
    assert [i["question"] for i in items if i["expected_behavior"] == "should_decline"] == ["u0", "u1", "u2"]


def test_sample_is_reproducible():
    assert ea.select_questions(DATASET, 6, seed=1) == ea.select_questions(DATASET, 6, seed=1)


class FakeRetriever:
    def retrieve_and_rerank(self, question):
        return [{"chunk_id": "doc-a-000", "payload": {"text": "It lasted 25 minutes.", "title": "Doc A",
                                                     "doc_id": "doc-a", "source_url": "u", "section_heading": "S"}}]


def run_one(monkeypatch, item, answer, verdict=None):
    monkeypatch.setattr(ea, "llm", SimpleNamespace(complete=lambda prompt: SimpleNamespace(text=answer)))
    calls = []
    monkeypatch.setattr(ea, "judge", lambda client, system, user: calls.append(user) or verdict)
    return ea.evaluate_one(item, FakeRetriever(), client=None), calls


def test_cited_answer_is_judged_against_its_cited_sources(monkeypatch):
    verdict = {"reason": "ok", "correctness": "correct", "grounded": "fully"}
    result, calls = run_one(monkeypatch, q("How long?"), "It lasted 25 minutes [1].", verdict)
    assert not result["refused"] and result["cited_sources"] == ["Doc A"] and result["citations_valid"]
    assert result["judge"] == verdict and result["retrieved_source_doc"]
    assert "It lasted 25 minutes." in calls[0]  # the judge sees the cited passage


def test_refusing_an_answerable_question_is_incorrect_without_a_judge_call(monkeypatch):
    result, calls = run_one(monkeypatch, q("How long?"), "I couldn't find this in the Cloudflare incident reports I have.")
    assert result["refused"] and result["judge"]["correctness"] == "incorrect" and calls == []


def test_refusal_of_an_unanswerable_question_needs_no_judge(monkeypatch):
    item = q("Who?", "should_decline", category="near_miss")
    result, calls = run_one(monkeypatch, item, "I couldn't find this in the Cloudflare incident reports I have.")
    assert result["refused"] and "judge" not in result and calls == []


def test_citing_a_missing_source_is_flagged(monkeypatch):
    result, _ = run_one(monkeypatch, q("How long?"), "25 minutes [3].",
                        {"reason": "", "correctness": "correct", "grounded": "not"})
    assert not result["citations_valid"]


def test_summary_counts():
    def answered(correctness, grounded, origin="hand_written"):
        return {"expected_behavior": "should_answer", "origin": origin, "refused": False, "citations_valid": True,
                "answer_seconds": 2.0, "judge": {"correctness": correctness, "grounded": grounded}}
    results = [
        answered("correct", "fully"), answered("correct", "fully", "generated:x"),
        answered("partially_correct", "partially"),
        {"expected_behavior": "should_answer", "origin": "generated:x", "refused": True, "citations_valid": True,
         "answer_seconds": 1.0, "judge": {"correctness": "incorrect", "grounded": None}},
        {"expected_behavior": "should_decline", "category": "near_miss", "refused": True},
        {"expected_behavior": "should_decline", "category": "near_miss", "refused": False, "judge": {"declines": True}},
        {"expected_behavior": "should_decline", "category": "out_of_scope", "refused": False, "judge": {"declines": False}},
    ]
    s = ea.summarize(results, {})
    a, u = s["answerable"], s["unanswerable"]
    assert (a["n"], a["answered"], a["correct"], a["partially_correct"], a["incorrect"]) == (4, 0.75, 0.5, 0.25, 0.25)
    assert a["fully_grounded_of_answered"] == round(2 / 3, 4)
    assert a["by_origin"]["hand_written"] == {"n": 2, "correct": 0.5, "correct_or_partial": 1.0}
    assert (u["n"], u["refused"], u["declined_in_substance"]) == (3, round(1 / 3, 4), round(2 / 3, 4))
    assert u["by_category"]["near_miss"] == {"n": 2, "refused": 1, "declined_in_substance": 2}


def test_date_check_declines_without_calling_the_answer_model(monkeypatch):
    def no_llm(prompt):
        raise AssertionError("the answer model must not be called")

    monkeypatch.setattr(ea, "llm", SimpleNamespace(complete=no_llm))
    monkeypatch.setattr(ea, "judge", lambda *args: None)
    item = q("What caused the March 3, 2026 outage?", "should_decline", origin=None, category="not_in_corpus")
    result = ea.evaluate_one(item, FakeRetriever(), client=None)
    assert result["refused"] and result["declined_by_date_check"]
    assert ea.summarize([result], {})["unanswerable"]["declined_by_date_check"] == 1
