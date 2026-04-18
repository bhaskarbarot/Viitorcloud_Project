import time
import requests
from app.config import OLLAMA_BASE_URL, OLLAMA_LLM_MODEL, SIMILARITY_THRESHOLD, TOP_K
from app.pipeline.embedder import embed_query
from app.vectorstore.qdrant_store import vector_store
from app.cache.redis_client import cache
from app.utils.logger import get_logger

logger = get_logger(__name__)

GENERATE_URL = f"{OLLAMA_BASE_URL}/api/generate"


def reformulate_query(original: str, memory: str) -> str:
    if not memory.strip():
        return original
    prompt = (
        f"Conversation context:\n{memory}\n\n"
        f"Rewrite this question to be self-contained:\n{original}\n\n"
        f"Return only the rewritten question."
    )
    try:
        resp = requests.post(
            GENERATE_URL,
            json={"model": OLLAMA_LLM_MODEL, "prompt": prompt, "stream": False},
            timeout=15
        )
        resp.raise_for_status()
        return resp.json().get("response", original).strip()
    except Exception:
        return original


def run_search(query: str) -> list:
    embedding = embed_query(query)
    if embedding is None:
        logger.warning("embed_query returned None — check Ollama and OLLAMA_EMBED_MODEL")
        return []
    results = vector_store.search(embedding, limit=TOP_K)
    if not results:
        return []
    filtered = [r for r in results if r["score"] >= SIMILARITY_THRESHOLD]
    if filtered:
        return filtered
    # Threshold too strict for this query (common: short question vs long chunks scores ~0.3–0.5).
    best = results[0]["score"]
    logger.info(
        "No chunk >= SIMILARITY_THRESHOLD=%s (best score %.4f); using top-%d results anyway",
        SIMILARITY_THRESHOLD,
        best,
        min(len(results), TOP_K),
    )
    return results[:TOP_K]


class RetrievalAgent:
    def retrieve(self, query: str, memory: str = "") -> dict:
        start = time.time()
        reformulated = reformulate_query(query, memory)
        logger.info(f"Reformulated query: {reformulated}")

        results = run_search(reformulated)

        if not results and reformulated != query:
            logger.info("No results with reformulated query, retrying with original")
            results = run_search(query)

        latency = round(time.time() - start, 2)
        logger.info(f"Retrieved {len(results)} chunks in {latency}s")

        return {
            "chunks": results,
            "query_used": reformulated if results else query,
            "count": len(results),
            "latency": latency,
            "success": len(results) > 0
        }
