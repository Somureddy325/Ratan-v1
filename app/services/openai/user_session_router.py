import logging
from typing import Dict, Optional, Tuple
import asyncio

from .assistant_registery import get_assistant_registry

logger = logging.getLogger(__name__)

class UserSessionRouter:
    def __init__(self):
        # Replace in-memory session map with Redis backing for prototype distributed state
        self._registry = get_assistant_registry()
        self._redis_client = None
        
    async def _get_redis_client(self):
        """Get Redis client for distributed session storage"""
        if self._redis_client is None:
            try:
                # Use the existing chart cache service to get Redis connection
                from app.services.cache.redis_service import chart_cache
                await chart_cache._connect()
                self._redis_client = chart_cache.redis
                if not self._redis_client:
                    raise Exception("Could not establish Redis connection")
            except Exception as e:
                logger.error(f"Failed to connect to Redis for UserSessionRouter: {e}")
                raise
        return self._redis_client

    async def get_session(self, user_id: str) -> Optional[Tuple[str, Optional[str]]]:
        """Get user session from Redis: (assistant_id, thread_id)"""
        try:
            redis = await self._get_redis_client()
            session_key = f"user_session:{user_id}"
            
            # Get both assistant_id and thread_id from Redis hash
            session_data = redis.hgetall(session_key)
            # Handle if it's a coroutine
            if hasattr(session_data, '__await__'):
                session_data = await session_data
                
            if not session_data:
                return None
                
            # Handle both bytes and string responses
            assistant_id = session_data.get('assistant_id') or session_data.get(b'assistant_id')
            thread_id = session_data.get('thread_id') or session_data.get(b'thread_id')
            
            if isinstance(assistant_id, bytes):
                assistant_id = assistant_id.decode()
            if isinstance(thread_id, bytes):
                thread_id = thread_id.decode()
            
            if assistant_id:
                return assistant_id, thread_id if thread_id else None
            return None
        except Exception as e:
            logger.error(f"Error getting session for user {user_id}: {e}")
            return None

    async def assign_user(self, user_id: str) -> Optional[Tuple[str, str]]:
        """Assign a user to an assistant with Redis-backed state"""
        try:
            # Check if user already assigned
            existing_session = await self.get_session(user_id)
            if existing_session:
                assistant_id, thread_id = existing_session
                logger.debug(f"[Router] User {user_id} already assigned to assistant {assistant_id}")
                # Get API key for the assigned assistant
                metadata = self._registry.get_assistant_metadata(assistant_id)
                if metadata:
                    return assistant_id, metadata.api_key
                else:
                    logger.warning(f"[Router] Assistant {assistant_id} metadata not found, reassigning...")
                    await self.release_user(user_id)

            # Get available assistant
            selection = self._registry.get_available_assistant()
            if not selection:
                logger.warning(f"[Router] No available assistant for user {user_id}")
                return None

            assistant_id, api_key = selection
            
            # Store assignment in Redis
            redis = await self._get_redis_client()
            session_key = f"user_session:{user_id}"
            load_key = f"assistant_load:{assistant_id}"
            
            # Store user session
            hset_result = redis.hset(session_key, "assistant_id", assistant_id)
            if hasattr(hset_result, '__await__'):
                await hset_result
            
            # Increment assistant load in Redis
            incr_result = redis.incr(load_key)
            if hasattr(incr_result, '__await__'):
                await incr_result
            
            # Also update in-memory registry for consistency
            self._registry.increment_load(assistant_id)
            
            logger.info(f"[Router] Assigned user {user_id} to assistant {assistant_id}")
            return assistant_id, api_key
            
        except Exception as e:
            logger.error(f"Error assigning user {user_id}: {e}")
            return None

    async def bind_thread(self, user_id: str, thread_id: str) -> bool:
        """Bind thread ID to user session in Redis"""
        try:
            session = await self.get_session(user_id)
            if not session:
                logger.warning(f"[Router] Cannot bind thread. User {user_id} not assigned.")
                return False
                
            assistant_id, _ = session
            redis = await self._get_redis_client()
            session_key = f"user_session:{user_id}"
            
            # Update thread_id in Redis
            hset_result = redis.hset(session_key, "thread_id", thread_id)
            if hasattr(hset_result, '__await__'):
                await hset_result
            
            logger.debug(f"[Router] Bound thread {thread_id} to user {user_id} (assistant {assistant_id})")
            return True
            
        except Exception as e:
            logger.error(f"Error binding thread for user {user_id}: {e}")
            return False

    async def release_user(self, user_id: str):
        """Release user from assistant assignment and clean up Redis state"""
        try:
            session = await self.get_session(user_id)
            if session:
                assistant_id, _ = session
                
                redis = await self._get_redis_client()
                session_key = f"user_session:{user_id}"
                load_key = f"assistant_load:{assistant_id}"
                
                # Remove user session
                delete_result = redis.delete(session_key)
                if hasattr(delete_result, '__await__'):
                    await delete_result
                
                # Decrement assistant load
                get_result = redis.get(load_key)
                if hasattr(get_result, '__await__'):
                    current_load = await get_result
                else:
                    current_load = get_result
                    
                if current_load:
                    current_load_int = int(current_load) if isinstance(current_load, (str, bytes)) else current_load
                    new_load = max(0, current_load_int - 1)
                    if new_load > 0:
                        set_result = redis.set(load_key, new_load)
                        if hasattr(set_result, '__await__'):
                            await set_result
                    else:
                        delete_result = redis.delete(load_key)
                        if hasattr(delete_result, '__await__'):
                            await delete_result
                
                # Also update in-memory registry for consistency
                self._registry.decrement_load(assistant_id)
                
                logger.info(f"[Router] Released user {user_id} from assistant {assistant_id}")
                
        except Exception as e:
            logger.error(f"Error releasing user {user_id}: {e}")

# Singleton instance
_router_instance: Optional[UserSessionRouter] = None

async def get_user_session_router() -> UserSessionRouter:
    """Get the singleton UserSessionRouter instance (async version for Redis initialization)"""
    global _router_instance
    if _router_instance is None:
        _router_instance = UserSessionRouter()
    return _router_instance
