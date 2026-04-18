import atexit
import uuid
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from app.config import (
    QDRANT_HOST, QDRANT_PORT, COLLECTION_NAME, EMBEDDING_DIM, TOP_K,
    QDRANT_USE_EMBEDDED, QDRANT_LOCAL_PATH
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


_EMBEDDED_LOCK_HELP = (
    "Embedded Qdrant can only be opened by one process at a time. "
    "Fully stop Streamlit (Ctrl+C in its terminal), close other terminals running this app, "
    "and end stray Python processes in Task Manager if needed — then retry. "
    "Or use server Qdrant: set QDRANT_USE_EMBEDDED=false, run `docker run -p 6333:6333 qdrant/qdrant`. "
    "Default storage is under your user folder (~/.viitorcloud_rag/qdrant_data); override with QDRANT_LOCAL_PATH in .env."
)


class VectorStore:
    def __init__(self):
        self._closed = False
        if QDRANT_USE_EMBEDDED:
            try:
                self.client = QdrantClient(path=QDRANT_LOCAL_PATH)
            except RuntimeError as e:
                logger.error("%s Original: %s", _EMBEDDED_LOCK_HELP, e)
                raise RuntimeError(_EMBEDDED_LOCK_HELP) from e
            logger.info(f"Qdrant running in embedded mode at: {QDRANT_LOCAL_PATH}")
        else:
            self.client = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)
            logger.info(f"Qdrant connected at {QDRANT_HOST}:{QDRANT_PORT}")
        self._ensure_collection()

    def _ensure_collection(self):
        existing = [c.name for c in self.client.get_collections().collections]
        if COLLECTION_NAME not in existing:
            self.client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=VectorParams(size=EMBEDDING_DIM, distance=Distance.COSINE)
            )
            logger.info(f"Created collection: {COLLECTION_NAME}")
        else:
            logger.info(f"Collection ready: {COLLECTION_NAME}")

    def upsert(self, chunks: list, embeddings: list):
        points = []
        for chunk, embedding in zip(chunks, embeddings):
            if embedding is None:
                continue
            points.append(PointStruct(
                id=str(uuid.uuid4()),
                vector=embedding,
                payload={
                    "chunk_id": chunk["chunk_id"],
                    "text": chunk["text"],
                    "source_type": chunk["source_type"],
                    "source_name": chunk["source_name"],
                    "text_length": chunk["text_length"]
                }
            ))
        if points:
            self.client.upsert(collection_name=COLLECTION_NAME, points=points)
            logger.info(f"Upserted {len(points)} vectors")

    def search(self, query_embedding: list, limit: int = TOP_K) -> list:
        """Vector similarity search (qdrant-client 1.16+ uses query_points; older used search)."""
        try:
            if hasattr(self.client, "query_points"):
                resp = self.client.query_points(
                    collection_name=COLLECTION_NAME,
                    query=query_embedding,
                    limit=limit,
                    with_payload=True,
                )
                results = getattr(resp, "points", None) or []
            else:
                results = self.client.search(
                    collection_name=COLLECTION_NAME,
                    query_vector=query_embedding,
                    limit=limit,
                    with_payload=True,
                )

            rows = []
            for r in results:
                payload = r.payload or {}
                if hasattr(payload, "model_dump"):
                    payload = payload.model_dump()
                elif not isinstance(payload, dict):
                    try:
                        payload = dict(payload)
                    except Exception:
                        payload = {}
                sc = getattr(r, "score", None)
                rows.append({
                    "text": payload.get("text", ""),
                    "source_type": payload.get("source_type"),
                    "source_name": payload.get("source_name"),
                    "chunk_id": payload.get("chunk_id"),
                    "score": 0.0 if sc is None else float(sc),
                })
            return rows
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []

    def count(self) -> int:
        try:
            return self.client.get_collection(COLLECTION_NAME).points_count
        except Exception:
            return 0

    def close(self):
        """Close the Qdrant client before interpreter shutdown avoids noisy __del__ errors."""
        if self._closed:
            return
        self._closed = True
        try:
            self.client.close()
        except Exception:
            pass


class _LazyVectorStore:
    """Defer opening embedded Qdrant until first use (avoids import-time locks; tests can collect safely)."""

    __slots__ = ("_inst",)

    def __init__(self):
        self._inst: VectorStore | None = None

    def _get(self) -> VectorStore:
        if self._inst is None:
            self._inst = VectorStore()
        return self._inst

    def close(self):
        if self._inst is not None:
            self._inst.close()
            self._inst = None

    def __getattr__(self, name: str):
        return getattr(self._get(), name)


vector_store = _LazyVectorStore()


def _close_vector_store_at_exit():
    vector_store.close()


atexit.register(_close_vector_store_at_exit)
