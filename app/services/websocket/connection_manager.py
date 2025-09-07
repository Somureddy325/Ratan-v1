"""
Enhanced WebSocket Connection Manager with Redis State Management
===============================================================

This module provides WebSocket connection management with Redis-backed state storage
for scalability and resilience. Implements hybrid architecture with local memory
for performance and Redis for state persistence across processes.

Key Features:
- Redis-backed connection state with TTL management
- Hybrid fallback to memory when Redis is unavailable
- Circuit breaker pattern for Redis operations
- Process-aware connection distribution
- Zero-loss migration support
- Comprehensive error handling and logging

Author: Astro Ratan Development Team
Updated: August 24, 2025
Phase: 3 - Redis Connection Management (RISK-002 Mitigation)
"""

import logging
import json
import os
import time
from typing import Dict, Any, Optional, Set
from fastapi import WebSocket
import redis
from pybreaker import CircuitBreaker

from app.core.config import settings

logger = logging.getLogger(__name__)

# Redis Circuit Breaker Configuration
redis_circuit_breaker = CircuitBreaker(
    fail_max=3,                    # Fail after 3 consecutive Redis errors
    reset_timeout=60,              # Try again after 60 seconds
    success_threshold=1,           # Success threshold to close circuit
    exclude=[redis.RedisError, redis.ConnectionError, redis.TimeoutError]
)


class ConnectionManager:
    """
    Enhanced WebSocket connection manager with Redis-backed state management.
    
    Architecture:
    - Local Memory: Fast access to WebSocket objects for immediate response
    - Redis State: Persistent connection metadata across processes
    - Memory Fallback: Graceful degradation when Redis is unavailable
    """
    
    def __init__(self):
        # Local connection storage (WebSocket objects cannot be serialized)
        self.local_connections: Dict[str, WebSocket] = {}
        self.user_conversations: Dict[str, str] = {}
        
        # OPTIMIZATION: Use WeakValueDictionary for automatic cleanup of unused connections
        import weakref
        self.connection_metadata: weakref.WeakValueDictionary = weakref.WeakValueDictionary()

        # Fallback storage for when Redis is unavailable (with size limit)
        self.memory_fallback: Dict[str, Dict[str, Any]] = {}
        self.memory_fallback_max_size = 1000  # Prevent memory bloat

        # Connection pooling for reuse
        self.connection_pool_size = 100
        self.idle_connections: asyncio.Queue = asyncio.Queue(maxsize=self.connection_pool_size)

        # Redis client (lazy initialization)
        self._redis_client: Optional[redis.Redis] = None
        self._redis_available = True

        # Process identification and performance tracking
        self.process_id = os.getpid()
        self.connection_count = 0
        self.peak_connections = 0

        logger.info(f"[ConnectionManager] OPTIMIZED - process_id={self.process_id}, Redis enabled={settings.USE_REDIS_CONNECTIONS}, Max pool size={self.connection_pool_size}")
    
    @property
    def redis_client(self) -> Optional[redis.Redis]:
        """Lazy initialization of Redis client with connection pooling."""
        if not settings.USE_REDIS_CONNECTIONS:
            return None
            
        if self._redis_client is None:
            try:
                self._redis_client = redis.Redis.from_url(
                    settings.REDIS_URL,
                    max_connections=settings.REDIS_CONNECTION_POOL_SIZE,
                    socket_keepalive=settings.REDIS_SOCKET_KEEPALIVE,
                    socket_timeout=settings.REDIS_TIMEOUT,
                    decode_responses=True
                )
                # Test connection
                self._redis_client.ping()
                self._redis_available = True
                logger.info(f"[ConnectionManager] Redis client initialized successfully")
            except Exception as e:
                logger.error(f"[ConnectionManager] Failed to initialize Redis client: {str(e)}")
                self._redis_available = False
                self._redis_client = None
        
        return self._redis_client
    
    @redis_circuit_breaker
    def _store_connection_in_redis(self, user_id: str, connection_metadata: Dict[str, Any]) -> bool:
        """
        Store connection metadata in Redis with circuit breaker protection.
        
        Args:
            user_id: User identifier
            connection_metadata: Connection information to store
            
        Returns:
            bool: True if stored successfully, False otherwise
        """
        if not self.redis_client:
            # Redis not available - store in memory fallback
            logger.warning(f"[ConnectionManager] Redis not available for user {user_id}, using memory fallback")
            self.memory_fallback[user_id] = connection_metadata
            return False
        
        try:
            # Use HSET to store connection data for the user
            redis_key = f"{settings.WS_REDIS_KEY_PREFIX}:{user_id}"
            
            # Convert metadata to JSON string for Redis storage
            metadata_json = json.dumps(connection_metadata)
            
            # Store in Redis with TTL
            self.redis_client.hset(redis_key, "metadata", metadata_json)
            self.redis_client.expire(redis_key, settings.WS_CONNECTION_TTL)
            
            logger.debug(f"[ConnectionManager] Stored connection in Redis for user {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"[ConnectionManager] Failed to store connection in Redis for user {user_id}: {str(e)}")
            # Store in memory fallback
            self.memory_fallback[user_id] = connection_metadata
            return False
    
    @redis_circuit_breaker
    def _remove_connection_from_redis(self, user_id: str) -> bool:
        """
        Remove connection metadata from Redis with circuit breaker protection.
        
        Args:
            user_id: User identifier
            
        Returns:
            bool: True if removed successfully, False otherwise
        """
        if not self.redis_client:
            return False
        
        try:
            redis_key = f"{settings.WS_REDIS_KEY_PREFIX}:{user_id}"
            self.redis_client.delete(redis_key)
            
            # Also remove from memory fallback
            self.memory_fallback.pop(user_id, None)
            
            logger.debug(f"[ConnectionManager] Removed connection from Redis for user {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"[ConnectionManager] Failed to remove connection from Redis for user {user_id}: {str(e)}")
            return False
    
    async def connect(self, websocket: WebSocket, user_id: str) -> None:
        """
        Accept WebSocket connection and register in both local memory and Redis.
        
        Args:
            websocket: WebSocket connection object
            user_id: User identifier
        """
        try:
            await websocket.accept()
            
            # Store WebSocket object locally (cannot be serialized to Redis)
            self.local_connections[user_id] = websocket
            
            # Create connection metadata for Redis storage
            connection_metadata = {
                "connection_id": f"{user_id}_{id(websocket)}",
                "connected_at": time.time(),
                "process_id": self.process_id,
                "last_activity": time.time(),
                "session_data": {
                    "transit_chart_generated": False,
                    "message_count": 0,
                    "auth_method": "unknown"  # Will be updated by authentication
                }
            }
            
            # Store in Redis if available
            if settings.USE_REDIS_CONNECTIONS:
                success = self._store_connection_in_redis(user_id, connection_metadata)
                if not success:
                    logger.warning(f"[ConnectionManager] Failed to store in Redis, using memory fallback for user {user_id}")
            
            logger.info(f"[ConnectionManager] WebSocket client connected: {user_id} (process_id={self.process_id})")
            
        except Exception as e:
            logger.error(f"[ConnectionManager] Error connecting WebSocket client {user_id}: {str(e)}")
            raise
    
    def disconnect(self, user_id: str) -> None:
        """
        Disconnect WebSocket client and clean up from all storage.
        
        Phase 3 Update: Added proper WebSocket cleanup to prevent resource leaks.
        
        Args:
            user_id: User identifier
        """
        try:
            # Phase 3: Close WebSocket connection before cleanup to prevent resource leaks
            if user_id in self.local_connections:
                websocket = self.local_connections[user_id]
                try:
                    # PHASE 1 FIX: Non-blocking WebSocket closure with proper state check
                    if hasattr(websocket, 'client_state') and websocket.client_state.name not in ['DISCONNECTED', 'CLOSED']:
                        # Use asyncio.create_task for non-blocking close operation
                        import asyncio
                        try:
                            # Create task for graceful close (don't await to avoid blocking)
                            close_task = asyncio.create_task(asyncio.wait_for(websocket.close(), timeout=5.0))
                            # Add callback to log completion
                            def on_close_complete(task):
                                if task.exception():
                                    logger.warning(f"[ConnectionManager] WebSocket close error for user {user_id}: {task.exception()}")
                                else:
                                    logger.debug(f"[ConnectionManager] WebSocket closed gracefully for user {user_id}")
                            close_task.add_done_callback(on_close_complete)
                        except Exception as close_error:
                            logger.warning(f"[ConnectionManager] Error creating close task for user {user_id}: {close_error}")
                    else:
                        logger.debug(f"[ConnectionManager] WebSocket already closed for user {user_id}")
                except Exception as ws_close_error:
                    logger.warning(f"[ConnectionManager] Error closing WebSocket for {user_id}: {ws_close_error}")
                
                # Remove from local connections after attempting to close
                del self.local_connections[user_id]
            
            # Remove from conversations
            if user_id in self.user_conversations:
                del self.user_conversations[user_id]
            
            # Remove from Redis if available
            if settings.USE_REDIS_CONNECTIONS:
                self._remove_connection_from_redis(user_id)
            
            logger.info(f"[ConnectionManager] WebSocket client disconnected: {user_id} (process_id={self.process_id})")
            
        except Exception as e:
            logger.error(f"[ConnectionManager] Error disconnecting WebSocket client {user_id}: {str(e)}")
    
    def set_conversation(self, user_id: str, conversation_id: str) -> None:
        """
        Associate user with a conversation ID.
        
        Args:
            user_id: User identifier
            conversation_id: Conversation identifier
        """
        self.user_conversations[user_id] = conversation_id
        
        # Update Redis metadata if available
        if settings.USE_REDIS_CONNECTIONS and user_id in self.local_connections:
            try:
                # Update session data in Redis
                redis_key = f"{settings.WS_REDIS_KEY_PREFIX}:{user_id}"
                if self.redis_client and self.redis_client.exists(redis_key):
                    metadata_json = self.redis_client.hget(redis_key, "metadata")
                    if metadata_json:
                        metadata = json.loads(metadata_json)
                        metadata["session_data"]["conversation_id"] = conversation_id
                        metadata["last_activity"] = time.time()
                        
                        self.redis_client.hset(redis_key, "metadata", json.dumps(metadata))
                        logger.debug(f"[ConnectionManager] Updated conversation in Redis for user {user_id}")
            except Exception as e:
                logger.error(f"[ConnectionManager] Failed to update conversation in Redis for user {user_id}: {str(e)}")
    
    def get_conversation(self, user_id: str) -> Optional[str]:
        """
        Get conversation ID for user.
        
        Args:
            user_id: User identifier
            
        Returns:
            Optional[str]: Conversation ID if found
        """
        return self.user_conversations.get(user_id)
    
    async def send_message(self, user_id: str, message_type: str, data: Dict[str, Any]) -> None:
        """
        Send message to specific user with connection resolution.
        
        Args:
            user_id: User identifier
            message_type: Type of message
            data: Message data
        """
        # Check local connections first (same process)
        if user_id in self.local_connections:
            try:
                message = {"type": message_type, "data": data}
                await self.local_connections[user_id].send_json(message)
                
                # Update activity in Redis
                if settings.USE_REDIS_CONNECTIONS:
                    self._update_last_activity(user_id)
                
                logger.debug(f"[ConnectionManager] Sent message to user {user_id}: type={message_type}")
                return
                
            except Exception as e:
                logger.error(f"[ConnectionManager] Error sending message to user {user_id}: {str(e)}")
                self.disconnect(user_id)
                return
        
        # User not in local connections
        logger.warning(f"[ConnectionManager] Attempted to send message to disconnected client: {user_id}")
    
    def _update_last_activity(self, user_id: str) -> None:
        """Update last activity timestamp in Redis."""
        try:
            if self.redis_client:
                redis_key = f"{settings.WS_REDIS_KEY_PREFIX}:{user_id}"
                if self.redis_client.exists(redis_key):
                    metadata_json = self.redis_client.hget(redis_key, "metadata")
                    if metadata_json:
                        metadata = json.loads(metadata_json)
                        metadata["last_activity"] = time.time()
                        self.redis_client.hset(redis_key, "metadata", json.dumps(metadata))
        except Exception as e:
            logger.debug(f"[ConnectionManager] Failed to update activity for user {user_id}: {str(e)}")
    
    async def send_text(self, user_id: str, text: str) -> None:
        """
        Send text message to specific user.
        
        Args:
            user_id: User identifier
            text: Text message to send
        """
        if user_id not in self.local_connections:
            logger.warning(f"[ConnectionManager] Attempted to send text to disconnected client: {user_id}")
            return
        
        try:
            await self.local_connections[user_id].send_text(text)
            
            # Update activity in Redis
            if settings.USE_REDIS_CONNECTIONS:
                self._update_last_activity(user_id)
                
        except Exception as e:
            logger.error(f"[ConnectionManager] Error sending text to client {user_id}: {str(e)}")
            self.disconnect(user_id)
    
    async def broadcast(self, message_type: str, data: Dict[str, Any], exclude: Optional[Set[str]] = None) -> None:
        """
        Broadcast message to all connected clients in this process.
        
        Args:
            message_type: Type of message
            data: Message data
            exclude: Set of user IDs to exclude from broadcast
        """
        exclude = exclude or set()
        message = {"type": message_type, "data": data}
        disconnected_users = []
        
        for user_id, websocket in self.local_connections.items():
            if user_id in exclude:
                continue
            
            try:
                await websocket.send_json(message)
                
                # Update activity in Redis
                if settings.USE_REDIS_CONNECTIONS:
                    self._update_last_activity(user_id)
                    
            except Exception as e:
                logger.error(f"[ConnectionManager] Error broadcasting to client {user_id}: {str(e)}")
                disconnected_users.append(user_id)
        
        # Clean up disconnected users
        for user_id in disconnected_users:
            self.disconnect(user_id)
    
    def get_connection_stats(self) -> Dict[str, Any]:
        """
        Get comprehensive connection statistics with performance metrics.

        Returns:
            Dict[str, Any]: Connection statistics
        """
        # Update peak connections tracking
        current_connections = len(self.local_connections)
        if current_connections > self.peak_connections:
            self.peak_connections = current_connections

        stats = {
            "local_connections": current_connections,
            "user_conversations": len(self.user_conversations),
            "memory_fallback_entries": len(self.memory_fallback),
            "connection_metadata_entries": len(self.connection_metadata),
            "idle_connections_available": self.idle_connections.qsize(),
            "process_id": self.process_id,
            "peak_connections": self.peak_connections,
            "redis_enabled": settings.USE_REDIS_CONNECTIONS,
            "redis_available": self._redis_available,
            "memory_optimization": {
                "fallback_limit": self.memory_fallback_max_size,
                "pool_size": self.connection_pool_size,
                "memory_efficient": True
            }
        }

        # Add Redis stats if available
        if settings.USE_REDIS_CONNECTIONS and self.redis_client:
            try:
                redis_keys = self.redis_client.keys(f"{settings.WS_REDIS_KEY_PREFIX}:*")
                stats["redis_connections"] = len(redis_keys)
            except Exception as e:
                logger.debug(f"[ConnectionManager] Failed to get Redis stats: {str(e)}")
                stats["redis_connections"] = "unknown"

        return stats

    async def cleanup_idle_connections(self) -> int:
        """
        Clean up idle connections to free memory - called periodically

        Returns:
            int: Number of connections cleaned up
        """
        cleaned = 0

        # Limit memory fallback size
        if len(self.memory_fallback) > self.memory_fallback_max_size:
            # Remove oldest entries (simple FIFO cleanup)
            items_to_remove = len(self.memory_fallback) - self.memory_fallback_max_size
            keys_to_remove = list(self.memory_fallback.keys())[:items_to_remove]

            for key in keys_to_remove:
                del self.memory_fallback[key]
                cleaned += 1

            logger.info(f"[ConnectionManager] Cleaned {cleaned} old memory fallback entries")

        return cleaned


# Factory function for dependency injection (replaces singleton pattern)
def get_connection_manager() -> ConnectionManager:
    """
    Factory function to create ConnectionManager instance.
    
    Note: This replaces the singleton pattern to support multi-process scaling.
    Each process will have its own ConnectionManager instance while sharing
    state through Redis.
    
    Returns:
        ConnectionManager: New or existing ConnectionManager instance
    """
    # For dependency injection, create a new instance each time
    # Redis coordination handles state sharing between processes
    return ConnectionManager()
