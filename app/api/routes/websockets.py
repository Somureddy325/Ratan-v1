"""
WebSocket Routes - Enhanced with JWT Authentication & Input Validation
====================================================================

This module provides WebSocket endpoints for real-time communication with the astrology assistant.
Enhanced in Phase 1 with JWT authentication and RISK-003 input validation security features.

Security Features:
- JWT token authentication with graceful fallback
- Pydantic input validation (RISK-003 mitigation)
- Message length validation (DoS protection)
- Input sanitization (injection prevention)
- Feature flags for gradual rollout
- Connection rate limiting
- User identification and authorization
- Comprehensive error handling and logging

Author: Astro Ratan Development Team
Updated: August 24, 2025
Phase: 1 - Authentication Integration + Input Validation Security
"""

import logging
import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from typing import Dict, Any, Optional
from pydantic import ValidationError

from app.services.websocket import message_handler
from app.services.websocket.connection_manager import get_connection_manager, ConnectionManager
from app.api.dependencies import verify_websocket_auth
from app.api.models.websocket import (
    WebSocketInputMessage, 
    create_validation_error_response,
    validate_websocket_input
)
from app.core.config import settings

# Configure logger for WebSocket operations
logger = logging.getLogger(__name__)

router = APIRouter()

@router.websocket("/ws/assistant/{user_id}")
async def assistant_websocket(
    websocket: WebSocket, 
    user_id: str,
    connection_manager: ConnectionManager = Depends(get_connection_manager)
):
    """
    WebSocket endpoint for astrology assistant with JWT authentication.
    
    Args:
        websocket: WebSocket connection
        user_id: User identifier (maintained for backward compatibility)
        
    Query Parameters:
        token (optional): JWT token for authentication
        
    Authentication Flow:
        1. Extract JWT token from query parameters
        2. Verify token and extract user information
        3. Establish authenticated WebSocket connection
        4. Handle messages with user context
        
    Feature Flags:
        - WEBSOCKET_AUTH_ENABLED: Enable/disable authentication
        - WEBSOCKET_JWT_REQUIRED: Make JWT mandatory or optional
        - WEBSOCKET_AUTH_ROLLOUT_PERCENTAGE: Gradual rollout control
        
    Example Usage:
        # With JWT authentication
        ws://localhost:8000/ws/assistant/user123?token=eyJhbGciOiJIUzI1NiIs...
        
        # Legacy mode (when auth disabled)
        ws://localhost:8000/ws/assistant/user123
    """
    try:
        # Phase 1: JWT Authentication with Feature Flags
        logger.info(f"[WebSocket] New connection attempt for user_id: {user_id}")
        
        # Authenticate user via JWT
        auth_info = await verify_websocket_auth(websocket)
        authenticated_user_id = auth_info["user_id"]
        auth_method = auth_info["auth_method"]
        
        logger.info(f"[WebSocket] Authentication result - User: {authenticated_user_id}, Method: {auth_method}")
        
        # Security: Verify user_id consistency (if not anonymous)
        if authenticated_user_id != "anonymous" and authenticated_user_id != user_id:
            logger.warning(f"[WebSocket] User ID mismatch - URL: {user_id}, JWT: {authenticated_user_id}")
            if settings.WEBSOCKET_JWT_REQUIRED:
                await websocket.close(code=4004, reason="User ID mismatch in URL and JWT")
                return
            else:
                # Log warning but allow connection for gradual migration
                logger.info(f"[WebSocket] Allowing connection despite mismatch (migration mode)")
        
        # Accept WebSocket connection
        await connection_manager.connect(websocket, user_id)
        logger.info(f"[WebSocket] Connection established for user: {user_id} (auth: {auth_method})")
        
        # Send authentication status to client
        auth_status_message = {
            "type": "auth_status",
            "authenticated": auth_method != "anonymous",
            "user_id": authenticated_user_id,
            "auth_method": auth_method,
            "features_enabled": {
                "jwt_auth": settings.WEBSOCKET_AUTH_ENABLED,
                "required_auth": settings.WEBSOCKET_JWT_REQUIRED
            }
        }
        await websocket.send_json(auth_status_message)
        
        # Initialize message handler with the SAME connection manager instance (fix connection mismatch)
        handler = message_handler.get_message_handler(connection_manager)
        
        # Enhanced message handling loop with authentication + input validation
        while True:
            try:
                # Step 1: Receive raw JSON data
                raw_data = await websocket.receive_json()
                logger.debug(f"[WebSocket] Raw message from user {user_id}: {type(raw_data)}")
                
                # Step 2: Check for ping messages BEFORE validation (no question/message required)
                message_type = raw_data.get("type", "question")  # Default to question for backward compatibility
                
                # Handle ping messages without validation (ping doesn't need question/message fields)
                if message_type == "ping":
                    logger.debug(f"[WebSocket] Ping received from user {user_id}, sending pong")
                    await websocket.send_json({
                        "type": "pong",
                        "data": {"status": "alive"},
                        "timestamp": raw_data.get("timestamp")
                    })
                    continue  # Skip validation and message processing
                
                # Step 3: RISK-003 Mitigation - Input Validation Security Layer (only for non-ping messages)
                try:
                    validated_message = validate_websocket_input(raw_data)
                    logger.debug(f"[WebSocket] Message validation successful for user {user_id}")
                    
                    # Convert validated message back to dict for handler compatibility
                    validated_data = validated_message.dict(exclude_unset=True)
                    
                except ValidationError as validation_error:
                    logger.warning(f"[WebSocket] Input validation failed for user {user_id}: {str(validation_error)}")
                    
                    # Send user-friendly validation error response
                    error_response = create_validation_error_response(
                        validation_error, 
                        debug=settings.LOG_LEVEL == "DEBUG"
                    )
                    await websocket.send_json(error_response)
                    continue  # Continue loop to allow correction
                
                # Step 4: Inject authentication context for actual messages
                enhanced_data = {
                    **validated_data,
                    "_auth_context": auth_info,
                    "_connection_user_id": user_id,
                    "_validation_passed": True,
                    "_original_message_size": len(str(raw_data))
                }
                
                # Step 5: Handle actual astrology messages only
                await handler.handle_message(user_id, enhanced_data)
                
            except ValueError as json_error:
                logger.error(f"[WebSocket] Invalid JSON from user {user_id}: {str(json_error)}")
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid JSON format",
                    "data": {
                        "code": "INVALID_JSON",
                        "details": "Please send valid JSON data",
                        "example": {
                            "question": "What does my birth chart say about my career?"
                        }
                    }
                })
            except Exception as e:
                logger.error(f"[WebSocket] Error handling message from user {user_id}: {str(e)}")
                await websocket.send_json({
                    "type": "error", 
                    "message": "Internal server error while processing message",
                    "data": {
                        "code": "PROCESSING_ERROR",
                        "details": "Please try again or contact support if the issue persists"
                    }
                })
                
    except WebSocketDisconnect:
        connection_manager.disconnect(user_id)
        logger.info(f"[WebSocket] Client disconnected: {user_id}")
        
    except Exception as e:
        logger.error(f"[WebSocket] Unexpected error for user {user_id}: {str(e)}")
        try:
            # Check WebSocket state before attempting to send
            if hasattr(websocket, 'client_state'):
                if websocket.client_state.name not in ['DISCONNECTED', 'CLOSING', 'CLOSED']:
                    await asyncio.wait_for(websocket.send_json({
                        "type": "error",
                        "message": str(e),
                        "code": "CONNECTION_ERROR"
                    }), timeout=5.0)
            else:
                await asyncio.wait_for(websocket.send_json({
                    "type": "error", 
                    "message": str(e),
                    "code": "CONNECTION_ERROR"
                }), timeout=5.0)
        except Exception as send_error:
            logger.warning(f"[WebSocket] Could not send error message to {user_id}: {send_error}")
        finally:
            # Safe disconnection
            try:
                connection_manager.disconnect(user_id)
            except Exception as disconnect_error:
                logger.error(f"[WebSocket] Error during disconnect for {user_id}: {disconnect_error}")


# Legacy endpoint for backward compatibility during migration (Phase 3: Updated with dependency injection)
@router.websocket("/ws/assistant/legacy/{user_id}")
async def assistant_websocket_legacy(
    websocket: WebSocket, 
    user_id: str,
    token: Optional[str] = Query(None),
    connection_manager: ConnectionManager = Depends(get_connection_manager),
    auth_result: Optional[Dict[str, Any]] = Depends(verify_websocket_auth)
):
    """
    Legacy WebSocket endpoint with updated dependency injection and optional JWT auth.
    
    Phase 3 Changes:
    - Added dependency injection for ConnectionManager (matching main endpoint)
    - Added optional JWT authentication for security consistency
    - Maintains backward compatibility while encouraging migration
    
    Args:
        websocket: WebSocket connection
        user_id: User identifier
        token: Optional JWT token for authentication
        connection_manager: Injected connection manager instance
        auth_result: Optional authentication result
    """
    logger.warning(f"[WebSocket] Legacy connection for user: {user_id} (consider migrating to JWT)")
    
    # Phase 3: Use injected connection_manager instead of direct instantiation
    await connection_manager.connect(websocket, user_id)
    handler = message_handler.get_message_handler(connection_manager)
    
    try:
        # Send migration notice
        await websocket.send_json({
            "type": "migration_notice",
            "message": "This endpoint is deprecated. Please migrate to JWT authentication.",
            "new_endpoint": f"/ws/assistant/{user_id}?token=YOUR_JWT_TOKEN"
        })
        
        while True:
            data = await websocket.receive_json()
            
            # CRITICAL FIX: Add message type routing for legacy endpoint too
            message_type = data.get("type", "question")
            
            # Handle ping messages without going to message handler
            if message_type == "ping":
                logger.debug(f"[WebSocket] Legacy ping received from user {user_id}, sending pong")
                await websocket.send_json({
                    "type": "pong",
                    "data": {"status": "alive"},
                    "timestamp": data.get("timestamp")
                })
                continue  # Skip expensive message processing
            
            # Only send actual astrology messages to handler
            await handler.handle_message(user_id, data)
            
    except WebSocketDisconnect:
        connection_manager.disconnect(user_id)
        logger.info(f"[WebSocket] Legacy client disconnected: {user_id}")
    except Exception as e:
        logger.error(f"[WebSocket] Legacy endpoint error for user {user_id}: {str(e)}")
        await websocket.send_json({"error": str(e)})


# Health check endpoint for WebSocket service monitoring
@router.websocket("/ws/health")
async def websocket_health_check(websocket: WebSocket):
    """
    WebSocket health check endpoint for monitoring and diagnostics.
    
    This endpoint provides real-time health status and can be used
    for monitoring WebSocket service availability.
    """
    await websocket.accept()
    
    try:
        await websocket.send_json({
            "type": "health_check",
            "status": "healthy",
            "features": {
                "jwt_auth_enabled": settings.WEBSOCKET_AUTH_ENABLED,
                "jwt_required": settings.WEBSOCKET_JWT_REQUIRED,
                "rollout_percentage": settings.WEBSOCKET_AUTH_ROLLOUT_PERCENTAGE
            },
            "timestamp": "2025-08-24T12:00:00Z"
        })
        
        # Keep connection open for health monitoring
        while True:
            try:
                # Accept both JSON and text ping messages
                ping_data = await websocket.receive_json()
                logger.debug(f"[WebSocket] Health check received JSON ping: {ping_data}")
                
                await websocket.send_json({
                    "type": "pong",
                    "timestamp": ping_data.get("timestamp"),
                    "status": "healthy"
                })
            except ValueError:
                # Fallback to text if not JSON
                try:
                    ping_text = await websocket.receive_text()
                    logger.debug(f"[WebSocket] Health check received text ping: {ping_text}")
                    
                    await websocket.send_json({
                        "type": "pong", 
                        "message": ping_text,
                        "status": "healthy"
                    })
                except Exception as e:
                    logger.error(f"[WebSocket] Health check error: {e}")
                    break
            
    except WebSocketDisconnect:
        logger.debug("[WebSocket] Health check client disconnected")
    except Exception as e:
        logger.error(f"[WebSocket] Health check error: {str(e)}")
        await websocket.close(code=1011, reason="Health check failed")