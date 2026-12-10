"""
Phase 6: Hybrid retrieval (Vector + BM25)
---------------------------------------------
Combines two retrieval methods for every query:
  1. Vector search (Qdrant)  -- good at matching meaning/topic, even with different wording
  2. BM25 (keyword search)   -- good at matching exact words, numbers, names

Results from both are merged using Reciprocal Rank Fusion (RRF), which combines
rankings (not raw scores, since cosine similarity and BM25 scores aren't on the
same scale and can't be directly compared/averaged).

Install first:
    pip install qdrant-client rank-bm25 FlagEmbedding
"""

import json
import os
import time
from collections.abc import Sequence

import numpy as np
from dotenv import load_dotenv
from FlagEmbedding import FlagModel
from langsmith import traceable
from qdrant_client import QdrantClient
from rank_bm25 import BM25Okapi

from rag.paths import EMBEDDINGS_PATH
from rag.text import contextual_text, tokenize

load_dotenv()

# Qdrant Cloud connection (preferred if set) -- falls back to local
# host/port connection for local Docker/dev use if QDRANT_URL isn't set.
QDRANT_URL = os.environ.get("QDRANT_URL")
QDRANT_API_KEY = os.environ.get("QDRANT_API_KEY")
QDRANT_HOST = os.environ.get("QDRANT_HOST", "localhost")  # "qdrant" when run via Docker Compose
QDRANT_PORT = 6333
# Collection built by pipeline/upload_to_qdrant.py from data/embeddings/chunks_with_embeddings.json.
# BM25 reads that same file, so the two must come from the same pipeline run.
COLLECTION_NAME = os.environ.get("QDRANT_COLLECTION", "cloudflare_incidents_v3")
# "qdrant" (production) or "memory": exact cosine search over the embeddings
# file itself -- same vectors, no Qdrant needed (CI and offline evaluation).
VECTOR_BACKEND = os.environ.get("VECTOR_BACKEND", "qdrant").strip().lower()

EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
# bge-v1.5 is trained to embed short queries with this prefix (passages
# without it). Measured: +4 points document P@1 for vector search.
QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "
TOP_K_EACH = 10   # how many results to pull from EACH method before fusing
TOP_K_FINAL = 5   # how many fused results to return at the end
RRF_K = 60        # standard RRF damping constant -- higher = flatter weighting across ranks
# RRF weights (vector, BM25). BM25 counts 1.5x: on this corpus of named
# incidents, dates and figures it ranks the right post first more often than
# vector search (see README, "Retrieval ablations").
FUSION_WEIGHTS = (1.0, 1.5)


TRACE_HITS = 5   # hits per retriever kept in a trace


def trace_hit(hit: dict, score: float | None) -> dict:
    """The fields of one hit the UI's trace panel shows."""
    payload = hit["payload"]
    return {
        "chunk_id": hit["chunk_id"],
        "title": payload.get("title", ""),
        "section": payload.get("section_heading", ""),
        "date": payload.get("date", ""),
        "url": payload.get("source_url", ""),
        "score": None if score is None else round(float(score), 4),
    }


def chunk_payload(chunk: dict) -> dict:
    """The metadata stored with each chunk (same fields as the Qdrant payload)."""
    metadata = chunk.get("metadata", {})
    return {
        "text": chunk["text"],
        "chunk_id": chunk.get("node_id", ""),
        "section_heading": metadata.get("section_heading", ""),
        "doc_id": metadata.get("doc_id", ""),
        "title": metadata.get("title", ""),
        "source_url": metadata.get("source_url", ""),
        "date": metadata.get("date", ""),
    }


def reciprocal_rank_fusion(
    ranked_lists: Sequence[Sequence[dict]],
    k: int = RRF_K,
    top_k: int | None = None,
    weights: Sequence[float] | None = None,
) -> list[dict]:
    """
    Merges ranked result lists with Reciprocal Rank Fusion. Each item scores
    sum(1 / (k + rank)) over the lists it appears in (rank 0 = best), so items
    ranked well by several retrievers rise to the top. Uses ranks, not raw
    scores, because BM25 and cosine scores aren't on comparable scales.

    Each result is a dict with "chunk_id" and "payload". The payload kept for a
    chunk is the one from the first list it appears in. Ties keep first-seen
    order, so earlier lists win ties. weights (one per list, default 1.0)
    scale each list's contribution.
    """
    if weights is None:
        weights = [1.0] * len(ranked_lists)
    if len(weights) != len(ranked_lists):
        raise ValueError("weights must have one entry per ranked list")
    scores: dict[str, float] = {}
    payloads: dict[str, dict] = {}
    for weight, results in zip(weights, ranked_lists):
        for rank, result in enumerate(results):
            chunk_id = result["chunk_id"]
            scores[chunk_id] = scores.get(chunk_id, 0.0) + weight / (k + rank)
            payloads.setdefault(chunk_id, result["payload"])

    ranked = sorted(scores, key=lambda chunk_id: scores[chunk_id], reverse=True)
    if top_k is not None:
        ranked = ranked[:top_k]
    return [{"chunk_id": cid, "rrf_score": scores[cid], "payload": payloads[cid]} for cid in ranked]


class QdrantVectorStore:
    def __init__(self, collection: str = COLLECTION_NAME):
        self.collection = collection
        if QDRANT_URL:
            self.client = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)
        else:
            self.client = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)

    def search(self, query_vector: list[float], top_k: int) -> list[dict]:
        response = self.client.query_points(
            collection_name=self.collection, query=query_vector, limit=top_k
        )
        return [{"chunk_id": r.payload["chunk_id"], "payload": r.payload, "score": r.score} for r in response.points]


class InMemoryVectorStore:
    """Exact cosine search over the stored chunk embeddings."""

    def __init__(self, chunks: list[dict]):
        matrix = np.asarray([chunk["embedding"] for chunk in chunks], dtype=np.float32)
        self.matrix = matrix / np.linalg.norm(matrix, axis=1, keepdims=True)
        self.payloads = [chunk_payload(chunk) for chunk in chunks]

    def search(self, query_vector: list[float], top_k: int) -> list[dict]:
        query = np.asarray(query_vector, dtype=np.float32)
        scores = self.matrix @ (query / np.linalg.norm(query))
        best = np.argsort(-scores, kind="stable")[:top_k]
        return [
            {"chunk_id": self.payloads[i]["chunk_id"], "payload": self.payloads[i], "score": float(scores[i])}
            for i in best
        ]


class HybridRetriever:
    def __init__(self, vector_backend: str = VECTOR_BACKEND, embed_model=None, chunks: list[dict] | None = None):
        if chunks is None:
            print("Loading chunk data (for BM25 indexing)...")
            with open(EMBEDDINGS_PATH, "r", encoding="utf-8") as f:
                chunks = json.load(f)
        self.chunks = chunks

        # BM25 indexes each passage with its title/date/section header (rag/text.py),
        # the same text the stored embeddings were computed from.
        self.bm25 = BM25Okapi([tokenize(contextual_text(chunk)) for chunk in self.chunks])
        print(f"BM25 index built over {len(self.chunks)} chunks.")

        if embed_model is None:
            print(f"Loading {EMBEDDING_MODEL} for query embedding...")
            embed_model = FlagModel(
                EMBEDDING_MODEL, use_fp16=False, devices=os.environ.get("EMBED_DEVICE") or None
            )
        self.embed_model = embed_model

        if vector_backend == "memory":
            print("Using in-memory vector search over the embeddings file.")
            self.vector_store = InMemoryVectorStore(self.chunks)
        elif vector_backend == "qdrant":
            print(f"Connecting to Qdrant (collection {COLLECTION_NAME})...")
            self.vector_store = QdrantVectorStore()
        else:
            raise ValueError(f"VECTOR_BACKEND must be 'qdrant' or 'memory', got {vector_backend!r}")
        print("HybridRetriever ready.\n")

    @traceable(name="vector_search", run_type="retriever")
    def vector_search(self, query: str, top_k: int = TOP_K_EACH) -> list[dict]:
        """Embeds the query and returns the closest chunks."""
        query_vector = self.embed_model.encode([QUERY_INSTRUCTION + query])[0].tolist()
        return self.vector_store.search(query_vector, top_k)

    @traceable(name="bm25_search", run_type="retriever")
    def bm25_search(self, query: str, top_k: int = TOP_K_EACH) -> list[dict]:
        """Scores every chunk against the query using BM25 and returns the top matches."""
        scores = self.bm25.get_scores(tokenize(query))
        scored_chunks = sorted(zip(self.chunks, scores), key=lambda pair: pair[1], reverse=True)[:top_k]
        return [
            {"chunk_id": chunk.get("node_id", ""), "payload": chunk_payload(chunk), "score": float(score)}
            for chunk, score in scored_chunks
        ]

    @traceable(name="hybrid_search", run_type="chain")
    def hybrid_search(self, query: str, top_k: int = TOP_K_FINAL, trace: dict | None = None) -> list[dict]:
        """
        Vector and BM25 results merged with Reciprocal Rank Fusion. If trace is
        a dict, each stage's top hits and timing are recorded in it (shown in
        the UI's "How this answer was found" panel).
        """
        start = time.perf_counter()
        vector_hits = self.vector_search(query)
        vector_done = time.perf_counter()
        bm25_hits = self.bm25_search(query)
        bm25_done = time.perf_counter()
        fused = reciprocal_rank_fusion(
            [vector_hits, bm25_hits], k=RRF_K, top_k=top_k, weights=FUSION_WEIGHTS,
        )
        if trace is not None:
            trace["vector"] = [trace_hit(hit, hit["score"]) for hit in vector_hits[:TRACE_HITS]]
            trace["bm25"] = [trace_hit(hit, hit["score"]) for hit in bm25_hits[:TRACE_HITS]]
            trace["passages"] = len(self.chunks)
            trace["fusion"] = {"method": "rrf", "k": RRF_K, "weights": {"vector": FUSION_WEIGHTS[0], "bm25": FUSION_WEIGHTS[1]}}
            trace.setdefault("timings_ms", {}).update({
                "vector": round((vector_done - start) * 1000),
                "bm25": round((bm25_done - vector_done) * 1000),
            })
        return fused


if __name__ == "__main__":
    retriever = HybridRetriever()

    test_query = "How many Gbps of traffic were discarded during the Miami route leak?"
    print(f"Query: {test_query}\n")

    results = retriever.hybrid_search(test_query)
    for i, r in enumerate(results, 1):
        print(f"--- Result {i} (RRF score: {r['rrf_score']:.4f}) ---")
        print(f"Title: {r['payload'].get('title', '')}")
        print(f"Section: {r['payload'].get('section_heading', '')}")
        print(f"Text preview: {r['payload'].get('text', '')[:200]}...")
        print()

    # Verification: confirm the exact "12Gbps" figure actually appears in one of the
    # retrieved chunks -- this confirms BM25 (the keyword-matching half of hybrid search)
    # successfully caught a precise number, not just a general topic match.
    print("=== Verification: checking for exact figure match ===")
    found = False
    for r in results:
        if "12Gbps" in r["payload"]["text"] or "12 Gbps" in r["payload"]["text"]:
            print(f"FOUND the exact figure in: {r['payload']['title']} - {r['payload']['section_heading']}")
            found = True
    if not found:
        print("The exact figure was NOT found in any of the top results.")