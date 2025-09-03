import json
import logging
from typing import Optional, List, Dict, Any
import redis.asyncio as redis
from app.core.config import settings

logger = logging.getLogger(__name__)

class ConversationHistoryCache:
    def __init__(self, redis_url: str = None, history_limit: int = 10, ttl: int = 3600):
        self.redis = None
        self.redis_url = redis_url or getattr(settings, "REDIS_URL", "redis://localhost:6379/0")
        self.is_connected = False
        self.history_limit = history_limit
        self.ttl = ttl

    async def _connect(self) -> None:
        if not self.redis_url:
            logger.warning("Redis URL not configured, cache will be disabled")
            self.is_connected = False
            return
        self.redis = redis.Redis.from_url(
            self.redis_url,
            decode_responses=False,
            socket_timeout=1.0,
            socket_connect_timeout=1.0
        )
        try:
            await self.redis.ping()
            self.is_connected = True
            logger.info("Successfully connected to Redis for conversation history cache")
        except Exception as e:
            logger.warning(f"Failed to connect to Redis: {e}. Cache will be disabled.")
            self.is_connected = False
            self.redis = None

    async def _ensure_connected(self) -> bool:
        if self.is_connected and self.redis:
            try:
                await self.redis.ping()
                return True
            except:
                self.is_connected = False
                self.redis = None
        if not self.redis_url:
            return False
        try:
            await self._connect()
            return self.is_connected
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            return False

    def _history_key(self, conversation_id: str) -> str:
        return f"conversation_history:{conversation_id}"

    async def get_history(self, conversation_id: str) -> Optional[List[Dict[str, Any]]]:
        if not self.is_connected and not await self._ensure_connected():
            return None
        key = self._history_key(conversation_id)
        try:
            data = await self.redis.get(key)
            if data:
                logger.debug(f"Cache hit for conversation history: {conversation_id}")
                return json.loads(data)
            return None
        except Exception as e:
            logger.error(f"Error getting conversation history from cache: {e}")
            return None

    async def set_history(self, conversation_id: str, history: List[Dict[str, Any]]):
        if not self.is_connected and not await self._ensure_connected():
            return False
        key = self._history_key(conversation_id)
        try:
            trimmed = history[-self.history_limit:]
            await self.redis.setex(key, self.ttl, json.dumps(trimmed))
            logger.debug(f"Set conversation history in cache for: {conversation_id}")
            return True
        except Exception as e:
            logger.error(f"Error setting conversation history in cache: {e}")
            return False

    async def append_message(self, conversation_id: str, message: Dict[str, Any]):
        history = await self.get_history(conversation_id) or []
        history.append(message)
        await self.set_history(conversation_id, history)

# Singleton instance
conversation_history_cache = ConversationHistoryCache()

async def get_conversation_history_cache() -> ConversationHistoryCache:
    return conversation_history_cache
