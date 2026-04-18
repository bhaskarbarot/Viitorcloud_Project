import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.pipeline.pdf_loader import load_all_pdfs
from app.pipeline.web_loader import load_urls
from app.pipeline.cleaner import clean_docs, deduplicate
from app.pipeline.chunker import chunk_all
from app.pipeline.embedder import embed_batch
from app.vectorstore.qdrant_store import vector_store
from app.utils.logger import get_logger

logger = get_logger(__name__)

PDF_FOLDER = os.path.join(os.path.dirname(__file__), "..", "data", "pdfs")
URLS_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "urls.txt")


def run():
    logger.info("Starting data pipeline")

    pdf_docs = load_all_pdfs(PDF_FOLDER)
    url_docs = load_urls(URLS_FILE)
    all_docs = pdf_docs + url_docs
    logger.info(f"Loaded {len(all_docs)} raw documents")

    all_docs = deduplicate(clean_docs(all_docs))
    logger.info(f"After cleaning: {len(all_docs)} documents")

    chunks = chunk_all(all_docs)
    if not chunks:
        logger.warning("No chunks to embed. Add PDFs or URLs first.")
        return

    texts = [c["text"] for c in chunks]
    logger.info(f"Embedding {len(texts)} chunks...")
    embeddings = embed_batch(texts)

    valid = [(c, e) for c, e in zip(chunks, embeddings) if e is not None]
    logger.info(f"Storing {len(valid)} valid embeddings")

    if valid:
        c_list, e_list = zip(*valid)
        vector_store.upsert(list(c_list), list(e_list))

    logger.info(f"Pipeline complete. Total vectors in store: {vector_store.count()}")


if __name__ == "__main__":
    try:
        run()
    finally:
        vector_store.close()
