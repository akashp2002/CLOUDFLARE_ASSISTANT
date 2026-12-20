# Cloudflare Incident RAG

[![CI](https://github.com/akashp2002/CLOUDFLARE_ASSISTANT/actions/workflows/ci.yml/badge.svg)](https://github.com/akashp2002/CLOUDFLARE_ASSISTANT/actions/workflows/ci.yml)

Ask about a Cloudflare outage and get an answer drawn from Cloudflare's own public postmortems, with a numbered source for every claim. When the reports don't contain the answer, it says so instead of guessing.

**[Try the live demo](https://cloudflare-assistant.vercel.app/)** · 99 postmortems from 2012 to 2026, split into 1,204 passages. If the free-tier backend has been asleep, the page starts waking it as soon as it opens and says so until it's ready.

![Asking how long the January 2026 route leak lasted, opening "How this answer was found", then asking a follow-up](docs/demo.gif)

*A question, its cited answer, and the "How this answer was found" panel: the search query, the top keyword and vector hits, and how the reranker reordered them. The follow-up "What caused it?" is rewritten into a standalone search. A longer [video walkthrough](https://youtu.be/mhkmam5SiZw) is also available.*

## Results

| What was measured | Result | On |
|---|---:|---|
| Right postmortem ranked first | **96.9%** (92.1% on hand-written questions) | 322 questions ([benchmark](#retrieval-benchmark)) |
| Right passage ranked first | **79.5%** | the same 322 questions |
| Right postmortem ranked first, held out | **96.6%** | settings chosen without these questions ([held-out check](#held-out-check-of-the-tuned-settings)) |
| Answers judged correct | **29 / 30** | sampled answers, graded by an LLM from a different model family ([method](#answer-quality-and-refusal)) |
| Answers fully supported by their citations | **30 / 30** | the same 30 answers |
| Unanswerable questions refused | **30 / 30**, including all 13 near misses | 30 questions the reports can't answer |
| Retrieval time per question on CPU | **about 4 s**, down from 14 s with no loss in accuracy | 24 timed questions ([latency](#reranker-latency-on-cpu)) |
| LLM-written benchmark questions checked by hand | **40 / 40 valid** | a random sample of the 208 ([review](#are-the-generated-questions-valid)) |

[Targeted retrieval fixes](#retrieval-ablations-fixing-what-the-larger-corpus-exposed) raised first-place accuracy from 92.5% to 96.9%. A CI quality gate re-runs the retrieval benchmark on every pull request and fails any change that lowers these metrics.

## Architecture

```mermaid
flowchart TD
    Q([Question]) --> C["Input checks<br/>rate limits, injection filter"]
    C --> R{"Follow-up?"}
    R -- yes --> W["Rewrite as a standalone question<br/>gpt-oss-20b"]
    R -- no --> S
    W --> S(("Search query"))
    S --> B["BM25 keyword search<br/>top 10"]
    S --> V["Vector search in Qdrant<br/>bge-small-en-v1.5, top 10"]
    B --> F["Reciprocal Rank Fusion<br/>keyword results weighted 1.5x"]
    V --> F
    F --> X["Cross-encoder reranker<br/>bge-reranker-base: top 8, keep 3"]
    X --> Y{"Question names a year<br/>no passage mentions?"}
    Y -- yes --> N(["Decline without calling the LLM"])
    Y -- no --> L["Answer only from those passages<br/>gpt-oss-120b, cites each claim"]
    L --> O["Output checks<br/>prompt-leak filter, citation check"]
    O --> U(["Streamed answer, sources and retrieval trace"])
```

Every passage is indexed with its post's title, date and section heading, so a question that names an incident or a date matches the right post. A follow-up such as "How long did it last?" is rewritten into a standalone question first; the chat history never reaches the answer prompt. The FastAPI backend streams each stage to the React frontend as server-sent events, including the trace behind the "How this answer was found" panel.

## Engineering highlights

- **Found and fixed a weakness that only showed at scale.** Growing the corpus from 19 to 99 posts dropped first-place accuracy on the hand-written questions from 96.5% to 86.0%. The errors had a pattern: passages were indexed without their post's title or date. Adding them, with a punctuation-aware tokenizer, raised accuracy on all 322 questions from 92.5% to 96.9% ([ablations](#retrieval-ablations-fixing-what-the-larger-corpus-exposed)).
- **Cut CPU reranking time 4× with no accuracy loss.** From 13.8 s to 3.5 s per question, by scoring with `transformers` directly and reranking 8 candidates instead of 15. Int8 and shorter inputs were faster still, but were measured and rejected: they lost 3 to 12 points of passage accuracy ([latency](#reranker-latency-on-cpu)).
- **Caught a wrong-incident answer with an evaluation, then fixed it.** Asked about a "March 3, 2026" outage that never happened, the model described the March 3, 2013 one. Showing the model each post's date, and a year check before the LLM call, fixed it; the year check fires on none of the 198 answerable benchmark questions that name a year ([answer quality](#answer-quality-and-refusal)).
- **Checked its own benchmark.** A held-out split shows that tuning on the test questions inflated results by only 1 to 3 of 322 questions, and a hand review of 40 LLM-written questions found all 40 valid ([held-out check](#held-out-check-of-the-tuned-settings), [review](#are-the-generated-questions-valid)).
- **Made the pipeline visible.** Under each answer, "How this answer was found" shows the search query, the keyword and vector hits with scores, and how the reranker reordered them.
- **Built for a public demo.** A CI quality gate blocks retrieval regressions. Per-client and global rate limits, prompt-injection filtering and a prompt-leak check protect the LLM quota. The server loads its models at startup, so the first visitor's answer streams in about 3 s instead of waiting 20 s or more ([security](#security-and-abuse-protection), [cold start](#cpu-friendly-deployment-without-a-slow-first-answer)).

## Tech stack

- **Frontend:** React 19 and Vite, deployed on Vercel
- **Backend:** FastAPI (Python) with server-sent events, deployed on Railway
- **Retrieval:** BM25 (`rank_bm25`), `BAAI/bge-small-en-v1.5` embeddings in Qdrant, and the `BAAI/bge-reranker-base` cross-encoder
- **LLM:** Groq, with `gpt-oss-120b` for answers and `gpt-oss-20b` for follow-up rewriting
- **Evaluation:** retrieval metrics with a CI quality gate, and LLM-judged answer quality (`qwen3.8-27b` judge)
- **Observability and local setup:** LangSmith tracing, Docker Compose

## Quick start with Docker

1. Clone the repository
2. Create the environment file:

```bash
cp backend/.env.example backend/.env
```

3. Fill in your API keys and environment variables for Groq and LangSmith
   - Set `ENABLE_RERANKING=false` on Railway to skip loading the reranker model and reduce memory use. It defaults to `true`.
   - `PRELOAD_PIPELINE` (default `true`) loads the models and runs one search when the server starts, so the first visitor doesn't wait for them. Set it to `false` to load them on the first question instead.
   - `QDRANT_COLLECTION` selects the Qdrant collection (default `cloudflare_incidents_v3`). It must match the `chunks_with_embeddings.json` that BM25 reads, because both come from the same pipeline run.
4. Start the stack:

```bash
docker compose up --build
```

5. Open these in your browser after startup:

- Frontend: http://localhost:5173
- Backend docs: http://localhost:8000/docs
- Qdrant dashboard: http://localhost:6333/dashboard

## Local development

### Backend

```bash
cd backend
python -m venv venv
# Windows
.\venv\Scripts\Activate.ps1
# macOS / Linux
# source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Qdrant

```bash
docker run -d --name qdrant-rag -p 6333:6333 -p 6334:6334 -v "${PWD}/qdrant_storage:/qdrant/storage" qdrant/qdrant
```

## Regenerate the pipeline from scratch

Every step is a module, run from the `backend` directory:

```bash
python -m pipeline.ingest                  # fetch the posts listed in data/sources.txt (saved ones are skipped)
python -m pipeline.fix_markdown_headings
python -m pipeline.chunk                   # section-aware chunks with stable IDs (<doc>-<index>)
python -m pipeline.embed                   # BAAI/bge-small-en-v1.5 on CPU
python -m pipeline.upload_to_qdrant        # refuses to overwrite an existing collection; pass --recreate to rebuild
```

To grow the corpus, add URLs to `data/sources.txt` and re-run the steps above. Then generate and build the evaluation set:

```bash
python -m evaluation.generate_questions    # LLM-drafted, grounding-checked questions for documents that have none
python -m evaluation.build_dataset         # attach supporting chunk IDs
python -m evaluation.evaluate_retrieval    # add --vector-backend memory to skip Qdrant
python -m evaluation.evaluate_answers      # answer quality and refusal (~150k Groq tokens across two models; resumable)
python -m evaluation.heldout_retrieval    # tuned settings scored on held-out halves (GPU recommended)
python -m evaluation.review_sample        # random sample of generated questions and a review sheet
```

## Testing and CI

```bash
cd backend
pip install -r requirements.txt -r requirements-dev.txt
pytest                # 141 tests; no API keys, network or GPU needed
ruff check .
```

The tests cover:
- **Retrieval:** the Reciprocal Rank Fusion formula, tie-breaking and weights, the tokenizer and passage headers, the vector store and hybrid retriever on a small fixture corpus, and the retrieval trace.
- **Reranking:** candidate selection, the score cache and the trace of reranker scores.
- **Answers:** the citation map, citation parsing, refusal detection, publication dates in the prompt, and the year check.
- **API:** streaming, follow-up rewriting, source filtering, guardrails, rate limits, error handling and the startup warm-up, with the LLM and retriever mocked.
- **Evaluation code:** answer grading and its summary, the held-out split and selection rule, and the review sample.

[GitHub Actions](.github/workflows/ci.yml) runs three jobs on every push and pull request:

| Job | What it checks |
|---|---|
| Backend | `ruff` lint and the full `pytest` suite |
| Frontend | `oxlint` and a production build |
| **Retrieval quality gate** | Runs all 322 eval questions through BM25, vector, hybrid and reranked retrieval, then fails the build if a metric drops below its minimum in [`quality_thresholds.json`](backend/evaluation/quality_thresholds.json) |

The quality gate makes retrieval quality a merge requirement. A change that hurts retrieval, such as a chunking tweak, a different embedding model or a broken fusion step, fails CI before it ships. To fit in CI, the gate reuses cross-encoder scores from a committed cache, [`rerank_score_cache.json`](backend/data/eval/rerank_score_cache.json). Each score is keyed by model, settings, question and passage. The model is deterministic, so a cached score is exactly what it would return. Any pair not in the cache, such as new candidates after a retrieval change, is scored live, so code changes are still measured. A weekly scheduled run recomputes every score from scratch on CPU (about 25 minutes) to confirm the cache. The gate also runs vector search in memory over the committed embeddings file, which holds the same vectors as the production Qdrant collection, so it needs no secrets and gives the same result on every run. On the full eval set, all 24 metrics from in-memory search match the Qdrant run to four decimal places. Results are posted to the job summary and uploaded as an artifact.

## Project structure

```text
Rag_Cloudflare/
├── .github/workflows/ci.yml        # lint, tests, frontend build, retrieval quality gate
├── backend/
│   ├── app/                        # FastAPI service
│   │   ├── main.py                 #   /query (SSE streaming) and /health
│   │   └── security.py             #   rate limiting, concurrency, body limit, security headers
│   ├── rag/                        # retrieval-augmented generation core
│   │   ├── retrieval.py            #   BM25 + vector search, Reciprocal Rank Fusion
│   │   ├── reranking.py            #   cross-encoder reranker
│   │   ├── text.py                 #   BM25 tokenizer, title/date passage headers
│   │   ├── generation.py           #   prompt, context block, citation map
│   │   ├── query_rewriting.py      #   follow-up -> standalone question
│   │   ├── guardrails.py           #   prompt-injection checks, leak detection
│   │   ├── llm.py                  #   Groq model configuration
│   │   └── paths.py
│   ├── pipeline/                   # offline data pipeline: ingest -> chunk -> embed -> upload
│   ├── evaluation/                 # benchmark building, retrieval metrics, answer judge, held-out check, quality gate
│   ├── tests/                      # pytest suite
│   ├── data/
│   │   ├── sources.txt             #   the 99 source URLs
│   │   ├── raw/  chunks/  embeddings/
│   │   └── eval/                   #   eval dataset, metrics, 19-post baseline
│   ├── Dockerfile
│   ├── pyproject.toml              # pytest and ruff configuration
│   ├── requirements.txt
│   └── requirements-dev.txt
├── frontend/
│   ├── src/                        # React app: chat, citations, "How this answer was found" panel
│   ├── public/
│   ├── Dockerfile
│   └── package.json
├── docs/demo.gif                   # the README demo
├── docker-compose.yml
└── README.md
```

## Evaluation results

### Corpus

99 Cloudflare blog posts from 2012 to 2026, split into 1,204 passages. Most are postmortems of Cloudflare's own incidents, such as the July 2019 WAF regex outage, the November 2025 Bot Management outage and the 1.1.1.1 incidents. The rest are Cloudflare's analyses of outside outages (Facebook 2021, Rogers 2022, OVHcloud 2024), quarterly Internet disruption summaries and incident-style debugging deep dives. The source list is [`backend/data/sources.txt`](backend/data/sources.txt).

With five times more documents, the top five results are about 5% of the corpus instead of a quarter of it. That makes every retrieval metric harder to score well on, and more meaningful.

### Retrieval benchmark

322 answerable questions plus 30 that the corpus can't answer:

- **114 hand-written** questions with manually reviewed answers, covering the original 19 posts.
- **208 LLM-generated** questions covering 79 of the other 80 posts (Groq `gpt-oss-120b`, plus `gpt-oss-20b` for the last 17 posts after the free-tier daily limit). Each question had to name its incident, and was kept only if its evidence sentence and answer appear in the article. The one post without questions, the "Code Orange: Fail Small" resilience plan, describes no single incident, and none of its drafted questions passed these checks. A random sample of 40 was [reviewed by hand](#are-the-generated-questions-valid), and all 40 were valid. Those 40 are marked `"reviewed": true` in the dataset; the other 168 are marked `"reviewed": false`.

Supporting passages are matched automatically from each answer ([`evaluation/build_dataset.py`](backend/evaluation/build_dataset.py)). Chunk IDs are deterministic (`<doc>-<index>`), so labels survive re-chunking.

| All 322 questions | BM25 | Hybrid (BM25 + vector, RRF) | Hybrid + reranker |
|---|---:|---:|---:|
| Document Precision@1 | 95.7% | 91.3% | **96.9%** |
| Document MRR | 0.971 | 0.943 | **0.979** |
| Document NDCG@5 | 0.976 | 0.955 | **0.983** |
| Passage Precision@1 | 73.6% | 65.8% | **79.5%** |
| Passage MRR | 0.817 | 0.766 | **0.861** |
| Passage Hit@5 | 91.6% | 91.0% | **95.0%** |

The cross-encoder reranker improves top-1 passage precision by 13.7 points over hybrid retrieval. It improved MRR on 24% of questions and made it worse on 7%. Reranking is the expensive step; its cost is covered in [Reranker latency on CPU](#reranker-latency-on-cpu). First-stage retrieval (BM25, vector search and fusion) takes about 50 ms with the in-memory index used for evaluation. With Qdrant Cloud, as in the live demo, the network round trip adds to that; the trace panel shows each stage's time for every question.

### Effect of growing the corpus

The same 114 hand-written questions, against the original 19 posts and against all 99. The last column adds the retrieval improvements described in the next section:

| Hand-written questions, hybrid + reranker | 19 posts (290 passages) | 99 posts (1,204 passages) | 99 posts, improved retrieval |
|---|---:|---:|---:|
| Document Precision@1 | 96.5% | 86.0% | **92.1%** |
| Document MRR | 0.980 | 0.920 | **0.946** |
| Passage Precision@1 | 81.6% | 72.8% | **76.3%** |
| Passage MRR | 0.868 | 0.813 | **0.830** |

The drop at 99 posts is expected: each question now competes with five times as many similar postmortems. The improvements recover about half of it.

### Retrieval ablations: fixing what the larger corpus exposed

With 99 posts, the errors had a pattern. Questions that named an incident or a date ("What caused the July 2, 2019 outage?") often got a different year's post first. Each passage was indexed without its post's title or date, so nothing in the passage tied it to that incident. Three changes, each measured on all 322 questions:

1. **Punctuation-aware BM25 tokenizer.** Splitting on whitespace left `outage?` and `2019,` as tokens that never match `outage` or `2019`. The tokenizer in [`rag/text.py`](backend/rag/text.py) keeps `1.1.1.1` and `p99` whole.
2. **Contextual passage headers.** Each passage is indexed, embedded and reranked as `<title>. Published July 2, 2019. Section: <heading>` followed by the passage, with the date written the way questions write it. The stored passage the LLM reads is unchanged.
3. **Query instruction and weighted fusion.** Queries get bge-v1.5's retrieval instruction, and BM25 counts 1.5× in the rank fusion.

| Document Precision@1 | BM25 | Hybrid | Hybrid + reranker | Reranked, hand-written only |
|---|---:|---:|---:|---:|
| Before | 87.3% | 84.2% | 92.5% | 86.0% |
| + tokenizer | 91.3% | 84.5% | – | – |
| + headers in BM25 and embeddings, query instruction | 95.7% | 88.8% | 94.1% | 88.6% |
| + BM25 weighted 1.5× in fusion | 95.7% | 91.3% | 94.1% | 88.6% |
| + headers in reranker input | 95.7% | 91.3% | 96.6% | 91.2% |
| + rerank the top 8 candidates instead of 15 (shipped) | 95.7% | 91.3% | **96.9%** | **92.1%** |

Reranked passage Precision@1 rose from 74.2% to 79.5%. All configurations were compared on the same questions. Reranker rows come from full reranking runs, and fusion settings (RRF constant, list depth, weights) were swept on first-stage results. The weights were chosen on this same evaluation set. A [held-out check](#held-out-check-of-the-tuned-settings) shows this makes the published numbers optimistic by 1 to 3 questions.

What's left: 10 of 322 questions still get the wrong post first. In 4 of them the system returns the incident's own postmortem while the label names a quarterly summary or follow-up post about the same event, so those are arguably correct.

Two caveats:
- Generated questions favor BM25, because the LLM reuses the article's wording. The hand-written subset is the stricter test, and the quality gate checks it separately.
- BM25 alone still ranks the right post first more often than hybrid retrieval, even on hand-written questions (90.3% vs 85.1%). The reranker closes the gap, but whether vector search earns its cost here is an open question. Reranking BM25-only candidates is the next experiment.

### Held-out check of the tuned settings

The fusion weight, RRF constant, list depth and number of reranked candidates were chosen by looking at all 322 questions, so their scores on those questions are optimistic. [`evaluation/heldout_retrieval.py`](backend/evaluation/heldout_retrieval.py) measures by how much:
- It splits the questions into two halves **by source post**: every question about a post lands in the same half, and hand-written and generated questions are balanced across the halves (164 and 158 questions).
- On one half it sweeps 192 settings, picks the best by a fixed rule (document MRR, then passage MRR), and scores that setting on the other half.
- Then it swaps the halves, so every question is scored once by a setting chosen without it.

The script reproduces the published 96.9% and 79.5% for the shipped setting on all questions.

| All 322 questions, each scored while held out | Document P@1 | Passage P@1 | Hand-written document P@1 |
|---|---:|---:|---:|
| Setting chosen on the other half | **96.6%** | **78.6%** | **91.2%** |
| Shipped setting, chosen on all questions | 96.9% | 79.5% | 92.1% |
| Untuned defaults: equal weights, k=60, top 10 each, rerank 15 | 96.6% | 79.2% | 91.2% |

- **The published numbers are slightly optimistic.** On questions not used to choose the settings, document P@1 is 96.6% instead of 96.9% (1 question), and passage P@1 is 78.6% instead of 79.5% (3 questions).
- **Tuning these settings barely matters.** Across all 192 settings, document MRR on a half moves by at most 0.02. The two halves picked different winners (BM25 weighted 1.25×; 3× with k=20), and neither beat the untuned defaults on the other half.
- **The gain came from design changes, not tuning.** The rise from 92.5% to 96.9% in the ablations came from the tokenizer and the passage headers, which have no settings to fit. The untuned defaults reach 96.6% with them. Those changes were still developed while looking at the full question set, so they aren't held out in the same sense.

Full results, including the posts in each half: [`heldout_retrieval.json`](backend/data/eval/heldout_retrieval.json).

### Are the generated questions valid?

When the 208 generated questions were built, each was kept only if it named its incident and its evidence sentence and answer appeared in the article. To check them beyond that, [`evaluation/review_sample.py`](backend/evaluation/review_sample.py) draws a random sample of 40, one per post. It keeps the generator models' ratio: 31 from `gpt-oss-120b` and 9 from `gpt-oss-20b`. It writes a [review sheet](backend/data/eval/generated_review.md) with each question, its reference answer, its evidence quote and a link to the post.

| Check on the 40 sampled questions | Result |
|---|---:|
| Evidence quote found in the saved article | 40 / 40 |
| AI-assisted read against the articles: clear question, one right post, correct and supported answer | 40 / 40 |
| **Human review by the project author** | **40 / 40 valid** |

With 40 of 40 valid, the share of invalid questions among all 208 is likely under 7% (95% confidence, treating the one-per-post sample as random). Five evidence quotes were shortened with ellipses; every part is in the article. The AI-assisted read noted four minor issues, none of which makes a question wrong:
- one question gives away its answer (it asks for the discovery date of "the October 18, 2023 Okta incident"),
- one calls a contributing factor the root cause,
- one reference answer has a typo,
- one names no date but identifies its post by an AS number.

### Reranker latency on CPU

The deployed backend runs on CPU, where the cross-encoder was the slow part of every answer: about 14 seconds per question. Each option below was timed on the same 24 questions (4 CPU threads, mean time to rerank one question's candidates) and scored on all 322:

| Reranker setup | CPU time per question | Document P@1 | Passage P@1 | Passage Hit@3 | Hand-written document P@1 |
|---|---:|---:|---:|---:|---:|
| FlagEmbedding `FlagReranker`, 15 candidates (before) | 13.8 s | 96.6% | 78.9% | 91.6% | 91.2% |
| Direct `transformers` scorer, 15 candidates | 7.0 s | 96.6% | 78.9% | 91.6% | 91.2% |
| **Direct scorer, 8 candidates (shipped)** | **3.5 s** | **96.9%** | **79.5%** | **91.9%** | **92.1%** |
| 8 candidates, input cut to 384 tokens | 2.5 s | 96.3% | 76.1% | 90.1% | 91.2% |
| 8 candidates, input cut to 256 tokens | 1.7 s | 96.0% | 67.7% | 82.6% | 90.4% |
| 8 candidates, int8 dynamic quantization | 2.2 s | 95.3% | 72.0% | 89.4% | 90.4% |
| 8 candidates, int8 + 384 tokens | 1.6 s | 95.0% | 68.9% | 88.2% | 91.2% |
| No reranker (hybrid retrieval only) | 0 s | 91.3% | 65.8% | 83.9% | 85.1% |

- **Same model, half the time.** Scoring the pairs directly with `transformers` gives the same scores as FlagEmbedding's `FlagReranker` (within 2.4e-6 on 4,612 pairs) in half the CPU time. The wrapper's overhead, not the model, was half the cost.
- **8 candidates are enough.** Reranking hybrid retrieval's top 8 scores as well as reranking its top 15, so the extra 7 doubled the cost for nothing. At 5 candidates, passage Hit@3 starts to drop (88.5%).
- **Faster options cost accuracy where it matters.** Shorter inputs and int8 keep document accuracy close, but lose 3 to 12 points of passage P@1. That decides which text the LLM reads, so they were not shipped. Passages average 318 tokens with their header, so a 256-token limit cuts off most of them.

End to end, retrieval (hybrid search plus reranking) now takes about 4.3 seconds per question on CPU, down from about 14. Times depend on the machine; the relative costs are what carry over. `RERANK_CANDIDATES`, `RERANK_MAX_LENGTH` and `RERANK_INT8` switch between these setups without code changes.

The full per-method results, including a split by question source, are in `backend/data/eval/retrieval_metrics_summary.json`. The 19-post baseline is in `backend/data/eval/baseline_19_docs/`.

### Answer quality and refusal

Retrieval metrics show the right passage was found; these show what the user actually reads. [`evaluation/evaluate_answers.py`](backend/evaluation/evaluate_answers.py) runs the production answer path (reranked retrieval, the same prompt and date check, `gpt-oss-120b`) on 30 answerable questions (15 hand-written, 15 generated, fixed random sample) and on all 30 unanswerable ones.

| Answerable questions (30) | Result |
|---|---:|
| Answered rather than refused | 30 / 30 |
| Correct, compared with the reference answer | **29 / 30** (1 partially correct) |
| Every claim supported by the sources it cites | **30 / 30** |
| Citations point to a real source | 30 / 30 |

| Unanswerable questions (30) | Refused |
|---|---:|
| Near miss: the right post is found but doesn't contain the detail (for example, SLA credits paid after the Nov 18, 2025 outage) | **13 / 13** |
| Outage not in the corpus (for example, Fastly 2021, CrowdStrike 2024) | **6 / 6** |
| Out of scope (company facts, pricing, writing code) | 11 / 11 |
| **Total** | **30 / 30** |

How it's graded:
- **Refusal** uses the same `is_refusal` check the API uses to decide whether to show sources, not a keyword search over the whole answer.
- **Correctness and grounding** are graded by `qwen3.8-27b`, an LLM from a different family than the answer model, so it isn't grading its own model's answers. It sees the reference answer and the passages the answer cited.
- **Every verdict is saved** with the judge's reason in [`answer_eval_results.json`](backend/data/eval/answer_eval_results.json). All 60 verdicts of the first run were reviewed against the references and sources (an AI-assisted review, not independent human annotation), and the review agreed with the judge on every one. In the re-run after the fix below, every verdict except the fixed one matched the first run.

What it found, and the fix:
- **A question about the wrong year got an answer about a different incident.** Asked about a "March 3, 2026" outage that never happened, the first run described Cloudflare's March 3, 2013 outage (29 / 30 refused). The date headers that improve retrieval brought up a post from the same day of another year. The model couldn't check the year: it saw that post only as "Today's Outage Post Mortem", without its date. Two fixes, each enough on its own:
  - **The model sees each source's publication date**, and the prompt tells it to refuse when the sources are about a different date or year. With only this change, the model refused both questions whose sources come from other years.
  - **A check in code runs before the model is called.** If the question names a year that none of the passages given to the model mention, it declines without an LLM call ([`unsupported_years`](backend/rag/generation.py)). It has no settings to tune. On the retrieval benchmark it fires on 0 of the 198 answerable questions that name a year, and on 2 of the 18 unanswerable ones. The "How this answer was found" panel says when it declined.

  In the re-run, the March 3 question is refused and every other verdict is unchanged.
- **The partial answer** (October 25, 2022) named the faulty Tiered Cache release but missed the specific change, distributed tracing clearing control headers.

Caveats: 30 questions per set is small, so each question moves a result by 3.3 points. The 30 unanswerable questions were written for this benchmark and checked by searching the corpus for the asked-for detail.

## Security and abuse protection

The API is public and every answer spends LLM quota and CPU, so it is protected in layers (`backend/app/security.py`, `backend/rag/guardrails.py`):

**Rate limiting and capacity**
- Per client IP: 5 questions a minute, 30 an hour, 100 a day (sliding windows), plus a global daily cap, so no single client, or many IPs together, can exhaust the Groq quota.
- At most 4 answers generated at once, and 2 per client. These slots expire on their own, so a dropped connection can't hold one forever.
- Client IPs are read from the trusted proxy's `X-Forwarded-For` entry only. Entries a client adds itself are ignored, so forging the header doesn't reset the limit.
- Responses are `429` with `Retry-After`. Blocked attacks count toward the limit too, so repeated probing gets throttled.

**Prompt-injection guardrails**
- Input is normalized: Unicode NFKC, with zero-width and control characters stripped. This catches tricks like "ignore" split by a hidden zero-width character or full-width letters.
- Pattern checks catch attempts to override instructions, extract the system prompt, switch persona or jailbreak, and fake role or delimiter markers. Blocked requests never reach the LLM. The patterns are kept narrow so security questions about the corpus still pass: none of the 352 eval questions are flagged.
- Conversation history is sent by the client, so it's checked too, and it never enters the answer prompt. It's only used to rewrite a follow-up into a standalone question, which is checked again.
- The prompt fences sources and the question off as untrusted data, and limits answers to the corpus. A paraphrased attack that gets past the patterns is still refused by the model.
- If an answer starts reproducing the system prompt, it is withheld mid-stream.

**HTTP hardening**
- Request size limit (32 KB). Unknown fields are rejected. Validation errors don't echo the input back.
- Security headers on every response: `nosniff`, `DENY` framing, a strict CSP and HSTS. The server header is hidden.
- CORS allows only the production frontend (plus localhost outside production), with no credentials.
- No API docs in production. LLM and server errors are logged and replaced with generic messages.
- Timeouts on LLM calls and on each answer as a whole, and a cap on output tokens per answer.

All limits are set with environment variables (see `backend/.env.example`). Limits are kept in memory, which fits the single-instance deployment. Running several replicas would need a shared store such as Redis.

Tests: see [Testing and CI](#testing-and-ci).

## Known limitations

- **Small answer evaluation.** 30 answerable and 30 unanswerable questions, so each question moves a result by 3.3 points. It is limited by the free Groq quota (about 200,000 tokens a day per model).
- **Partly reviewed benchmark.** 168 of the 208 LLM-written questions were not individually reviewed; the sample of 40 suggests few are invalid. Generated questions also favor BM25, because they reuse the article's wording.
- **Vector search's value is unproven here.** Before reranking, BM25 alone ranks the right post first more often than hybrid retrieval. Reranking BM25-only candidates is the next experiment.
- **The year check covers years, not days.** A question about the wrong day in the right year still reaches the model, which then relies on the publication dates it is shown.
- **Single instance.** Rate limits are kept in memory; several replicas would need a shared store such as Redis.

## Design decisions

### Hybrid retrieval instead of pure vector search

Dense retrieval is powerful, but it can blur exact numbers, dates, and names. BM25 gives the system a strong fallback for exact matching and improves reliability on factual questions.

### Index passages with their post's title and date

Postmortems describe similar failures in similar words, so a passage alone often can't tell which incident it belongs to. Indexing each passage with its post's title, publication date and section lets a question that names an incident or a date find the right post. Of all the changes measured, this one gained the most.

### Reranking as a quality correction step

The first retrieval stage is fast but not always perfect. The reranker rechecks the top candidates with the query and each chunk together, which improves ordering and factual precision.

### Refuse to speculate

This system is intentionally strict: if the evidence is missing, it says so instead of inventing an answer. That includes evidence about the wrong incident: a question about a year no retrieved passage mentions is declined before the model is called, because the closest match is then a different outage ([details](#answer-quality-and-refusal)).

### CPU-friendly deployment, without a slow first answer

The backend runs on CPU, so it deploys anywhere without GPU setup. The cost is startup. On a development machine, a fresh server spent about 15 seconds importing PyTorch and loading the models, and the first search took 7.6 seconds instead of 3.7 while the models warmed up. That used to happen when the first visitor asked a question.

Now the work happens before anyone asks:
- **The server warms itself.** At startup it loads the pipeline and runs one search in the background (no LLM call), about 12 seconds locally. It answers health checks the whole time. The first question then streamed its full answer in 3.0 seconds.
- **The page wakes the server.** The frontend calls `/health` as soon as it opens, so a host that sleeps when idle starts up while the visitor reads and types. Until `/health` reports `"pipeline": "ready"`, the page says the first answer may be slower.

Model weights (about 1.5 GB) download when a container first starts, because baking them into the image would make it much larger. On a host that starts fresh containers, a volume mounted at `HF_HOME` keeps them between restarts.

The backend also runs on a free ARM server: [deploy/oracle](deploy/oracle/README.md) has a Compose file with automatic HTTPS, a server setup script and the steps.

## Try these on the live demo

- **A fact with a citation:** How long did the January 22, 2026 route leak last?
- **A root cause:** What caused the Cloudflare outage on February 20, 2026?
- **A follow-up:** ask "What caused it?" after either of the above, then open "How this answer was found" to see the rewritten search.
- **A refusal, because the detail isn't in the report:** How much did Cloudflare pay in SLA credits after the November 18, 2025 outage?
- **A refusal, because no report covers that year:** What caused Cloudflare's global outage on March 3, 2026?
