import time
import logging
from fastapi import Request, status
from fastapi.responses import JSONResponse
from typing import Dict, Tuple, Callable, Any

from app.core.config import settings


logger = logging.getLogger(__name__)


class RateLimiter:
    """
    Simple in-memory rate limiter middleware
    """
    def __init__(self, app):
        self.app = app
        self.rate_limit = settings.RATE_LIMIT  # Requests per minute
        self.window = 60  # Window size in seconds
        self.clients: Dict[str, Tuple[int, float]] = {}  # client_id -> (count, window_start)
    
    async def __call__(self, scope, receive, send) -> Any:
        if scope["type"] != "http":
            # Pass through non-HTTP requests (like WebSockets)
            await self.app(scope, receive, send)
            return
        
        # Create a request object to access headers and other info
        request = Request(scope)
        path = request.url.path
        
        # Skip rate limiting for certain paths
        if self._should_skip_rate_limiting(path):
            await self.app(scope, receive, send)
            return
        
        # Get client identifier (IP address or API key if available)
        client_id = self._get_client_id(request)
        
        # Check rate limit
        if not self._check_rate_limit(client_id):
            logger.warning(f"Rate limit exceeded for client: {client_id}")
            
            # Create a response for rate limiting
            response = JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={"message": "Rate limit exceeded. Please try again later."}
            )
            
            # Send the response
            await response(scope, receive, send)
            return
        
        # Process the request
        await self.app(scope, receive, send)
    
    def _should_skip_rate_limiting(self, path: str) -> bool:
        """
        Check if rate limiting should be skipped for this path
        """
        # Skip rate limiting for health check, docs, etc.
        skip_paths = ["/health", "/docs", "/redoc", "/openapi.json"]
        return any(path.startswith(skip_path) for skip_path in skip_paths)
    
    def _get_client_id(self, request: Request) -> str:
        """
        Get a unique identifier for the client
        """
        # Try to get API key from header
        api_key = request.headers.get("X-API-Key")
        if api_key:
            return f"api:{api_key}"
        
        # Fall back to client IP
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            # Get the first IP in the list (client IP)
            return f"ip:{forwarded_for.split(',')[0].strip()}"
        
        # Use direct client host
        return f"ip:{request.client.host if request.client else 'unknown'}"
    
    def _check_rate_limit(self, client_id: str) -> bool:
        """
        Check if the client has exceeded the rate limit
        """
        current_time = time.time()
        
        if client_id in self.clients:
            count, window_start = self.clients[client_id]
            
            # If the window has expired, reset the counter
            if current_time - window_start > self.window:
                self.clients[client_id] = (1, current_time)
                return True
            
            # Check if rate limit is exceeded
            if count >= self.rate_limit:
                return False
            
            # Increment the counter
            self.clients[client_id] = (count + 1, window_start)
        else:
            # First request from this client
            self.clients[client_id] = (1, current_time)
        
        return True
    
    def _cleanup_expired_entries(self):
        """
        Clean up expired entries to prevent memory leaks
        """
        current_time = time.time()
        expired_clients = []
        
        for client_id, (_, window_start) in self.clients.items():
            if current_time - window_start > self.window:
                expired_clients.append(client_id)
        
        for client_id in expired_clients:
            del self.clients[client_id]
