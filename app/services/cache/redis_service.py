import json
import logging
import asyncio
from typing import Optional, Dict, Any
import redis.asyncio as redis
import redis.exceptions
from app.core.config import settings

logger = logging.getLogger(__name__)

class ChartCacheService:
    def __init__(self, redis_url: str = None):
        self.redis = None
        self.redis_url = redis_url or getattr(settings, "REDIS_URL", "redis://localhost:6379/0")
        self.is_connected = False
        # Don't connect here, we'll do it on first use
    
    async def _connect(self) -> None:
        """Connect to Redis with retry logic and exponential backoff"""
        max_retries = 5
        base_delay = 1  # seconds
        
        if not self.redis_url:
            logger.warning("Redis URL not configured, cache will be disabled")
            self.is_connected = False
            return
        
        for i in range(max_retries):
            try:
                self.redis = redis.Redis.from_url(
                    self.redis_url,
                    decode_responses=True,  # CRITICAL FIX: Set to True for string handling
                    socket_timeout=getattr(settings, "REDIS_TIMEOUT", 5),
                    socket_connect_timeout=getattr(settings, "REDIS_TIMEOUT", 5)
                )
                # Test the connection with a ping - handle both sync and async
                ping_result = self.redis.ping()
                if hasattr(ping_result, '__await__'):
                    # It's a coroutine, await it
                    await ping_result
                else:
                    # It's already a boolean, use it directly
                    if not ping_result:
                        raise redis.exceptions.ConnectionError("Ping returned False")
                        
                self.is_connected = True
                logger.info("Successfully connected to Redis cache")
                return  # Exit loop on success
                
            except (redis.exceptions.ConnectionError, asyncio.TimeoutError, redis.exceptions.TimeoutError) as e:
                logger.warning(f"Attempt {i+1}/{max_retries}: Failed to connect to Redis: {e}")
                if i < max_retries - 1:
                    delay = base_delay * (2 ** i)  # Exponential backoff
                    logger.info(f"Retrying Redis connection in {delay} seconds...")
                    await asyncio.sleep(delay)
                else:
                    logger.error(f"Exhausted all Redis connection retries. Cache will be disabled.")
                    
            except Exception as e:
                logger.error(f"Unexpected error during Redis connection attempt {i+1}: {e}")
                if i < max_retries - 1:
                    delay = base_delay * (2 ** i)
                    await asyncio.sleep(delay)
                else:
                    logger.error(f"Exhausted all Redis connection retries due to unexpected errors. Cache will be disabled.")
        
        # If we reach here, all retries failed
        self.is_connected = False
        self.redis = None
    
    async def get_chart(self, user_id: str, chart_type: str) -> Optional[Dict[str, Any]]:
        # Ensure we're connected
        if not self.is_connected and not await self._ensure_connected():
            return None
            
        try:
            key = f"chart:{user_id}:{chart_type.lower()}"
            data_result = self.redis.get(key)
            if hasattr(data_result, '__await__'):
                data = await data_result
            else:
                data = data_result
                
            if data:
                logger.debug(f"Cache hit for user {user_id}, chart type {chart_type}")
                return json.loads(data)
            return None
        except Exception as e:
            logger.error(f"Error getting from cache: {e}")
            return None
            
    async def _ensure_connected(self) -> bool:
        """Ensure we have an active Redis connection"""
        if self.is_connected and self.redis:
            try:
                # Test the connection with a ping - handle both sync and async
                ping_result = self.redis.ping()
                if hasattr(ping_result, '__await__'):
                    # It's a coroutine, await it
                    await ping_result
                else:
                    # It's already a boolean, use it directly
                    if not ping_result:
                        raise redis.exceptions.ConnectionError("Ping returned False")
                return True
            except Exception as e:
                logger.debug(f"Redis connection check failed: {e}")
                self.is_connected = False
                self.redis = None
                
        if not self.redis_url:
            logger.debug("Redis URL not configured, cannot establish connection")
            return False
            
        # Use _connect() which already has retry logic
        await self._connect()
        return self.is_connected
    
    async def set_chart(self, user_id: str, chart_type: str, data: Dict[str, Any], ttl: Optional[int] = None) -> bool:
        # Ensure we're connected
        if not self.is_connected and not await self._ensure_connected():
            return False
            
        try:
            key = f"chart:{user_id}:{chart_type.lower()}"
            json_data = json.dumps(data)
            
            # Use provided TTL or get default for chart type
            effective_ttl = ttl if ttl is not None else self._get_default_ttl(chart_type)
            
            setex_result = self.redis.setex(key, effective_ttl, json_data)
            if hasattr(setex_result, '__await__'):
                await setex_result
            # setex doesn't return a meaningful value, just complete the operation
            
            logger.debug(f"Cached chart data for user {user_id}, type {chart_type}, TTL: {effective_ttl}s")
            return True
            
        except Exception as e:
            logger.error(f"Error setting cache: {e}")
            return False
    
    async def invalidate_chart(self, user_id: str, chart_type: Optional[str] = None) -> bool:
        # Ensure we're connected
        if not self.is_connected and not await self._ensure_connected():
            return False
            
        try:
            if chart_type:
                key = f"chart:{user_id}:{chart_type.lower()}"
                delete_result = self.redis.delete(key)
                if hasattr(delete_result, '__await__'):
                    await delete_result
                logger.debug(f"Invalidated chart cache for user {user_id}, type {chart_type}")
            else:
                # Delete all charts for this user
                pattern = f"chart:{user_id}:*"
                keys_result = self.redis.keys(pattern)
                if hasattr(keys_result, '__await__'):
                    keys = await keys_result
                else:
                    keys = keys_result
                    
                if keys:
                    delete_result = self.redis.delete(*keys)
                    if hasattr(delete_result, '__await__'):
                        await delete_result
                logger.debug(f"Invalidated all chart caches for user {user_id}")
            return True
        except Exception as e:
            logger.error(f"Error invalidating cache: {e}")
            return False
    
    async def delete_chart(self, user_id: str, chart_type: str) -> bool:
        """
        Delete cached chart data for a user and chart type
        
        Args:
            user_id: The user ID
            chart_type: Type of chart (natal, transit, etc.)
            
        Returns:
            bool: True if deleted successfully, False otherwise
        """
        if not await self._ensure_connected():
            return False
            
        try:
            key = f"chart:{user_id}:{chart_type.lower()}"
            delete_result = self.redis.delete(key)
            if hasattr(delete_result, '__await__'):
                result = await delete_result
            else:
                result = delete_result
            return result > 0
        except Exception as e:
            logger.error(f"Error deleting chart from cache: {e}")
            return False
            
    def _get_default_ttl(self, chart_type: str) -> int:
        """
        Get default TTL for different chart types based on their nature:
        - Static charts (D1-D30, Bhava, Moon, Astakavarga): 7 days (birth data doesn't change)
        - Dynamic charts (Transit, Dashas): 1 hour (real-time/time-sensitive data)
        """
        ttl_map = {
            # Natal/D1 chart - static birth data
            "d1": getattr(settings, "CACHE_TTL_NATAL", 24 * 60 * 60),
            "natal": getattr(settings, "CACHE_TTL_NATAL", 24 * 60 * 60),
            
            # Dynamic/time-sensitive charts
            "transit": getattr(settings, "CACHE_TTL_TRANSIT", 60 * 60),  # 1 hour
            "dashas": getattr(settings, "CACHE_TTL_TRANSIT", 60 * 60),   # 1 hour for chart data
            
            # Static divisional charts - all based on birth data, long-lived
            "astakavarga": getattr(settings, "CACHE_TTL_STATIC_CHART", 7 * 24 * 60 * 60),  # 7 days
            "d2": getattr(settings, "CACHE_TTL_STATIC_CHART", 7 * 24 * 60 * 60),           # 7 days
            "d3": getattr(settings, "CACHE_TTL_STATIC_CHART", 7 * 24 * 60 * 60),           # 7 days
            "d4": getattr(settings, "CACHE_TTL_STATIC_CHART", 7 * 24 * 60 * 60),           # 7 days
            "d7": getattr(settings, "CACHE_TTL_STATIC_CHART", 7 * 24 * 60 * 60),           # 7 days
            "d9": getattr(settings, "CACHE_TTL_STATIC_CHART", 7 * 24 * 60 * 60),           # 7 days
            "d10": getattr(settings, "CACHE_TTL_STATIC_CHART", 7 * 24 * 60 * 60),          # 7 days
            "d12": getattr(settings, "CACHE_TTL_STATIC_CHART", 7 * 24 * 60 * 60),          # 7 days
            "d27": getattr(settings, "CACHE_TTL_STATIC_CHART", 7 * 24 * 60 * 60),          # 7 days
            "d30": getattr(settings, "CACHE_TTL_STATIC_CHART", 7 * 24 * 60 * 60),          # 7 days
            "bhava": getattr(settings, "CACHE_TTL_STATIC_CHART", 7 * 24 * 60 * 60),        # 7 days
            "moon": getattr(settings, "CACHE_TTL_STATIC_CHART", 7 * 24 * 60 * 60),         # 7 days
        }
        return ttl_map.get(chart_type.lower(), 3600)  # Default 1 hour if type not found

    async def close(self):
        """
        Close the Redis connection and clean up resources
        """
        if self.redis:
            try:
                close_result = self.redis.close()
                if asyncio.iscoroutine(close_result):
                    await close_result
                self.is_connected = False
                logger.info("Redis connection closed")
            except Exception as e:
                logger.warning(f"Error closing Redis connection: {e}")
        self.is_connected = False

# Singleton instance
chart_cache = ChartCacheService()

async def get_chart_cache() -> ChartCacheService:
    return chart_cache
