import requests
from app.config import OLLAMA_BASE_URL, OLLAMA_SUMMARY_MODEL
from app.utils.logger import get_logger

logger = get_logger(__name__)

GENERATE_URL = f"{OLLAMA_BASE_URL}/api/generate"
MAX_HISTORY = 10


class MemoryAgent:
    def __init__(self):
        self.history = []
        self.summary = ""

    def update(self, query: str, answer: str):
        self.history.append({"query": query, "answer": answer})
        if len(self.history) >= MAX_HISTORY:
            self._summarize()

    def _summarize(self):
        if not self.history:
            return
        history_text = "\n".join(
            f"Q: {item['query']}\nA: {item['answer']}" for item in self.history
        )
        prompt = (
            f"Summarize this conversation in 3-4 sentences, preserving key facts:\n\n"
            f"{history_text}"
        )
        try:
            resp = requests.post(
                GENERATE_URL,
                json={"model": OLLAMA_SUMMARY_MODEL, "prompt": prompt, "stream": False},
                timeout=30
            )
            resp.raise_for_status()
            self.summary = resp.json().get("response", "").strip()
            self.history = []
            logger.info("Memory summarized")
        except Exception as e:
            logger.warning(f"Summary failed: {e}")

    def get_summary(self) -> str:
        recent = "\n".join(
            f"Q: {item['query']}\nA: {item['answer']}" for item in self.history[-3:]
        )
        if self.summary and recent:
            return f"Previous context: {self.summary}\n\nRecent:\n{recent}"
        return self.summary or recent

    def clear(self):
        self.history = []
        self.summary = ""
