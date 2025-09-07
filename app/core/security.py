import os
import secrets
import logging
from typing import Optional
from fastapi import Request, HTTPException, status
from fastapi.security import APIKeyHeader


logger = logging.getLogger(__name__)


# Simple API key header security for internal endpoints
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def generate_api_key() -> str:
    """
    Generate a secure API key
    """
    return secrets.token_urlsafe(32)


async def verify_api_key(request: Request, api_key: Optional[str] = None) -> bool:
    """
    Verify API key for protected endpoints
    Environment-aware: strict in production, permissive in development
    """
    from app.core.config import settings
    
    # Get environment and production API key
    environment = os.getenv("ENVIRONMENT", "development")
    production_api_key = os.getenv("API_KEY", None)
    
    client_host = request.client.host if request.client else "unknown"
    
    # Development mode: permissive (current behavior)
    if environment in ["development", "dev", "local"]:
        logger.info(f"Dev mode: API access allowed from {client_host}")
        return True
    
    # Production mode: require valid API key
    if environment in ["production", "prod"]:
        if not production_api_key:
            logger.error("Production API key not configured")
            return False
            
        # Extract API key from header or parameter
        request_api_key = api_key or request.headers.get("X-API-Key")
        
        if not request_api_key:
            logger.warning(f"Missing API key from {client_host}")
            return False
            
        if request_api_key != production_api_key:
            logger.warning(f"Invalid API key from {client_host}")
            return False
            
        logger.info(f"Valid API key from {client_host}")
        return True
    
    # Default: allow (for staging, test environments)
    logger.info(f"Non-prod environment ({environment}): API access allowed from {client_host}")
    return True


async def rate_limit_check(request: Request) -> None:
    """
    Check if request is within rate limits
    For now, this is a placeholder for future implementation
    """
    # In a real implementation, you would track requests by IP or user ID
    # and enforce rate limits
    pass
