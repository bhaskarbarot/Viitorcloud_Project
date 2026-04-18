import re
import numpy as np

EXIT_PHRASES = {"bye", "goodbye", "thanks", "thank you", "done", "exit", "quit", "stop"}


def is_exit_intent(text: str) -> bool:
    normalized = text.strip().lower()
    if normalized in EXIT_PHRASES:
        return True
    for phrase in EXIT_PHRASES:
        if normalized.startswith(phrase):
            return True
    return False


def cosine_similarity(v1: list, v2: list) -> float:
    a, b = np.array(v1), np.array(v2)
    norm_a, norm_b = np.linalg.norm(a), np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(np.dot(a, b) / (norm_a * norm_b))


def normalize_whitespace(text: str) -> str:
    return re.sub(r'\s+', ' ', text).strip()


def truncate_text(text: str, max_chars: int = 1000) -> str:
    return text if len(text) <= max_chars else text[:max_chars] + "..."


def generate_chunk_id(source_name: str, index: int) -> str:
    clean = re.sub(r'[^a-zA-Z0-9]', '_', source_name)
    return f"{clean}_{index}"
