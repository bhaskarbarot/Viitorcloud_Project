import re
from app.utils.helpers import normalize_whitespace
from app.utils.logger import get_logger

logger = get_logger(__name__)

BOILERPLATE = [
    r"cookie policy", r"privacy policy", r"all rights reserved",
    r"terms of service", r"subscribe to our newsletter", r"click here to",
]


def clean_text(text: str) -> str:
    text = normalize_whitespace(text)
    text = re.sub(r'[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f]', '', text)
    return text


def is_boilerplate(text: str) -> bool:
    lower = text.lower()
    return any(re.search(p, lower) for p in BOILERPLATE)


def deduplicate(docs: list) -> list:
    seen, unique = set(), []
    for doc in docs:
        fp = doc["text"][:200].strip()
        if fp not in seen:
            seen.add(fp)
            unique.append(doc)
    logger.info(f"Deduplicated: {len(docs)} -> {len(unique)} docs")
    return unique


def clean_docs(docs: list) -> list:
    result = []
    for doc in docs:
        text = clean_text(doc["text"])
        if len(text) < 100 or is_boilerplate(text):
            continue
        doc["text"] = text
        result.append(doc)
    return result
