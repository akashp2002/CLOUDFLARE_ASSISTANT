"""Project paths, resolved from this file so scripts work from any directory."""

from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BACKEND_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
CHUNKS_DIR = DATA_DIR / "chunks"
EMBEDDINGS_DIR = DATA_DIR / "embeddings"
EMBEDDINGS_PATH = EMBEDDINGS_DIR / "chunks_with_embeddings.json"
EVAL_DIR = DATA_DIR / "eval"
SOURCES_PATH = DATA_DIR / "sources.txt"
