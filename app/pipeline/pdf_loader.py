import os
from pypdf import PdfReader
from app.utils.logger import get_logger

logger = get_logger(__name__)


def load_pdf(path: str) -> list:
    if not os.path.exists(path):
        logger.warning(f"PDF not found: {path}")
        return []

    pages = []
    try:
        reader = PdfReader(path)
        source_name = os.path.basename(path)
        for page_num, page in enumerate(reader.pages):
            text = page.extract_text()
            if not text or len(text.strip()) < 50:
                continue
            pages.append({
                "text": text,
                "source_type": "pdf",
                "source_name": source_name,
                "page": page_num + 1
            })
        logger.info(f"Loaded {len(pages)} pages from {source_name}")
    except Exception as e:
        logger.error(f"Failed to load PDF {path}: {e}")

    return pages


def load_all_pdfs(folder: str) -> list:
    results = []
    if not os.path.exists(folder):
        logger.warning(f"PDF folder not found: {folder}")
        return results

    for filename in os.listdir(folder):
        if filename.lower().endswith(".pdf"):
            results.extend(load_pdf(os.path.join(folder, filename)))

    return results
