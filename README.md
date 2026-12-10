# Cloudflare Incident RAG

[![CI](https://github.com/akashp2002/CLOUDFLARE_ASSISTANT/actions/workflows/ci.yml/badge.svg)](https://github.com/akashp2002/CLOUDFLARE_ASSISTANT/actions/workflows/ci.yml)

A friendly, full-stack Retrieval-Augmented Generation project that answers questions about Cloudflare incident reports using original public postmortems as the source of truth.

Instead of guessing, the system is designed to answer only from the retrieved context and clearly say when the information is not in the dataset.

## Why this project matters

This project combines:

- a React frontend for a clean user experience
- a FastAPI backend for query handling and orchestration
- Qdrant for vector search
- hybrid retrieval for better factual precision
- a reranker to improve result quality
- an LLM to generate grounded answers with citations

The goal is simple: help users ask factual questions like “How long did the January 2026 route leak incident last?” and get answers anchored in the actual incident documentation.

## System overview

```mermaid
flowchart LR
    A[User] --> B[React Frontend]
    B --> C[FastAPI Backend]
    C --> D[Hybrid Retrieval]
    D --> E[Qdrant Vector Search]
    D --> F[BM25 Keyword Search]
    E --> G[Reciprocal Rank Fusion]
    F --> G
    G --> H[Cross-Encoder Reranker]
    H --> I[Groq LLM]
    I --> J[Grounded Answer + Sources]
    J --> B
```

## How the pipeline works

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant API
    participant Retrieval
    participant Reranker
    participant LLM

    User->>Frontend: Ask a question
    Frontend->>API: Send query
    API->>Retrieval: Search incident corpus
    Retrieval-->>API: Relevant chunks
    API->>Reranker: Re-score top candidates
    Reranker-->>API: Better-ranked context
    API->>LLM: Answer using retrieved evidence only
    LLM-->>API: Final answer with citations
    API-->>Frontend: Response + source references
    Frontend-->>User: Display answer
```

## Project pipeline

1. Data ingestion
   - Collects 99 public Cloudflare postmortems and incident write-ups listed in `backend/data/sources.txt`
   - Saves cleaned markdown documents with metadata (already-saved posts are skipped)

2. Recursive chunking
   - Splits content by section headings first
   - Further splits long sections into smaller chunks
   - Preserves title, URL, and section context

3. Embedding generation
   - Uses BAAI/bge-m3 embeddings for semantic retrieval

4. Vector storage
   - Stores chunk embeddings in Qdrant
   - Enables similarity-based retrieval

5. Hybrid retrieval
   - Combines vector search and BM25 keyword search
   - Fuses them using Reciprocal Rank Fusion (RRF)

6. Reranking
   - Re-scores the best matches with a cross-encoder
   - Improves precision and ordering of results

7. Answer generation
   - Uses Groq-hosted Llama 3.3
   - Answers only from the retrieved context
   - Cites claims and declines when context is missing

8. Evaluation
   - Checks factuality, relevance, and refusal quality
   - Uses Ragas and custom unanswerable-question tests

9. Deployment
   - Docker Compose orchestrates backend, frontend, and Qdrant

## Tech stack

- Frontend: React + Vite
- Backend: FastAPI + Python
- Vector database: Qdrant
- Dense embeddings: BAAI/bge-m3
- Reranker: BAAI/bge-reranker-v2-m3
- LLM: Groq (Llama 3.3 70B)
- Evaluation: Ragas
- Observability: LangSmith
- Deployment: Docker Compose

## Features

- Search across Cloudflare incident postmortems
- Hybrid retrieval using both semantic and keyword matching
- Reranking for more accurate context selection
- Grounded answers with citations to source material
- Safe refusal behavior when the answer is not in the corpus
- Rate limiting and prompt-injection guardrails (see Security)
- Docker-based local setup for easy running

## Demo

Watch the project demo: [Cloudflare Incident RAG demo video](https://drive.google.com/drive/folders/1ZdlvbeZEOKODJM73g4LGiLWx57VzAWWp?usp=sharing)

## Quick start with Docker

1. Clone the repository
2. Create the environment file:

```bash
cp backend/.env.example backend/.env
```

3. Fill in your API keys and environment variables for Groq and LangSmith
   - Set `ENABLE_RERANKING=false` on Railway to skip loading the reranker model and reduce memory use. It defaults to `true`.
   - `QDRANT_COLLECTION` selects the Qdrant collection (default `cloudflare_incidents_v2`). It must match the `chunks_with_embeddings.json` that BM25 reads, because both come from the same pipeline run.
4. Start the stack:

```bash
docker compose up --build
```

5. Open these in your browser after startup:

- Frontend: http://localhost:3000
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
```

## Testing and CI

```bash
cd backend
pip install -r requirements.txt -r requirements-dev.txt
pytest                # 91 tests; no API keys, network or GPU needed
ruff check .
```

The tests cover:
- **Reciprocal Rank Fusion:** the scoring formula, tie-breaking, truncation and damping, plus the vector store and hybrid retriever on a small fixture corpus.
- **Citations:** the citation map (chunks grouped and numbered by document), citation parsing and refusal detection.
- **API:** streaming, follow-up rewriting, source filtering, guardrails, rate limits and error handling, with the LLM and retriever mocked.

[GitHub Actions](.github/workflows/ci.yml) runs three jobs on every push and pull request:

| Job | What it checks |
|---|---|
| Backend | `ruff` lint and the full `pytest` suite |
| Frontend | `oxlint` and a production build |
| **Retrieval quality gate** | Runs all 322 eval questions through BM25, vector, hybrid and reranked retrieval, then fails the build if a metric drops below its minimum in [`quality_thresholds.json`](backend/evaluation/quality_thresholds.json) |

The quality gate makes retrieval quality a merge requirement. A change that hurts retrieval, such as a chunking tweak, a different embedding model or a broken fusion step, fails CI before it ships. To fit in CI, the gate reuses cross-encoder scores from a committed cache, [`rerank_score_cache.json`](backend/data/eval/rerank_score_cache.json). Each score is keyed by model, settings, question and passage. The model is deterministic, so a cached score is exactly what it would return. Any pair not in the cache, such as new candidates after a retrieval change, is scored live, so code changes are still measured. A weekly scheduled run recomputes every score from scratch on CPU (about 90 minutes) to confirm the cache. The gate also runs vector search in memory over the committed embeddings file, which holds the same vectors as the production Qdrant collection, so it needs no secrets and gives the same result on every run. On the full eval set, all 24 metrics from in-memory search match the Qdrant run to four decimal places. Results are posted to the job summary and uploaded as an artifact.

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
│   │   ├── generation.py           #   prompt, context block, citation map
│   │   ├── query_rewriting.py      #   follow-up -> standalone question
│   │   ├── guardrails.py           #   prompt-injection checks, leak detection
│   │   ├── llm.py                  #   Groq model configuration
│   │   └── paths.py
│   ├── pipeline/                   # offline data pipeline: ingest -> chunk -> embed -> upload
│   ├── evaluation/                 # question generation, dataset, metrics, Ragas, quality gate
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
│   ├── src/                        # React app (components/, citations, markdown rendering)
│   ├── public/
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml
└── README.md
```

## Evaluation results

### Corpus

99 Cloudflare blog posts from 2012 to 2026, split into 1,204 passages. Most are postmortems of Cloudflare's own incidents, such as the July 2019 WAF regex outage, the November 2025 Bot Management outage and the 1.1.1.1 incidents. The rest are Cloudflare's analyses of outside outages (Facebook 2021, Rogers 2022, OVHcloud 2024), quarterly Internet disruption summaries and incident-style debugging deep dives. The source list is [`backend/data/sources.txt`](backend/data/sources.txt).

With five times more documents, the top five results are about 5% of the corpus instead of a quarter of it. That makes every retrieval metric harder to score well on, and more meaningful.

### Retrieval benchmark

322 answerable questions plus 10 that the corpus can't answer:

- **114 hand-written** questions with manually reviewed answers, covering the original 19 posts.
- **208 LLM-generated** questions covering the other 80 posts (Groq `gpt-oss-120b`, plus `gpt-oss-20b` for the last 17 posts after the free-tier daily limit). Each question had to name its incident, and was kept only if its evidence sentence and answer appear in the article. These are **not yet human-reviewed**, and are marked `"reviewed": false` in the dataset.

Supporting passages are matched automatically from each answer ([`evaluation/build_dataset.py`](backend/evaluation/build_dataset.py)). Chunk IDs are deterministic (`<doc>-<index>`), so labels survive re-chunking.

| All 322 questions | BM25 | Hybrid (BM25 + vector, RRF) | Hybrid + reranker |
|---|---:|---:|---:|
| Document Precision@1 | 87.3% | 84.2% | **92.5%** |
| Document MRR | 0.908 | 0.897 | **0.958** |
| Document NDCG@5 | 0.919 | 0.915 | **0.968** |
| Passage Precision@1 | 60.9% | 53.7% | **74.2%** |
| Passage MRR | 0.712 | 0.668 | **0.820** |
| Passage Hit@5 | 84.5% | 86.7% | **91.6%** |

The cross-encoder reranker improves top-1 passage precision by 20.5 points over hybrid retrieval. It improved MRR on 32% of questions and made it worse on 6%. Reranking is the expensive step. Scoring 15 candidates takes about 1.8 seconds per question on a laptop GPU and about 15 seconds on 4 CPU threads. First-stage retrieval (BM25, vector search and fusion) takes about 50 ms.

### Effect of growing the corpus

The same 114 hand-written questions, against the original 19 posts and against all 99:

| Hand-written questions, hybrid + reranker | 19 posts (290 passages) | 99 posts (1,204 passages) |
|---|---:|---:|
| Document Precision@1 | 96.5% | 86.0% |
| Document MRR | 0.980 | 0.920 |
| Passage Precision@1 | 81.6% | 72.8% |
| Passage MRR | 0.868 | 0.813 |

The drop is expected: each question now competes with five times as many similar postmortems. The reranker matters more in the larger corpus. On these questions it adds 8.8 points of document Precision@1 over hybrid retrieval, up from 4.4 points with 19 posts.

Two caveats:
- Generated questions favor BM25, because the LLM reuses the article's wording. The hand-written subset is the stricter test.
- Hybrid retrieval currently scores slightly below BM25 alone at the top rank, because equal-weight fusion lets weaker vector results displace exact keyword matches.

The full per-method results, including a split by question source, are in `backend/data/eval/retrieval_metrics_summary.json`. The 19-post baseline is in `backend/data/eval/baseline_19_docs/`.

### Answer quality and refusal

- Ragas Answer Correctness: 0.95
- Refusal accuracy: 100% (5 out of 5 deliberately unanswerable questions)

These answer-quality figures are from the latest reported evaluation run. The checked-in `backend/data/eval/ragas_results.csv` contains results from an older run.

## Security and abuse protection

The API is public and every answer spends LLM quota and CPU, so it is protected in layers (`backend/app/security.py`, `backend/rag/guardrails.py`):

**Rate limiting and capacity**
- Per client IP: 5 questions a minute, 30 an hour, 100 a day (sliding windows), plus a global daily cap, so no single client, or many IPs together, can exhaust the Groq quota.
- At most 4 answers generated at once, and 2 per client. These slots expire on their own, so a dropped connection can't hold one forever.
- Client IPs are read from the trusted proxy's `X-Forwarded-For` entry only. Entries a client adds itself are ignored, so forging the header doesn't reset the limit.
- Responses are `429` with `Retry-After`. Blocked attacks count toward the limit too, so repeated probing gets throttled.

**Prompt-injection guardrails**
- Input is normalized: Unicode NFKC, with zero-width and control characters stripped. This catches tricks like "ignore" split by a hidden zero-width character or full-width letters.
- Pattern checks catch attempts to override instructions, extract the system prompt, switch persona or jailbreak, and fake role or delimiter markers. Blocked requests never reach the LLM. The patterns are kept narrow so security questions about the corpus still pass: none of the 332 eval questions are flagged.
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

## Design decisions

### Hybrid retrieval instead of pure vector search

Dense retrieval is powerful, but it can blur exact numbers, dates, and names. BM25 gives the system a strong fallback for exact matching and improves reliability on factual questions.

### Reranking as a quality correction step

The first retrieval stage is fast but not always perfect. The reranker rechecks the top candidates with the query and each chunk together, which improves ordering and factual precision.

### Refuse to speculate

This system is intentionally strict: if the evidence is missing, it says so instead of inventing an answer. That is a major strength for a production-grade knowledge assistant.

### CPU-friendly deployment

The project is containerized to run efficiently on CPU-based environments, making local and portfolio deployment easier without requiring GPU setup.

## Example questions

- How long did the January 2026 route leak incident last?
- What caused the DNSSEC-related outage?
- Which incidents involved cache issues or worker failures?
- Which postmortems mention mitigation or rollback strategies?

