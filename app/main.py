from app.agents.retrieval_agent import RetrievalAgent
from app.agents.answering_agent import AnsweringAgent
from app.agents.memory_agent import MemoryAgent
from app.cache.redis_client import cache
from app.pipeline.embedder import embed_query
from app.utils.helpers import is_exit_intent, cosine_similarity
from app.utils.logger import get_logger

logger = get_logger(__name__)

REPEAT_SIMILARITY_THRESHOLD = 0.95
FALLBACK_MESSAGE = (
    "Answer:\nI don't have enough information in the knowledge base to answer.\n\n"
    "Sources:\nNo relevant sources found in the knowledge base."
)
REPEAT_NOTICE = "You already asked this earlier; here is the same answer."


class ConversationEngine:
    def __init__(self):
        self.retrieval_agent = RetrievalAgent()
        self.answering_agent = AnsweringAgent()
        self.memory_agent = MemoryAgent()
        self.retrieval_failures = 0
        self.last_query_embedding = None
        self.last_answer = None

    def _is_repeated_query(self, query: str) -> bool:
        if self.last_query_embedding is None:
            return False
        current_emb = embed_query(query)
        if current_emb is None:
            return False
        sim = cosine_similarity(self.last_query_embedding, current_emb)
        return sim >= REPEAT_SIMILARITY_THRESHOLD

    def chat(self, user_input: str) -> tuple[str, bool]:
        if is_exit_intent(user_input):
            self.memory_agent.clear()
            return "Session ended. Goodbye!", True

        cached = cache.get_result(user_input)
        if cached:
            logger.info("Returning cached result")
            return cached["answer"], False

        if self._is_repeated_query(user_input):
            logger.info("Repeated query detected")
            if self.last_answer:
                prior = self.last_answer
                if prior.startswith("Answer:\n"):
                    body = prior[len("Answer:\n") :]
                    return f"Answer:\n{REPEAT_NOTICE}\n\n{body}", False
                return f"Answer:\n{REPEAT_NOTICE}\n\n{prior}", False
            return (
                f"Answer:\n{REPEAT_NOTICE}\n\nSources:\nNo relevant sources found in the knowledge base.",
                False,
            )

        memory = self.memory_agent.get_summary()
        retrieval_result = self.retrieval_agent.retrieve(user_input, memory)

        if not retrieval_result["success"]:
            self.retrieval_failures += 1
            if self.retrieval_failures >= 2:
                self.retrieval_failures = 0
                return FALLBACK_MESSAGE, False

        answer = self.answering_agent.answer(
            user_input, retrieval_result["chunks"], memory=memory
        )

        self.memory_agent.update(user_input, answer)
        cache.set_result(user_input, {"answer": answer})

        query_emb = embed_query(user_input)
        if query_emb:
            self.last_query_embedding = query_emb
        self.last_answer = answer
        self.retrieval_failures = 0

        return answer, False

    def reset(self):
        self.memory_agent.clear()
        self.retrieval_failures = 0
        self.last_query_embedding = None
        self.last_answer = None
