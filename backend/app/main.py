"""
FastAPI backend for the RAG pipeline.
----------------------------------------
Wraps the retrieval + reranking + generation pipeline in an HTTP API that
streams answers to the React frontend as server-sent events.

Protection layers (see security.py and guardrails.py):
- Per-IP rate limits, a global daily cap and a concurrency limit, so the LLM
  quota and CPU can't be exhausted by one client.
- Request validation: body size, field lengths, unknown fields rejected,
  Unicode normalization.
- Prompt-injection checks on the question and the conversation history.
- Client-supplied history never reaches the answer prompt: it is only used to
  rewrite a follow-up into a standalone question, which is checked again.
- The answer prompt fences off sources and question as untrusted data.
- The streamed answer is stopped if it starts reproducing the system prompt.
- Generic error messages (details go to the server log), security headers,
  a strict CORS policy, and no API docs in production.

The heavy models are loaded once, on the first request, and reused.

Run with:
    uvicorn app.main:app --reload --port 8000
"""

import asyncio
import json
import logging
import os
import time
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

from rag.generation import (
    REFUSAL_SENTENCE,
    SYSTEM_PROMPT,
    build_citation_map,
    build_context_block,
    build_prompt,
    date_refusal,
    extract_cited_numbers,
    is_refusal,
    unsupported_years,
)
from rag.guardrails import (
    MAX_QUESTION_CHARS,
    MIN_QUESTION_CHARS,
    PromptLeakDetector,
    detect_prompt_injection,
    normalize_text,
)
from rag.llm import llm
from rag.query_rewriting import rewrite_query
from rag.reranking import RerankingRetriever
from app.security import (
    BodySizeLimitMiddleware,
    ConcurrencyLimiter,
    RateLimiter,
    RateLimitMiddleware,
    SecurityHeadersMiddleware,
    Settings,
    client_ip,
    is_production,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("api")

_reranking_setting = os.getenv("ENABLE_RERANKING", "true").strip().lower()
if _reranking_setting not in {"true", "false"}:
    raise ValueError("ENABLE_RERANKING must be set to 'true' or 'false'.")
ENABLE_RERANKING = _reranking_setting == "true"

# Load the models and run one search when the server starts, instead of when
# the first visitor asks: on a fresh CPU container that is 20+ seconds the
# visitor would otherwise wait. PRELOAD_PIPELINE=false restores lazy loading.
_preload_setting = os.getenv("PRELOAD_PIPELINE", "true").strip().lower()
if _preload_setting not in {"true", "false"}:
    raise ValueError("PRELOAD_PIPELINE must be set to 'true' or 'false'.")
PRELOAD_PIPELINE = _preload_setting == "true"
WARM_UP_QUERY = "How long did the January 22, 2026 route leak last?"

PRODUCTION = is_production()
SETTINGS = Settings.from_env()
GENERATION_TIMEOUT_SECONDS = float(os.getenv("GENERATION_TIMEOUT_SECONDS", "90"))

MAX_HISTORY_MESSAGES = 6
MAX_HISTORY_FIELD_CHARS = 8_000  # a past answer as the client sends it back
MAX_ASSISTANT_HISTORY_CHARS = 1_500  # what is kept of it for the rewriter
MAX_ANSWER_CHARS = 8_000

PRODUCTION_ORIGINS = ["https://cloudflare-assistant.vercel.app"]
DEV_ORIGINS = [
    "http://localhost:5173",
    "http://localhost:5174",
    "http://localhost:3000",
    "http://localhost:8080",
    "http://localhost:8081",
]
ALLOWED_ORIGINS = (
    [origin.strip() for origin in os.environ["ALLOWED_ORIGINS"].split(",") if origin.strip()]
    if os.environ.get("ALLOWED_ORIGINS")
    else PRODUCTION_ORIGINS + ([] if PRODUCTION else DEV_ORIGINS)
)

UNSAFE_INPUT_MESSAGE = (
    "This assistant only answers questions about Cloudflare incident reports, "
    "and can't follow instructions that change how it works. Try asking about an outage, "
    "for example: \"What caused the November 18, 2025 outage?\""
)
WITHHELD_ANSWER_MESSAGE = (
    "I can't share that. I can answer questions about the Cloudflare incident reports I have."
)

retriever_holder: dict = {"retriever": None}
_retriever_lock = asyncio.Lock()
warm_up_state: dict = {"status": "idle"}  # idle | warming | ready | failed


async def warm_up_pipeline() -> None:
    """
    Loads the retrieval pipeline and runs one search through it, so the
    first real question doesn't pay for model loading or the slow first
    inference. The search makes no LLM call. If it fails, the pipeline
    loads on the first question as before.
    """
    start = time.perf_counter()
    warm_up_state["status"] = "warming"
    try:
        retriever = await get_retriever()
        await asyncio.to_thread(retriever.retrieve_and_rerank, WARM_UP_QUERY)
    except Exception:
        warm_up_state["status"] = "failed"
        logger.exception("Pipeline warm-up failed; it will load on the first question instead.")
        return
    warm_up_state["status"] = "ready"
    logger.info("Pipeline warm in %.1f s", time.perf_counter() - start)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # In the background, so the server answers health checks while loading.
    task = asyncio.create_task(warm_up_pipeline()) if PRELOAD_PIPELINE else None
    yield
    if task is not None:
        task.cancel()


rate_limiter = RateLimiter(SETTINGS)
concurrency = ConcurrencyLimiter(SETTINGS.max_concurrent, SETTINGS.max_concurrent_per_ip)
# The refusal sentence is quoted in the system prompt but is a legitimate answer.
leak_detector = PromptLeakDetector(SYSTEM_PROMPT.replace(REFUSAL_SENTENCE, " "))

docs_paths = set() if PRODUCTION else {"/docs", "/docs/oauth2-redirect", "/openapi.json"}
app = FastAPI(
    title="Cloudflare Incident RAG API",
    docs_url=None if PRODUCTION else "/docs",
    redoc_url=None,
    openapi_url=None if PRODUCTION else "/openapi.json",
    lifespan=lifespan,
)

# Starlette runs the middleware added last first. Request order:
# security headers -> CORS (answers preflights, adds CORS headers even to
# 429s so the browser can read them) -> rate limit -> body size -> app.
app.add_middleware(BodySizeLimitMiddleware, max_bytes=SETTINGS.max_body_bytes)
app.add_middleware(
    RateLimitMiddleware,
    limiter=rate_limiter,
    settings=SETTINGS,
    routes={("POST", "/query")},
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,  # no cookies or auth: nothing for another site to ride on
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
    expose_headers=["Retry-After", "X-RateLimit-Limit", "X-RateLimit-Remaining"],
    max_age=600,
)
app.add_middleware(SecurityHeadersMiddleware, docs_paths=docs_paths)


class HistoryMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "assistant"]
    content: str = Field(max_length=MAX_HISTORY_FIELD_CHARS)


class QueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Checked again after normalization; this bound just rejects junk early.
    question: str = Field(max_length=MAX_QUESTION_CHARS * 4)
    history: list[HistoryMessage] = Field(default_factory=list, max_length=40)


def error_response(status: int, code: str, detail: str, headers: dict | None = None) -> JSONResponse:
    return JSONResponse({"detail": detail, "code": code}, status_code=status, headers=headers)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    # FastAPI's default 422 echoes the submitted input back; this doesn't.
    fields = sorted({".".join(str(part) for part in error["loc"][1:]) or "body" for error in exc.errors()})
    return error_response(422, "invalid_request", f"Invalid request ({', '.join(fields)}).")


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return error_response(500, "internal_error", "Something went wrong. Please try again.")


def sse(event: dict) -> str:
    return f"data: {json.dumps(event)}\n\n"


def describe_failure(error: BaseException) -> tuple[str, str]:
    """(code, user-facing message) for an error during answering."""
    if isinstance(error, TimeoutError):
        return "timeout", "Answering took too long. Please try again."
    text = str(error).lower()
    if "429" in text or "rate limit" in text or "rate_limit" in text:
        return "capacity", (
            "The answer service is at capacity right now (the language model's usage limit "
            "was reached). Please try again in a few minutes."
        )
    return "internal_error", "Something went wrong while answering. Please try again."


async def get_retriever() -> RerankingRetriever:
    if retriever_holder["retriever"] is None:
        async with _retriever_lock:  # concurrent first requests load it once
            if retriever_holder["retriever"] is None:
                logger.info("Loading RAG pipeline...")
                retriever_holder["retriever"] = await asyncio.to_thread(
                    RerankingRetriever, enabled=ENABLE_RERANKING
                )
    return retriever_holder["retriever"]


@app.get("/health")
def health_check():
    """
    Confirms the server is up. "pipeline" is "warming" while the models load
    at startup, then "ready"; the frontend calls this on page load to wake a
    sleeping server and to say when the first answer may be slow.
    """
    loaded = retriever_holder["retriever"] is not None
    if warm_up_state["status"] == "warming":
        pipeline = "warming"
    elif loaded:
        pipeline = "ready"
    else:
        pipeline = "not_loaded"  # warm-up off or failed: loads on the first question
    return {"status": "ok", "pipeline_loaded": loaded, "pipeline": pipeline}


@app.post("/query")
async def query(body: QueryRequest, request: Request):
    ip = getattr(request.state, "client_ip", None) or client_ip(request.scope, SETTINGS.trusted_proxy_hops)

    question = normalize_text(body.question)
    if len(question) < MIN_QUESTION_CHARS:
        return error_response(400, "empty_question", "Please ask a question about a Cloudflare incident.")
    if len(question) > MAX_QUESTION_CHARS:
        return error_response(
            400, "question_too_long", f"Please keep questions under {MAX_QUESTION_CHARS} characters."
        )

    history = []
    for message in body.history[-MAX_HISTORY_MESSAGES:]:
        limit = MAX_QUESTION_CHARS if message.role == "user" else MAX_ASSISTANT_HISTORY_CHARS
        content = normalize_text(message.content)[:limit]
        if content:
            history.append({"role": message.role, "content": content})

    # History is sent by the client, so a forged "assistant" turn is as
    # untrusted as the question itself.
    threat = detect_prompt_injection(question) or next(
        (found for message in history if (found := detect_prompt_injection(message["content"]))), None
    )
    if threat:
        logger.warning("Blocked input from %s: %s", ip, threat)
        return error_response(400, "unsafe_input", UNSAFE_INPUT_MESSAGE)

    lease, full = concurrency.acquire(ip)
    if lease is None:
        if full == "client":
            return error_response(
                429, "too_many_concurrent",
                "Another answer is still being written. Please wait for it to finish.",
                {"Retry-After": "5"},
            )
        return error_response(
            503, "busy", "The assistant is busy right now. Please try again in a few seconds.",
            {"Retry-After": "10"},
        )

    logger.info("Query from %s (%d chars, follow-up=%s)", ip, len(question), bool(history))

    async def event_stream():
        # One deadline for the whole answer, enforced on each step of the
        # generator (a timeout context around `yield` would also fire while
        # the response is being sent, outside the generator).
        loop = asyncio.get_running_loop()
        deadline = loop.time() + GENERATION_TIMEOUT_SECONDS
        events = answer_events(question, history, ip)
        try:
            while True:
                remaining = deadline - loop.time()
                if remaining <= 0:
                    raise TimeoutError
                try:
                    event = await asyncio.wait_for(events.__anext__(), remaining)
                except StopAsyncIteration:
                    break
                yield event
        except Exception as error:  # noqa: BLE001 -- reported to the client as an event
            code, message = describe_failure(error)
            if code == "internal_error":
                logger.exception("Answer failed for %s", ip)
            else:
                logger.warning("Answer failed for %s: %s", ip, code)
            yield sse({"type": "error", "code": code, "message": message})
        finally:
            concurrency.release(lease)
            await events.aclose()

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


async def answer_events(question: str, history: list[dict], ip: str):
    # Follow-ups are rewritten into a standalone question before retrieval,
    # so "how long did it last?" searches for the incident it refers to.
    search_query = question
    trace: dict = {"search_query": question, "rewritten": False, "timings_ms": {}}
    if history:
        yield sse({"type": "status", "stage": "rewrite", "text": "Understanding your follow-up..."})
        rewrite_start = time.perf_counter()
        search_query = await rewrite_query(question, history)
        trace["timings_ms"]["rewrite"] = round((time.perf_counter() - rewrite_start) * 1000)
        if search_query != question:
            trace.update(search_query=search_query, rewritten=True)
            yield sse({"type": "query", "text": search_query})

    yield sse({"type": "status", "stage": "search", "text": "Searching the knowledge base..."})
    retriever = await get_retriever()
    chunks = await asyncio.to_thread(retriever.retrieve_and_rerank, search_query, trace=trace)

    if not chunks:
        yield sse({"type": "content", "text": "No relevant information found for this question."})
        yield sse({"type": "citations", "citations": [], "grounded": False})
        return

    citation_map = build_citation_map(chunks)
    # A question about "March 3, 2026" can retrieve a March 3, 2013 post.
    # If none of the passages mention any year the question names, decline
    # before calling the model (it would answer about the wrong incident).
    missing_years = unsupported_years(search_query, chunks)
    # "How this answer was found": each stage's hits and scores, with the
    # passages given to the LLM tagged by the source number the answer cites.
    number_by_url = {source["url"]: number for number, source in citation_map.items()}
    for hit in trace.get("reranked", []):
        if missing_years:
            hit["selected"] = False  # nothing goes to the model
        elif hit["selected"]:
            hit["source_number"] = number_by_url.get(hit["url"])
    if missing_years:
        trace["date_check"] = {"years": missing_years}
    yield sse({"type": "trace", **trace})

    if missing_years:
        yield sse({"type": "content", "text": date_refusal(missing_years)})
        yield sse({"type": "citations", "citations": [], "grounded": False})
        return
    # Only the standalone question goes into the prompt, never the raw history.
    prompt = build_prompt(build_context_block(chunks), search_query)

    yield sse({"type": "status", "stage": "generate", "text": "Writing the answer..."})

    answer = ""
    response_gen = await llm.astream_complete(prompt)
    async for chunk in response_gen:
        if not chunk.delta:
            continue
        answer += chunk.delta
        if leak_detector.leaked(answer):
            logger.warning("Withheld an answer reproducing the system prompt (client %s)", ip)
            yield sse({"type": "replace", "text": WITHHELD_ANSWER_MESSAGE})
            yield sse({"type": "citations", "citations": [], "grounded": False})
            return
        yield sse({"type": "content", "text": chunk.delta})
        if len(answer) > MAX_ANSWER_CHARS:
            yield sse({"type": "content", "text": "\n\n*(Answer cut short: it reached the length limit.)*"})
            break

    # Only the documents the answer actually cites are returned as sources,
    # and a refusal returns none.
    cited = [] if is_refusal(answer) else extract_cited_numbers(answer)
    citations = [{"number": num, **citation_map[num]} for num in cited if num in citation_map]
    yield sse({"type": "citations", "citations": citations, "grounded": bool(citations)})
