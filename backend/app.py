"""
FastAPI backend for the RAG pipeline.
----------------------------------------
Wraps the existing retrieval + reranking + generation pipeline (Phases 6-8)
in a simple HTTP API, so a React frontend (or anything else) can query it
over the network instead of running Python scripts directly.

The heavy models (BGE-M3, reranker, BM25 index, Qdrant connection) are loaded
ONCE at server startup, not per-request -- this matters a lot for response
time, since reloading a ~2GB embedding model on every request would be very slow.

Install first:
    pip install fastapi uvicorn[standard]

Run with:
    uvicorn app:app --reload --port 8000
"""

from contextlib import asynccontextmanager
import asyncio
import os
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import json

from reranking import RerankingRetriever
from generate_answer import (
    SYSTEM_PROMPT,
    build_citation_map,
    build_context_block,
    extract_cited_numbers,
    is_refusal,
)
from llm_config import llm
from query_rewriting import rewrite_query

_reranking_setting = os.getenv("ENABLE_RERANKING", "true").strip().lower()
if _reranking_setting not in {"true", "false"}:
    raise ValueError("ENABLE_RERANKING must be set to 'true' or 'false'.")
ENABLE_RERANKING = _reranking_setting == "true"

# A simple in-memory holder for the retriever, so it's loaded once and reused
# across every request instead of being rebuilt each time.
retriever_holder: dict = {}


# @asynccontextmanager
# async def lifespan(app: FastAPI):
#     # Runs once when the server starts up -- loads all the heavy models/connections.
#     print("Loading RAG pipeline (this takes a moment on first startup)...")
#     retriever_holder["retriever"] = RerankingRetriever()
#     print("RAG pipeline ready. API is now serving requests.")
#     yield
#     # (nothing needed on shutdown for this project)
retriever_holder = {
    "retriever": None
}


app = FastAPI(title="Cloudflare Incident RAG API")

# Allows your React dev server (typically localhost:5173 for Vite, or
# localhost:3000 for Create React App) to call this API from the browser.
# In production, restrict allow_origins to your actual frontend's domain.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173","https://cloudflare-assistant.vercel.app", "http://localhost:5174", "http://localhost:3000","http://localhost:8081","http://localhost:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class QueryRequest(BaseModel):
    question: str
    history: list["HistoryMessage"] = []


class HistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


def sse(event: dict) -> str:
    return f"data: {json.dumps(event)}\n\n"


@app.get("/health")
def health_check():
    """Simple endpoint to confirm the server is up and the pipeline loaded correctly."""
    return {"status": "ok", "pipeline_loaded": "retriever" in retriever_holder}


@app.post("/query")
def query(request: QueryRequest):
    if not request.question or not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    question = request.question.strip()
    history = [message.model_dump() for message in request.history[-6:]]

    async def event_stream():
        # Follow-ups are rewritten into a standalone question before retrieval,
        # so "how long did it last?" searches for the incident it refers to and
        # a change of topic doesn't drag the previous topic into the search.
        search_query = question
        if history:
            yield sse({"type": "status", "stage": "rewrite", "text": "Understanding your follow-up..."})
            search_query = await rewrite_query(question, history)
            if search_query != question:
                yield sse({"type": "query", "text": search_query})

        yield sse({"type": "status", "stage": "search", "text": "Searching the knowledge base..."})

        if retriever_holder["retriever"] is None:
            print("Loading RAG pipeline...")
            retriever_holder["retriever"] = await asyncio.to_thread(
                RerankingRetriever,
                enabled=ENABLE_RERANKING,
            )

        retriever = retriever_holder["retriever"]
        chunks = await asyncio.to_thread(retriever.retrieve_and_rerank, search_query)

        if not chunks:
            yield sse({"type": "content", "text": "No relevant information found for this question."})
            yield sse({"type": "citations", "citations": [], "grounded": False})
            return

        context_block = build_context_block(chunks)
        citation_map = build_citation_map(chunks)

        history_block = "\n".join(
            f"{message['role'].title()}: {message['content']}" for message in history
        )
        conversation_context = (
            f"Conversation history:\n{history_block}\n\n"
            if history_block
            else ""
        )

        prompt = f"""{SYSTEM_PROMPT}

Context:
{context_block}

{conversation_context}Question: {search_query}

Answer (remember to cite sources using [1], [2], etc.):"""

        yield sse({"type": "status", "stage": "generate", "text": "Writing the answer..."})

        answer_parts: list[str] = []
        response_gen = await llm.astream_complete(prompt)
        async for chunk in response_gen:
            if chunk.delta:
                answer_parts.append(chunk.delta)
                yield sse({"type": "content", "text": chunk.delta})

        # Only the documents the answer actually cites are returned as sources,
        # and a refusal returns none: listing sources under "I couldn't find
        # this" would suggest the answer is backed by them.
        answer = "".join(answer_parts)
        refused = is_refusal(answer)
        cited = [] if refused else extract_cited_numbers(answer)
        citations = [
            {"number": num, **citation_map[num]}
            for num in cited
            if num in citation_map
        ]

        yield sse({
            "type": "citations",
            "citations": citations,
            "grounded": bool(citations),
        })

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )