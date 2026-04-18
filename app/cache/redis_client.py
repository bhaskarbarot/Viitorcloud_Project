import json
import hashlib
import redis
from app.config import REDIS_HOST, REDIS_PORT, CACHE_TTL
from app.utils.logger import get_logger

logger = get_logger(__name__)


class RedisCache:
    def __init__(self):
        try:
            self.client = redis.Redis(
                host=REDIS_HOST,
                port=REDIS_PORT,
                decode_responses=True,
                socket_connect_timeout=3
            )
            self.client.ping()
            self.enabled = True
            logger.info("Redis connected")
        except Exception as e:
            logger.warning(f"Redis unavailable: {e}. Caching disabled.")
            self.client = None
            self.enabled = False

    def _hash(self, text: str) -> str:
        return hashlib.sha256(text.encode()).hexdigest()

    def get_embedding(self, text: str):
        if not self.enabled:
            return None
        try:
            data = self.client.get(f"emb:{self._hash(text)}")
            return json.loads(data) if data else None
        except Exception:
            return None

    def set_embedding(self, text: str, embedding: list):
        if not self.enabled:
            return
        try:
            self.client.setex(f"emb:{self._hash(text)}", CACHE_TTL, json.dumps(embedding))
        except Exception as e:
            logger.warning(f"Cache write failed: {e}")

    def get_result(self, query: str):
        if not self.enabled:
            return None
        try:
            data = self.client.get(f"res:{self._hash(query)}")
            return json.loads(data) if data else None
        except Exception:
            return None

    def set_result(self, query: str, result: dict):
        if not self.enabled:
            return
        try:
            self.client.setex(f"res:{self._hash(query)}", CACHE_TTL, json.dumps(result))
        except Exception as e:
            logger.warning(f"Cache write failed: {e}")


cache = RedisCache()
