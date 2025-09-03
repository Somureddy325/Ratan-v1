from fastapi import Depends, HTTPException, status, Request, Header, WebSocket, WebSocketException
from typing import Optional, Dict, Any
import logging

from ..services.supabase.users import get_user_service
from ..services.supabase.charts import get_chart_service
from ..services.supabase.conversations_service import get_conversation_service
from ..services.openai.assistant import get_assistant_service
from ..services.astro_engine.client import get_astro_engine_client
from ..services.chart_interpreter.interpreter import get_chart_interpreter_service
from ..services.websocket.connection_manager import get_connection_manager
from ..services.websocket.message_handler import get_message_handler
from ..services.token_monitor import get_token_monitor
from ..services.cache.redis_service import get_chart_cache
from ..core.security import verify_api_key
from ..core.errors import NotFoundError
from ..core.config import settings
from ..utils.jwt_handler import verify_jwt_token, TokenExpiredError, TokenInvalidError, TokenClaimsError

logger = logging.getLogger(__name__)


async def get_user_service_dependency():
    """
    Dependency for user service
    """
    return get_user_service()


async def get_chart_service_dependency():
    """
    Dependency for chart service
    """
    return get_chart_service()


async def get_conversation_service_dependency():
    """
    Dependency for conversation service
    """
    return get_conversation_service()


def get_chart_cache_dependency():
    """
    Dependency for chart cache service
    """
    return get_chart_cache()


def get_assistant_service_dependency(
    chart_cache = Depends(get_chart_cache_dependency)
):
    """
    Dependency for assistant service with cache
    """
    return get_assistant_service(chart_cache=chart_cache)


async def get_astro_engine_client_dependency():
    """
    Dependency for Astro Engine client
    """
    return get_astro_engine_client()


async def get_chart_interpreter_service_dependency():
    """
    Dependency for chart interpreter service
    """
    return get_chart_interpreter_service()


async def get_connection_manager_dependency():
    """
    Dependency for WebSocket connection manager
    """
    return get_connection_manager()


async def get_message_handler_dependency():
    """
    Dependency for WebSocket message handler
    """
    return get_message_handler()


async def get_token_monitor_dependency():
    """
    Dependency for token usage monitor service
    """
    return get_token_monitor()


async def api_key_auth(request: Request, api_key: Optional[str] = None):
    """
    Dependency for API key authentication
    """
    is_valid = await verify_api_key(request, api_key)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )
    return True


async def get_current_user_dependency(request: Request, 
                                    x_user_id: Optional[str] = Header(None),
                                    user_service = Depends(get_user_service_dependency)):
    """
    Dependency for getting the current authenticated user
    """
    if not x_user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User ID header is required"
        )
    
    try:
        user = await user_service.get_user_by_id(x_user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User with ID {x_user_id} not found"
            )
        return user
    except NotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {x_user_id} not found"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# =============================================================================
# WebSocket Authentication Dependencies - Phase 1 Feature
# =============================================================================

async def verify_websocket_auth(websocket: WebSocket, token: Optional[str] = None) -> Dict[str, Any]:
    """
    Verify JWT token for WebSocket connections with graceful fallback.
    
    Args:
        websocket: The WebSocket connection
        token: JWT token from query parameters or headers
        
    Returns:
        Dict containing user information from verified token
        
    Raises:
        WebSocketException: If authentication fails and is required
        
    Note:
        This dependency supports feature flags for gradual rollout:
        - WEBSOCKET_AUTH_ENABLED: Enable/disable authentication entirely
        - WEBSOCKET_JWT_REQUIRED: Make JWT mandatory or optional
        - WEBSOCKET_AUTH_ROLLOUT_PERCENTAGE: Gradual rollout percentage
    """
    logger.debug(f"[WebSocket Auth] Verifying authentication for connection")
    
    # Feature flag: Check if WebSocket auth is enabled
    if not settings.WEBSOCKET_AUTH_ENABLED:
        logger.debug("[WebSocket Auth] Authentication disabled by feature flag")
        return {"user_id": "anonymous", "auth_method": "disabled"}
    
    # Extract token from query parameters if not provided
    if not token:
        token = websocket.query_params.get("token")
    
    # Feature flag: Check if JWT is required or optional
    if not token:
        if settings.WEBSOCKET_JWT_REQUIRED:
            logger.warning("[WebSocket Auth] JWT token required but not provided")
            raise WebSocketException(
                code=4001,  # Custom WebSocket close code for auth failure
                reason="Authentication required: JWT token missing"
            )
        else:
            logger.debug("[WebSocket Auth] JWT token not provided, allowing anonymous access")
            return {"user_id": "anonymous", "auth_method": "anonymous"}
    
    # Verify JWT token
    try:
        payload = verify_jwt_token(token)
        user_id = payload["user_id"]
        
        logger.info(f"[WebSocket Auth] JWT verification successful for user: {user_id}")
        
        # Return user information for use in WebSocket handlers
        return {
            "user_id": user_id,
            "phone_number": payload.get("phone_number"),
            "user_role": payload.get("user_role", "user"),
            "subscription_type": payload.get("subscription_type", "free"),
            "account_status": payload.get("account_status", "active"),
            "auth_method": "jwt",
            "token_claims": payload
        }
        
    except TokenExpiredError:
        logger.warning(f"[WebSocket Auth] JWT token expired for connection")
        if settings.WEBSOCKET_JWT_REQUIRED:
            raise WebSocketException(
                code=4002,  # Custom code for expired token
                reason="Authentication failed: JWT token expired"
            )
        else:
            logger.debug("[WebSocket Auth] Expired token, falling back to anonymous")
            return {"user_id": "anonymous", "auth_method": "expired_fallback"}
            
    except (TokenInvalidError, TokenClaimsError) as e:
        logger.warning(f"[WebSocket Auth] JWT token validation failed: {str(e)}")
        if settings.WEBSOCKET_JWT_REQUIRED:
            raise WebSocketException(
                code=4003,  # Custom code for invalid token
                reason=f"Authentication failed: {str(e)}"
            )
        else:
            logger.debug("[WebSocket Auth] Invalid token, falling back to anonymous")
            return {"user_id": "anonymous", "auth_method": "invalid_fallback"}
            
    except Exception as e:
        logger.error(f"[WebSocket Auth] Unexpected error during JWT verification: {str(e)}")
        if settings.WEBSOCKET_JWT_REQUIRED:
            raise WebSocketException(
                code=4000,  # Generic auth failure
                reason="Authentication failed: Internal error"
            )
        else:
            logger.debug("[WebSocket Auth] Unexpected error, falling back to anonymous")
            return {"user_id": "anonymous", "auth_method": "error_fallback"}


async def get_websocket_user(websocket: WebSocket) -> Dict[str, Any]:
    """
    Dependency for getting authenticated user in WebSocket endpoints.
    
    Args:
        websocket: The WebSocket connection
        
    Returns:
        Dict containing user information
        
    Usage:
        @app.websocket("/ws")
        async def websocket_endpoint(
            websocket: WebSocket,
            current_user: Dict[str, Any] = Depends(get_websocket_user)
        ):
            user_id = current_user["user_id"]
            # ... handle WebSocket connection
    """
    return await verify_websocket_auth(websocket)


# Utility function for manual token verification in WebSocket handlers
async def verify_websocket_token_manual(token: str) -> Dict[str, Any]:
    """
    Manual JWT verification for WebSocket handlers that need custom auth logic.
    
    Args:
        token: JWT token to verify
        
    Returns:
        Dict containing user information from verified token
        
    Raises:
        TokenExpiredError: If token has expired
        TokenInvalidError: If token is invalid
        TokenClaimsError: If token claims are invalid
        
    Note:
        This function does not respect feature flags - it always validates.
        Use verify_websocket_auth() for feature flag support.
    """
    payload = verify_jwt_token(token)
    
    return {
        "user_id": payload["user_id"],
        "phone_number": payload.get("phone_number"),
        "user_role": payload.get("user_role", "user"),
        "subscription_type": payload.get("subscription_type", "free"),
        "account_status": payload.get("account_status", "active"),
        "auth_method": "jwt_manual",
        "token_claims": payload
    }


# Legacy compatibility - maintain existing behavior for gradual migration
async def get_current_user_websocket_legacy(websocket: WebSocket) -> Dict[str, Any]:
    """
    Legacy WebSocket user dependency for backward compatibility.
    
    This function maintains the old behavior during migration period.
    Will be removed in Phase 2.
    """
    logger.debug("[WebSocket Auth] Using legacy authentication (compatibility mode)")
    return {"user_id": "legacy_user", "auth_method": "legacy"}
