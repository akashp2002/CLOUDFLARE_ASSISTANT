"""
Phase 5: Store embeddings in Qdrant
-------------------------------------
Reads the chunks + embeddings from data/embeddings/chunks_with_embeddings.json
(Phase 4 output), creates a Qdrant collection sized for BGE-M3's dense vectors
(1024 dimensions), and uploads every chunk as a "point" -- Qdrant's term for one
stored vector + its associated payload (our chunk text + metadata).

Assumes Qdrant is already running locally via Docker on localhost:6333.

Install first:
    pip install qdrant-client
"""

import argparse
import json
import os
from dotenv import load_dotenv

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from rag.paths import DATA_DIR

load_dotenv()

EMBEDDINGS_PATH = DATA_DIR / "embeddings/chunks_with_embeddings.json"

# QDRANT_HOST = "localhost"
# QDRANT_PORT = 6333

QDRANT_URL = os.environ.get("QDRANT_URL")
QDRANT_API_KEY = os.environ.get("QDRANT_API_KEY")
QDRANT_HOST = os.environ.get("QDRANT_HOST", "localhost")
QDRANT_PORT = 6333
# Must match the collection the API reads (rag/retrieval.py). Override with
# QDRANT_COLLECTION or --collection to build a new collection without touching
# the one production is serving.
COLLECTION_NAME = os.environ.get("QDRANT_COLLECTION", "cloudflare_incidents_v2")
VECTOR_DIM = 384  # BAAI/bge-small-en-v1.5 dense embedding size
print("QDRANT_URL:", QDRANT_URL)
print("QDRANT_API_KEY:", "Loaded" if QDRANT_API_KEY else "Missing")
UPLOAD_BATCH_SIZE = 50  # how many points to upload per request


def load_chunks_with_embeddings() -> list[dict]:
    if not EMBEDDINGS_PATH.exists():
        raise FileNotFoundError(f"Expected {EMBEDDINGS_PATH} -- run Phase 4 first.")

    with open(EMBEDDINGS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    parser = argparse.ArgumentParser(description="Upload chunk embeddings to Qdrant.")
    parser.add_argument("--collection", default=COLLECTION_NAME, help="Target collection name.")
    parser.add_argument(
        "--recreate",
        action="store_true",
        help="Delete and rebuild the collection if it already exists.",
    )
    args = parser.parse_args()
    collection = args.collection

    chunks = load_chunks_with_embeddings()
    print(f"Loaded {len(chunks)} chunks with embeddings.")

    client = QdrantClient(
    url=QDRANT_URL,
    api_key=QDRANT_API_KEY,
)

    # Refuse to wipe an existing collection by accident: it may be the one the
    # live API is serving. Rebuilding it requires --recreate.
    if client.collection_exists(collection):
        if not args.recreate:
            raise SystemExit(
                f"Collection '{collection}' already exists. Pass --recreate to rebuild it, "
                "or --collection to upload to a new one."
            )
        client.delete_collection(collection)
        print(f"Deleted existing collection '{collection}'.")

    client.create_collection(
        collection_name=collection,
        vectors_config=VectorParams(size=VECTOR_DIM, distance=Distance.COSINE),
    )
    print(f"Created collection '{collection}' (dim={VECTOR_DIM}, distance=cosine).")

    # Build Qdrant "points" -- each point needs a unique id, the vector itself,
    # and a "payload" (arbitrary metadata stored alongside the vector, which
    # Qdrant returns to you on search -- this is how we get chunk text + citations
    # back later without a separate lookup).
    points = []
    for i, chunk in enumerate(chunks):
        if "embedding" not in chunk:
                    print(f"Missing embedding at chunk {i}")
                    print(chunk.keys())
                    raise Exception("Embedding missing")
         
        points.append(
            PointStruct(
                id=i,
          # Qdrant needs a unique int or UUID per point -- sequential int is simplest here
                vector=chunk["embedding"],
                payload={
                    "text": chunk["text"],
                    "chunk_id": chunk.get("node_id", ""),
                    "section_heading": chunk["metadata"].get("section_heading", ""),
                    "doc_id": chunk["metadata"].get("doc_id", ""),
                    "title": chunk["metadata"].get("title", ""),
                    "source_url": chunk["metadata"].get("source_url", ""),
                    "date": chunk["metadata"].get("date", ""),
                },
            )
        )

    print(f"Uploading {len(points)} points in batches of {UPLOAD_BATCH_SIZE}...")
    for start in range(0, len(points), UPLOAD_BATCH_SIZE):
        batch = points[start:start + UPLOAD_BATCH_SIZE]
        client.upsert(collection_name=collection, points=batch)
        print(f"  Uploaded {start + len(batch)}/{len(points)}")

    # Sanity check -- ask Qdrant how many points actually landed in the collection
    count = client.count(collection_name=collection).count
    print(f"\nDone. Collection '{collection}' now contains {count} points.")


if __name__ == "__main__":
    main()