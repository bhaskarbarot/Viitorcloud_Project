import time
import requests
from app.config import OLLAMA_BASE_URL, OLLAMA_EMBED_MODEL
from app.cache.redis_client import cache
from app.utils.logger import get_logger

logger = get_logger(__name__)

EMBED_URL = f"{OLLAMA_BASE_URL}/api/embeddings"
BATCH_SIZE = 16


def embed_single(text: str) -> list | None:
    cached = cache.get_embedding(text)
    if cached:
        return cached
    try:
        resp = requests.post(
            EMBED_URL,
            json={"model": OLLAMA_EMBED_MODEL, "prompt": text},
            timeout=30
        )
        resp.raise_for_status()
        embedding = resp.json()["embedding"]
        cache.set_embedding(text, embedding)
        return embedding
    except Exception as e:
        logger.error(f"Embedding failed: {e}")
        return None


def embed_batch(texts: list) -> list:
    results = []
    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i:i + BATCH_SIZE]
        for text in batch:
            results.append(embed_single(text))
        if i + BATCH_SIZE < len(texts):
            time.sleep(0.05)
    return results


def embed_query(query: str) -> list | None:
    return embed_single(query)
