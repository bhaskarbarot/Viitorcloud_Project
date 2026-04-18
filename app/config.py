import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _default_embedded_qdrant_dir() -> str:
    """Keep vectors outside synced folders (e.g. OneDrive) — reduces Windows file-lock failures."""
    return str(Path.home() / ".viitorcloud_rag" / "qdrant_data")

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_LLM_MODEL = os.getenv("OLLAMA_LLM_MODEL", "mistral:7b-instruct")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
OLLAMA_SUMMARY_MODEL = os.getenv("OLLAMA_SUMMARY_MODEL", "phi3:mini")

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))

QDRANT_HOST = os.getenv("QDRANT_HOST", "localhost")
QDRANT_PORT = int(os.getenv("QDRANT_PORT", 6333))
# Use embedded local Qdrant by default (no Docker required)
QDRANT_USE_EMBEDDED = os.getenv("QDRANT_USE_EMBEDDED", "true").lower() == "true"
_raw_local = os.getenv("QDRANT_LOCAL_PATH")
QDRANT_LOCAL_PATH = (_raw_local.strip() if _raw_local else "") or _default_embedded_qdrant_dir()

COLLECTION_NAME = "rag_knowledge_base"
CHUNK_SIZE = 600
CHUNK_OVERLAP = 100
EMBEDDING_DIM = 768
CACHE_TTL = 3600
TOP_K = 5
# Cosine similarity floor for chunks (0–1). Too high drops valid matches for short queries vs long chunks.
# Override in .env: SIMILARITY_THRESHOLD=0.35
SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.35"))
