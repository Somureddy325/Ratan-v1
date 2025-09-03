"""
Prompt Fingerprint Cache for optimizing LLM calls.

This cache stores frequently used prompt/response pairs to avoid redundant LLM calls
and improve system performance.
"""
import hashlib
import json
import logging
from typing import Optional, Any, Dict
from datetime import datetime, timedelta

# Import the chart_cache instance to use the same Redis connection pattern
from app.services.cache.redis_service import chart_cache

logger = logging.getLogger(__name__)

class PromptFingerprintCache:
    """Cache for storing prompt fingerprints and their responses."""
    
    def __init__(self, default_ttl: int = 86400):  # 24 hours default
        self.default_ttl = default_ttl
        self.prefix = "prompt_fingerprint:"
        
    def _generate_cache_key(self, prompt: str, model: str = "gpt-4") -> str:
        """Generate a cache key from prompt and model."""
        # Create a fingerprint from prompt content and model
        content = f"{model}:{prompt}"
        fingerprint = hashlib.sha256(content.encode()).hexdigest()[:16]
        return f"{self.prefix}{fingerprint}"
    
    async def get(self, prompt: str, model: str = "gpt-4") -> Optional[Dict[str, Any]]:
        """Get cached response for a prompt."""
        try:
            cache_key = self._generate_cache_key(prompt, model)
            
            # Use chart_cache.get_chart with a dummy user_id and our fingerprint as chart_type
            cached_data = await chart_cache.get_chart("prompt_cache", cache_key)
            
            if cached_data:
                logger.info(f"Cache HIT for prompt fingerprint: {cache_key}")
                # Return the full cached data structure
                return cached_data
            else:
                logger.info(f"Cache MISS for prompt fingerprint: {cache_key}")
                return None
                
        except Exception as e:
            logger.error(f"Error retrieving from prompt cache: {e}")
            return None
    
    async def set(self, prompt: str, response: str, model: str = "gpt-4", 
                  ttl: Optional[int] = None) -> bool:
        """Store a prompt/response pair in cache."""
        try:
            cache_key = self._generate_cache_key(prompt, model)
            
            cache_data = {
                "response": response,
                "model": model,
                "cached_at": datetime.utcnow().isoformat(),
                "prompt_length": len(prompt),
                "response_length": len(response)
            }
            
            ttl_value = ttl or self.default_ttl
            
            # Use chart_cache.set_chart with a dummy user_id and our fingerprint as chart_type
            await chart_cache.set_chart("prompt_cache", cache_key, cache_data, ttl=ttl_value)
            
            logger.info(f"Cached prompt response: {cache_key} (TTL: {ttl_value}s)")
            return True
            
        except Exception as e:
            logger.error(f"Error storing in prompt cache: {e}")
            return False
    
    async def clear_expired(self) -> int:
        """Clear expired cache entries (Redis handles this automatically with TTL)."""
        # Redis automatically handles TTL expiration
        return 0
    
    async def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        try:
            # Ensure we have a connection before trying to get info
            if not await chart_cache._ensure_connected():
                return {"error": "Redis connection not available"}
                
            # Use the chart_cache connection for stats
            info_result = chart_cache.redis.info()
            if hasattr(info_result, '__await__'):
                info = await info_result
            else:
                info = info_result
            
            return {
                "cache_prefix": self.prefix,
                "default_ttl_seconds": self.default_ttl,
                "redis_info": {
                    "used_memory": info.get('used_memory_human', 'unknown'),
                    "connected_clients": info.get('connected_clients', 'unknown'),
                    "total_commands_processed": info.get('total_commands_processed', 'unknown')
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting cache stats: {e}")
            return {"error": str(e)}

# Create a singleton instance for use throughout the application
prompt_fingerprint_cache = PromptFingerprintCache()
