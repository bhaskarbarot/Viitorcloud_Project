from app.config import CHUNK_SIZE, CHUNK_OVERLAP
from app.utils.helpers import generate_chunk_id
from app.utils.logger import get_logger

logger = get_logger(__name__)


def split_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list:
    words = text.split()
    chunks, start = [], 0
    while start < len(words):
        chunk = " ".join(words[start:start + chunk_size])
        chunks.append(chunk)
        start += chunk_size - overlap
    return chunks


def chunk_document(doc: dict) -> list:
    source_name = doc.get("source_name", "unknown")
    source_type = doc.get("source_type", "unknown")
    result = []
    for i, text in enumerate(split_text(doc["text"])):
        if len(text.strip()) < 50:
            continue
        result.append({
            "chunk_id": generate_chunk_id(source_name, i),
            "text": text,
            "source_type": source_type,
            "source_name": source_name,
            "text_length": len(text)
        })
    return result


def chunk_all(docs: list) -> list:
    all_chunks = []
    for doc in docs:
        all_chunks.extend(chunk_document(doc))
    logger.info(f"Total chunks: {len(all_chunks)}")
    return all_chunks
