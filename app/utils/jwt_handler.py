"""
JWT Handler Module - Enterprise-grade JWT token management
===========================================================

This module provides secure JWT token creation and verification for WebSocket authentication.
Implements industry best practices for token security, including:

- Secure token generation with configurable expiration
- Comprehensive token validation with detailed error handling
- Issuer verification for enhanced security
- Type hints and proper error handling for production use

Security Features:
- No hardcoded secrets (environment-based configuration)
- Proper token expiration handling
- Detailed validation errors for debugging
- Protection against common JWT vulnerabilities

Author: Astro Ratan Development Team
Created: August 24, 2025
Phase: 1 - Authentication Integration
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional
from jose import JWTError, jwt
from jose.exceptions import ExpiredSignatureError, JWTClaimsError
from app.core.config import settings

# Configure logger for JWT operations
logger = logging.getLogger(__name__)

class JWTError(Exception):
    """Custom JWT-related exceptions for better error handling"""
    pass

class TokenExpiredError(JWTError):
    """Raised when JWT token has expired"""
    pass

class TokenInvalidError(JWTError):
    """Raised when JWT token is invalid or malformed"""
    pass

class TokenClaimsError(JWTError):
    """Raised when JWT token claims are invalid"""
    pass

def create_jwt_token(
    user_id: str, 
    additional_claims: Optional[Dict[str, Any]] = None,
    expiration_override: Optional[int] = None
) -> str:
    """
    Create a secure JWT token for the given user.
    
    Args:
        user_id (str): Unique identifier for the user
        additional_claims (Dict[str, Any], optional): Additional claims to include in token
        expiration_override (int, optional): Override default expiration hours
        
    Returns:
        str: Encoded JWT token
        
    Raises:
        JWTError: If token creation fails
        
    Example:
        >>> token = create_jwt_token("user123", {"role": "premium"})
        >>> print(f"Token: {token}")
    """
    if not user_id or not isinstance(user_id, str):
        raise TokenInvalidError("user_id must be a non-empty string")
        
    if not settings.JWT_SECRET:
        raise JWTError("JWT_SECRET not configured - check environment variables")
    
    try:
        # Calculate expiration time
        expiration_hours = expiration_override or settings.JWT_EXPIRATION_HOURS
        expiration_time = datetime.now(timezone.utc) + timedelta(hours=expiration_hours)
        issue_time = datetime.now(timezone.utc)
        
        # Build standard JWT claims
        payload = {
            "user_id": user_id,
            "exp": expiration_time,
            "iat": issue_time,
            "iss": settings.JWT_ISSUER,  # Issuer for additional security
            "sub": user_id,  # Subject (standard JWT claim)
            "aud": "astro-ratan-websocket",  # Audience (WebSocket service)
            "jti": f"{user_id}_{int(issue_time.timestamp())}"  # JWT ID for uniqueness
        }
        
        # Add any additional claims
        if additional_claims:
            payload.update(additional_claims)
        
        # Generate token
        token = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
        
        logger.info(f"JWT token created for user: {user_id}, expires in {expiration_hours}h")
        return token
        
    except Exception as e:
        logger.error(f"Failed to create JWT token for user {user_id}: {str(e)}")
        raise JWTError(f"Token creation failed: {str(e)}")

def verify_jwt_token(token: str) -> Dict[str, Any]:
    """
    Verify and decode a JWT token.
    
    Args:
        token (str): JWT token to verify
        
    Returns:
        Dict[str, Any]: Decoded token payload with user information
        
    Raises:
        TokenExpiredError: If token has expired
        TokenInvalidError: If token is invalid or malformed
        TokenClaimsError: If token claims are invalid
        
    Example:
        >>> payload = verify_jwt_token(token)
        >>> user_id = payload["user_id"]
        >>> print(f"Verified user: {user_id}")
    """
    if not token or not isinstance(token, str):
        raise TokenInvalidError("Token must be a non-empty string")
        
    if not settings.JWT_SECRET:
        raise JWTError("JWT_SECRET not configured - check environment variables")
    
    try:
        # Decode and verify token
        payload = jwt.decode(
            token, 
            settings.JWT_SECRET, 
            algorithms=[settings.JWT_ALGORITHM],
            options={
                "verify_exp": True,  # Verify expiration
                "verify_iat": True,  # Verify issued at
                "verify_iss": True,  # Verify issuer
                "verify_aud": True,  # Verify audience
            },
            issuer=settings.JWT_ISSUER,
            audience="astro-ratan-websocket"
        )
        
        # Validate required claims
        required_claims = ["user_id", "sub", "exp", "iat"]
        missing_claims = [claim for claim in required_claims if claim not in payload]
        if missing_claims:
            raise TokenClaimsError(f"Missing required claims: {missing_claims}")
        
        # Validate user_id matches subject
        if payload.get("user_id") != payload.get("sub"):
            raise TokenClaimsError("user_id and subject claims mismatch")
        
        user_id = payload["user_id"]
        logger.debug(f"JWT token verified successfully for user: {user_id}")
        
        return payload
        
    except ExpiredSignatureError:
        logger.warning(f"JWT token expired for token: {token[:20]}...")
        raise TokenExpiredError("Token has expired")
    except JWTClaimsError as e:
        logger.warning(f"JWT claims validation failed: {str(e)}")
        raise TokenClaimsError(f"Invalid token claims: {str(e)}")
    except JWTError as e:
        logger.warning(f"JWT verification failed: {str(e)}")
        raise TokenInvalidError(f"Invalid token: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error during JWT verification: {str(e)}")
        raise TokenInvalidError(f"Token verification failed: {str(e)}")

def extract_user_id_from_token(token: str) -> str:
    """
    Extract user_id from JWT token without full verification (for logging/debugging).
    
    Args:
        token (str): JWT token
        
    Returns:
        str: User ID from token, or "unknown" if extraction fails
        
    Note:
        This is for debugging/logging only. Always use verify_jwt_token for authentication.
    """
    try:
        # Decode without verification for debugging
        payload = jwt.get_unverified_claims(token)
        return payload.get("user_id", "unknown")
    except Exception:
        return "unknown"

def is_token_expired(token: str) -> bool:
    """
    Check if a token is expired without full verification.
    
    Args:
        token (str): JWT token to check
        
    Returns:
        bool: True if expired, False otherwise
    """
    try:
        payload = jwt.get_unverified_claims(token)
        exp = payload.get("exp")
        if not exp:
            return True
        
        expiration_time = datetime.fromtimestamp(exp, tz=timezone.utc)
        return datetime.now(timezone.utc) > expiration_time
    except Exception:
        return True

def get_token_remaining_time(token: str) -> Optional[timedelta]:
    """
    Get remaining time before token expires.
    
    Args:
        token (str): JWT token
        
    Returns:
        timedelta: Remaining time, or None if token is invalid/expired
    """
    try:
        payload = jwt.get_unverified_claims(token)
        exp = payload.get("exp")
        if not exp:
            return None
        
        expiration_time = datetime.fromtimestamp(exp, tz=timezone.utc)
        remaining = expiration_time - datetime.now(timezone.utc)
        
        return remaining if remaining.total_seconds() > 0 else None
    except Exception:
        return None

# Utility function for backward compatibility
def verify_jwt_token_simple(token: str) -> str:
    """
    Simple token verification that returns just the user_id.
    
    Args:
        token (str): JWT token to verify
        
    Returns:
        str: User ID from verified token
        
    Raises:
        TokenExpiredError: If token has expired
        TokenInvalidError: If token is invalid
        TokenClaimsError: If token claims are invalid
    """
    payload = verify_jwt_token(token)
    return payload["user_id"]
