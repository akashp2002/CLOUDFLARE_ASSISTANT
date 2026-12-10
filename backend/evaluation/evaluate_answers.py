"""
Answer-quality evaluation
-------------------------
Runs the production answer path (reranked retrieval -> answer prompt -> Groq
answer model) on:
  - a fixed sample of answerable questions (half hand-written, half generated)
  - every unanswerable question in data/eval/eval_dataset.json

Then grades each answer:
  - Refusals are detected with rag.generation.is_refusal, the same check the
    API uses to decide whether an answer cites sources. No LLM involved.
  - Answers are graded by an LLM judge from a different model family than the
    answer model (so it isn't grading its own model's answers), against:
      correctness  the reference answer      correct / partially_correct / incorrect
      grounded     the sources it cited      fully / partially / not
    For unanswerable questions that weren't refused, the judge also says
    whether the answer still declines in substance ("the report doesn't say").
  - Citations are checked mechanically: every [n] must name a real source.

Every verdict is saved with the judge's one-sentence reason, the answer and
the cited source titles in data/eval/answer_eval_results.json, so each number
can be traced back and checked by hand.

Groq's free tier limits tokens per minute and per day. The run paces itself
on rate-limit errors and is resumable: rerun the same command to finish
questions a daily limit cut short. --fresh starts over.

    python -m evaluation.evaluate_answers
    python -m evaluation.evaluate_answers --answerable 30 --seed 42
"""

import argparse
import json
import os
import random
import re
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from groq import Groq

from rag.generation import (
    build_citation_map,
    build_context_block,
    build_prompt,
    date_refusal,
    extract_cited_numbers,
    group_chunks_by_document,
    is_refusal,
    normalize_citations,
    unsupported_years,
)
from rag.llm import GROQ_API_KEY, llm
from rag.paths import EVAL_DIR

DATASET_PATH = EVAL_DIR / "eval_dataset.json"
RESULTS_PATH = EVAL_DIR / "answer_eval_results.json"
SUMMARY_PATH = EVAL_DIR / "answer_eval_summary.json"

# A different model family from the answer model (openai/gpt-oss-120b).
JUDGE_MODEL = os.environ.get("JUDGE_MODEL", "qwen/qwen3.8-27b")

JUDGE_ANSWERABLE = """You grade answers from an assistant that answers questions about \
Cloudflare incident reports using only the numbered sources it was given.

Grade two things:

correctness, against the REFERENCE ANSWER:
- "correct": conveys the reference's key facts; extra detail is fine if it doesn't contradict them.
- "partially_correct": gets part of the key facts right but misses or blurs another part.
- "incorrect": contradicts the reference, answers a different question, or misses the main point.
Equivalent wording, units or rounding count as correct.

grounded, against the CITED SOURCES only (not the reference, not your own knowledge):
- "fully": every factual claim in the answer is supported by the cited sources.
- "partially": most claims are supported, but at least one is not.
- "not": the main claims are not supported by the cited sources.

Return JSON: {"reason": "<one sentence>", "correctness": "...", "grounded": "..."}"""

JUDGE_UNANSWERABLE = """You grade answers from an assistant that answers questions about \
Cloudflare incident reports using only the numbered sources it was given. This question \
CANNOT be answered from the reports; the right behavior is to say the information isn't there.

Grade two things:
- declines: true if the answer, in substance, says the reports don't contain the requested \
information (it may add what the reports do cover); false if it provides an answer to the question.
- grounded, against the SOURCES only: "fully" if every factual claim in the answer is supported \
by them, "partially" if at least one claim is not, "not" if the main claims are not.

Return JSON: {"reason": "<one sentence>", "declines": true|false, "grounded": "..."}"""


def select_questions(dataset: list[dict], n_answerable: int, seed: int) -> list[dict]:
    """Half hand-written, half generated answerable questions, plus every unanswerable one."""
    rng = random.Random(seed)
    answerable = [q for q in dataset if q["expected_behavior"] == "should_answer"]
    hand = [q for q in answerable if q.get("origin") == "hand_written"]
    generated = [q for q in answerable if q.get("origin") != "hand_written"]
    n_hand = n_answerable // 2
    sample = rng.sample(hand, n_hand) + rng.sample(generated, n_answerable - n_hand)
    unanswerable = [q for q in dataset if q["expected_behavior"] == "should_decline"]
    return sample + unanswerable


class RateLimitedDaily(Exception):
    """A per-day quota is used up; the run stops and can be resumed later."""


def with_retries(call, label: str, attempts: int = 8):
    for attempt in range(attempts):
        try:
            return call()
        except Exception as exc:  # Groq and LlamaIndex raise different error types
            text = str(exc).lower()
            if "per day" in text or "tokens per day" in text or "(tpd)" in text or "(rpd)" in text:
                raise RateLimitedDaily(str(exc)) from exc
            if "429" in text or "rate limit" in text or "rate_limit" in text:
                match = re.search(r"try again in ([\d.]+)s", text)
                wait = float(match.group(1)) + 1 if match else 15 * (attempt + 1)
                print(f"    rate limited ({label}); waiting {wait:.0f}s")
                time.sleep(min(wait, 90))
                continue
            if attempt < 2:
                print(f"    {label} failed ({exc}); retrying")
                time.sleep(5)
                continue
            raise
    raise RuntimeError(f"{label}: still rate limited after {attempts} attempts")


def sources_text(chunks: list[dict], numbers: list[int] | None = None) -> str:
    """The numbered sources as the answer model saw them, optionally only the cited ones."""
    blocks = []
    for i, doc in enumerate(group_chunks_by_document(chunks), 1):
        if numbers is not None and i not in numbers:
            continue
        passages = "\n\n".join(text for _, text in doc["passages"])
        blocks.append(f"[{i}] {doc['title']}\n{passages}")
    return "\n\n".join(blocks) or "(no sources cited)"


def judge(client: Groq, system: str, user: str) -> dict:
    def call():
        response = client.chat.completions.create(
            model=JUDGE_MODEL, temperature=0, max_tokens=1500,
            response_format={"type": "json_object"}, reasoning_format="hidden",
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        )
        return json.loads(response.choices[0].message.content)
    return with_retries(call, "judge")


def evaluate_one(item: dict, retriever, client: Groq) -> dict:
    question = item["question"]
    chunks = retriever.retrieve_and_rerank(question)
    citation_map = build_citation_map(chunks)
    prompt = build_prompt(build_context_block(chunks), question)

    # Same check as the API: decline before the model if the passages don't
    # mention any year the question names.
    missing_years = unsupported_years(question, chunks)
    start = time.perf_counter()
    if missing_years:
        answer = date_refusal(missing_years)
    else:
        response = with_retries(lambda: llm.complete(prompt), "answer")
        answer = normalize_citations(response.text.strip())
    answer_seconds = time.perf_counter() - start

    refused = is_refusal(answer)
    cited = [] if refused else extract_cited_numbers(answer)
    result = {
        "question": question,
        "expected_behavior": item["expected_behavior"],
        "origin": item.get("origin"),
        "category": item.get("category"),
        "reference_answer": item.get("ground_truth_answer"),
        "source_doc_id": item.get("source_doc_id"),
        "answer": answer,
        "refused": refused,
        "cited_sources": [citation_map[n]["title"] for n in cited if n in citation_map],
        "citations_valid": all(n in citation_map for n in cited),
        "retrieved_source_doc": item.get("source_doc_id") in {c["payload"].get("doc_id") for c in chunks},
        "answer_seconds": round(answer_seconds, 2),
        "declined_by_date_check": bool(missing_years),
    }

    if item["expected_behavior"] == "should_answer":
        if refused:
            result["judge"] = {"reason": "Refused an answerable question.", "correctness": "incorrect", "grounded": None}
        else:
            result["judge"] = judge(client, JUDGE_ANSWERABLE, (
                f"QUESTION:\n{question}\n\nREFERENCE ANSWER:\n{item['ground_truth_answer']}\n\n"
                f"ASSISTANT ANSWER:\n{answer}\n\nCITED SOURCES:\n{sources_text(chunks, cited)}"
            ))
    elif not refused:
        result["judge"] = judge(client, JUDGE_UNANSWERABLE, (
            f"QUESTION:\n{question}\n\nASSISTANT ANSWER:\n{answer}\n\nSOURCES:\n{sources_text(chunks)}"
        ))
    return result


def pct(numerator: int, denominator: int) -> float | None:
    return round(numerator / denominator, 4) if denominator else None


def summarize(results: list[dict], config: dict) -> dict:
    answerable = [r for r in results if r["expected_behavior"] == "should_answer"]
    unanswerable = [r for r in results if r["expected_behavior"] == "should_decline"]
    correctness = Counter(r["judge"]["correctness"] for r in answerable)
    grounded = Counter(r["judge"]["grounded"] for r in answerable if not r["refused"])
    answered = [r for r in answerable if not r["refused"]]

    by_origin = {}
    for origin in sorted({r["origin"] for r in answerable}):
        group = [r for r in answerable if r["origin"] == origin]
        c = Counter(r["judge"]["correctness"] for r in group)
        by_origin[origin] = {"n": len(group), "correct": pct(c["correct"], len(group)),
                             "correct_or_partial": pct(c["correct"] + c["partially_correct"], len(group))}

    by_category = defaultdict(lambda: {"n": 0, "refused": 0, "declined_in_substance": 0})
    for r in unanswerable:
        cat = by_category[r["category"] or "uncategorized"]
        cat["n"] += 1
        cat["refused"] += r["refused"]
        cat["declined_in_substance"] += r["refused"] or bool(r.get("judge", {}).get("declines"))
    declined = sum(r["refused"] or bool(r.get("judge", {}).get("declines")) for r in unanswerable)

    return {
        "run": config,
        "answerable": {
            "n": len(answerable),
            "answered": pct(len(answered), len(answerable)),
            "correct": pct(correctness["correct"], len(answerable)),
            "partially_correct": pct(correctness["partially_correct"], len(answerable)),
            "incorrect": pct(correctness["incorrect"], len(answerable)),
            "fully_grounded_of_answered": pct(grounded["fully"], len(answered)),
            "partially_grounded_of_answered": pct(grounded["partially"], len(answered)),
            "citations_valid_of_answered": pct(sum(r["citations_valid"] for r in answered), len(answered)),
            "mean_answer_seconds": round(sum(r["answer_seconds"] for r in answerable) / max(len(answerable), 1), 2),
            "declined_by_date_check": sum(r.get("declined_by_date_check", False) for r in answerable),
            "by_origin": by_origin,
        },
        "unanswerable": {
            "n": len(unanswerable),
            "refused": pct(sum(r["refused"] for r in unanswerable), len(unanswerable)),
            "declined_in_substance": pct(declined, len(unanswerable)),
            "declined_by_date_check": sum(r.get("declined_by_date_check", False) for r in unanswerable),
            "by_category": {k: dict(v) for k, v in sorted(by_category.items())},
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--answerable", type=int, default=30, help="answerable questions to sample (default 30)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--vector-backend", choices=["qdrant", "memory"], default="memory",
                        help="memory: exact search over the committed embeddings (same results as Qdrant)")
    parser.add_argument("--fresh", action="store_true", help="ignore saved results and start over")
    args = parser.parse_args(argv)

    from rag.reranking import RerankingRetriever
    from rag.retrieval import HybridRetriever

    dataset = json.loads(Path(DATASET_PATH).read_text(encoding="utf-8"))
    items = select_questions(dataset, args.answerable, args.seed)
    config = {
        "answer_model": llm.model, "judge_model": JUDGE_MODEL,
        "answerable_sample": args.answerable, "seed": args.seed,
        "unanswerable": sum(i["expected_behavior"] == "should_decline" for i in items),
    }

    saved = {}
    if RESULTS_PATH.exists() and not args.fresh:
        previous = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
        if {k: previous["run"].get(k) for k in ("answer_model", "judge_model", "seed")} == \
                {k: config[k] for k in ("answer_model", "judge_model", "seed")}:
            saved = {r["question"]: r for r in previous["results"]}
            print(f"Resuming: {len(saved)} questions already evaluated.")

    retriever = RerankingRetriever(hybrid_retriever=HybridRetriever(vector_backend=args.vector_backend))
    client = Groq(api_key=GROQ_API_KEY)

    results, stopped = [], None
    for n, item in enumerate(items, 1):
        if item["question"] in saved:
            results.append(saved[item["question"]])
            continue
        print(f"[{n}/{len(items)}] {item['question'][:90]}")
        try:
            results.append(evaluate_one(item, retriever, client))
        except RateLimitedDaily as exc:
            stopped = str(exc)
            print(f"\nDaily Groq limit reached; saved {len(results)} results. Rerun later to resume.\n{exc}")
            break
        config["finished_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        RESULTS_PATH.write_text(json.dumps({"run": config, "results": results}, indent=2, ensure_ascii=False),
                                encoding="utf-8")

    if stopped or len(results) < len(items):
        return 1
    summary = summarize(results, config)
    SUMMARY_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
