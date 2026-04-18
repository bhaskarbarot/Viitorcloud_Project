import requests
from app.config import OLLAMA_BASE_URL, OLLAMA_LLM_MODEL
from app.utils.helpers import truncate_text
from app.utils.logger import get_logger

logger = get_logger(__name__)

GENERATE_URL = f"{OLLAMA_BASE_URL}/api/generate"

NO_DATA_RESPONSE = (
    "Answer:\nI don't have enough information in the knowledge base to answer.\n\n"
    "Sources:\nNo relevant sources found in the knowledge base."
)


def build_context(chunks: list) -> str:
    parts = []
    for i, chunk in enumerate(chunks, 1):
        source = chunk.get("source_name", "unknown")
        parts.append(f"[{i}] (Source: {source})\n{truncate_text(chunk['text'], 800)}")
    return "\n\n".join(parts)


def build_sources(chunks: list) -> str:
    """Format per Practical_Task: Sources: 1. <metadata> \\n 2. ..."""
    seen: set[str] = set()
    lines: list[str] = []
    n = 0
    for chunk in chunks:
        src = chunk.get("source_name", "unknown")
        src_type = (chunk.get("source_type") or "").strip()
        key = f"{src_type}:{src}"
        if key in seen:
            continue
        seen.add(key)
        n += 1
        meta = f"{src_type} - {src}" if src_type else str(src)
        lines.append(f"{n}. {meta}")
    return "\n".join(lines) if lines else "No relevant sources found in the knowledge base."


class AnsweringAgent:
    def answer(self, query: str, chunks: list, memory: str = "") -> str:
        if not chunks:
            return NO_DATA_RESPONSE

        context = build_context(chunks)
        memory_block = memory.strip() if memory else "(none)"
        prompt = (
            f"You are a helpful assistant. Follow this priority when answering:\n"
            f"1) Use relevant facts from the conversation memory when they answer the question.\n"
            f"2) Supplement with the knowledge base context below.\n"
            f"3) If memory and context are insufficient, say you don't have enough information.\n"
            f"If the knowledge base context has conflicting information, mention it.\n\n"
            f"Conversation memory:\n{memory_block}\n\n"
            f"Knowledge base context:\n{context}\n\n"
            f"Question: {query}\n\n"
            f"Provide a clear, concise explanation only — do not write 'Answer:' or 'Sources:' headings yourself."
        )

        try:
            resp = requests.post(
                GENERATE_URL,
                json={"model": OLLAMA_LLM_MODEL, "prompt": prompt, "stream": False},
                timeout=60
            )
            resp.raise_for_status()
            answer_text = resp.json().get("response", "").strip()
        except Exception as e:
            logger.error(f"Answer generation failed: {e}")
            answer_text = "I encountered an error generating the answer. Please try again."

        sources = build_sources(chunks)
        return f"Answer:\n{answer_text}\n\nSources:\n{sources}"
