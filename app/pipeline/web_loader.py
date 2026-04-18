import requests
from bs4 import BeautifulSoup
from app.utils.logger import get_logger

logger = get_logger(__name__)

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; RAGBot/1.0)"}
REMOVE_TAGS = ["script", "style", "nav", "footer", "header", "aside", "form"]


def fetch_url(url: str) -> dict | None:
    try:
        resp = requests.get(url.strip(), headers=HEADERS, timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(REMOVE_TAGS):
            tag.decompose()
        text = soup.get_text(separator=" ", strip=True)
        if len(text.strip()) < 100:
            logger.warning(f"Too little content from: {url}")
            return None
        return {"text": text, "source_type": "web", "source_name": url}
    except Exception as e:
        logger.error(f"Failed to fetch {url}: {e}")
        return None


def load_urls(urls_file: str) -> list:
    try:
        with open(urls_file, "r") as f:
            urls = [l.strip() for l in f if l.strip() and not l.startswith("#")]
    except FileNotFoundError:
        logger.warning(f"URLs file not found: {urls_file}")
        return []

    results = [r for url in urls if (r := fetch_url(url)) is not None]
    logger.info(f"Loaded {len(results)} URLs")
    return results
