import hashlib
import json
import time
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta


class ResponseCache:
    """
    A cache for OpenAI API responses to reduce token usage and improve response times.
    
    This cache stores responses based on the query content and user context,
    allowing for quick retrieval of similar queries without making redundant API calls.
    """
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ResponseCache, cls).__new__(cls)
            cls._instance.initialize()
        return cls._instance
    
    def initialize(self):
        """
        Initialize the cache
        """
        self.cache = {}
        self.ttl = 24 * 60 * 60  # Default TTL: 24 hours
        self.max_cache_size = 1000  # Maximum number of items in cache
        self.similarity_threshold = 0.85  # Threshold for considering queries similar
    
    def _generate_key(self, content: str, user_id: str, query_type: str) -> str:
        """
        Generate a cache key based on content, user_id, and query_type
        """
        # Normalize content by removing extra whitespace and converting to lowercase
        normalized_content = " ".join(content.lower().split())
        
        # Create a key string combining all factors
        key_string = f"{normalized_content}:{user_id}:{query_type}"
        
        # Create a hash of the key string
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def _is_similar_query(self, query1: str, query2: str) -> bool:
        """
        Check if two queries are similar enough to use the same cached response
        
        This uses a simple word overlap approach for similarity detection.
        For production, consider using more sophisticated methods like embeddings.
        """
        # Normalize queries
        q1_words = set(query1.lower().split())
        q2_words = set(query2.lower().split())
        
        # Calculate Jaccard similarity
        intersection = len(q1_words.intersection(q2_words))
        union = len(q1_words.union(q2_words))
        
        if union == 0:
            return False
            
        similarity = intersection / union
        return similarity >= self.similarity_threshold
    
    def get(self, content: str, user_id: str, query_type: str) -> Optional[Dict[str, Any]]:
        """
        Get a cached response if available
        """
        # Try direct key lookup first (fastest)
        key = self._generate_key(content, user_id, query_type)
        if key in self.cache:
            cache_item = self.cache[key]
            # Check if item is expired
            if time.time() - cache_item["timestamp"] < self.ttl:
                print(f"Cache hit for key: {key}")
                return cache_item["response"]
            else:
                # Remove expired item
                del self.cache[key]
        
        # If no direct hit, check for similar queries from the same user and query type
        for cached_key, cache_item in list(self.cache.items()):
            # Only consider unexpired items for the same user and query type
            if time.time() - cache_item["timestamp"] >= self.ttl:
                del self.cache[cached_key]
                continue
                
            if cache_item["user_id"] == user_id and cache_item["query_type"] == query_type:
                # Check if the queries are similar
                if self._is_similar_query(content, cache_item["content"]):
                    print(f"Similar query cache hit for: {content}")
                    return cache_item["response"]
        
        return None
    
    def set(self, content: str, user_id: str, query_type: str, response: Dict[str, Any]) -> None:
        """
        Cache a response
        """
        # Generate key
        key = self._generate_key(content, user_id, query_type)
        
        # Store in cache with metadata
        self.cache[key] = {
            "content": content,
            "user_id": user_id,
            "query_type": query_type,
            "response": response,
            "timestamp": time.time()
        }
        
        # Enforce cache size limit (LRU eviction)
        if len(self.cache) > self.max_cache_size:
            # Find oldest item
            oldest_key = min(self.cache.keys(), key=lambda k: self.cache[k]["timestamp"])
            del self.cache[oldest_key]
    
    def invalidate(self, user_id: Optional[str] = None) -> None:
        """
        Invalidate cache entries for a specific user or all users
        """
        if user_id:
            # Remove entries for specific user
            keys_to_remove = [k for k, v in self.cache.items() if v["user_id"] == user_id]
            for key in keys_to_remove:
                del self.cache[key]
        else:
            # Clear entire cache
            self.cache.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics
        """
        total_items = len(self.cache)
        
        # Count items by query type
        query_type_counts = {}
        for item in self.cache.values():
            query_type = item["query_type"]
            if query_type in query_type_counts:
                query_type_counts[query_type] += 1
            else:
                query_type_counts[query_type] = 1
        
        # Count items by user
        user_counts = {}
        for item in self.cache.values():
            user_id = item["user_id"]
            if user_id in user_counts:
                user_counts[user_id] += 1
            else:
                user_counts[user_id] = 1
        
        return {
            "total_items": total_items,
            "by_query_type": query_type_counts,
            "by_user": user_counts,
            "max_size": self.max_cache_size
        }


# Singleton instance
_response_cache = None


def get_response_cache() -> ResponseCache:
    """
    Get the response cache instance
    """
    global _response_cache
    if _response_cache is None:
        _response_cache = ResponseCache()
    return _response_cache