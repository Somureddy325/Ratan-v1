"""
JWT Handler Tests - Comprehensive test suite for JWT utilities
============================================================

This module provides extensive test coverage for the JWT handler module,
ensuring security, reliability, and proper error handling.

Test Categories:
- Token creation with various scenarios
- Token verification and validation
- Error handling and edge cases
- Security features and edge conditions
- Performance and reliability tests

Author: Astro Ratan Development Team
Created: August 24, 2025
Phase: 1 - Authentication Integration
"""

import pytest
import time
from datetime import datetime, timedelta, timezone
from unittest.mock import patch, MagicMock
from jose import jwt

from app.utils.jwt_handler import (
    create_jwt_token,
    verify_jwt_token,
    extract_user_id_from_token,
    is_token_expired,
    get_token_remaining_time,
    verify_jwt_token_simple,
    JWTError,
    TokenExpiredError,
    TokenInvalidError,
    TokenClaimsError
)
from app.core.config import settings

class TestJWTTokenCreation:
    """Test JWT token creation functionality"""
    
    def test_create_valid_token(self):
        """Test creating a valid JWT token"""
        user_id = "test_user_123"
        token = create_jwt_token(user_id)
        
        assert isinstance(token, str)
        assert len(token) > 0
        
        # Verify token can be decoded
        payload = jwt.get_unverified_claims(token)
        assert payload["user_id"] == user_id
        assert payload["sub"] == user_id
        assert "exp" in payload
        assert "iat" in payload
        assert payload["iss"] == settings.JWT_ISSUER
        assert payload["aud"] == "astro-ratan-websocket"
    
    def test_create_token_with_additional_claims(self):
        """Test creating token with additional claims"""
        user_id = "test_user_123"
        additional_claims = {"role": "premium", "subscription": "active"}
        
        token = create_jwt_token(user_id, additional_claims)
        payload = jwt.get_unverified_claims(token)
        
        assert payload["role"] == "premium"
        assert payload["subscription"] == "active"
        assert payload["user_id"] == user_id
    
    def test_create_token_with_custom_expiration(self):
        """Test creating token with custom expiration"""
        user_id = "test_user_123"
        custom_hours = 2
        
        token = create_jwt_token(user_id, expiration_override=custom_hours)
        payload = jwt.get_unverified_claims(token)
        
        exp_time = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
        iat_time = datetime.fromtimestamp(payload["iat"], tz=timezone.utc)
        
        duration = exp_time - iat_time
        assert abs(duration.total_seconds() - (custom_hours * 3600)) < 60  # Within 1 minute
    
    def test_create_token_invalid_user_id(self):
        """Test token creation with invalid user_id"""
        with pytest.raises(TokenInvalidError):
            create_jwt_token("")
        
        with pytest.raises(TokenInvalidError):
            create_jwt_token(None)
        
        with pytest.raises(TokenInvalidError):
            create_jwt_token(123)  # Not a string
    
    @patch('app.core.config.settings.JWT_SECRET', None)
    def test_create_token_missing_secret(self):
        """Test token creation when JWT_SECRET is missing"""
        with pytest.raises(JWTError, match="JWT_SECRET not configured"):
            create_jwt_token("test_user")

class TestJWTTokenVerification:
    """Test JWT token verification functionality"""
    
    def test_verify_valid_token(self):
        """Test verifying a valid token"""
        user_id = "test_user_123"
        additional_claims = {"role": "premium"}
        
        token = create_jwt_token(user_id, additional_claims)
        payload = verify_jwt_token(token)
        
        assert payload["user_id"] == user_id
        assert payload["sub"] == user_id
        assert payload["role"] == "premium"
        assert payload["iss"] == settings.JWT_ISSUER
        assert payload["aud"] == "astro-ratan-websocket"
    
    def test_verify_expired_token(self):
        """Test verifying an expired token"""
        user_id = "test_user_123"
        
        # Create token that expires immediately
        with patch('app.utils.jwt_handler.datetime') as mock_datetime:
            past_time = datetime.now(timezone.utc) - timedelta(hours=1)
            mock_datetime.now.return_value = past_time
            mock_datetime.fromtimestamp = datetime.fromtimestamp
            
            token = create_jwt_token(user_id, expiration_override=0)
        
        with pytest.raises(TokenExpiredError):
            verify_jwt_token(token)
    
    def test_verify_invalid_token_format(self):
        """Test verifying malformed tokens"""
        with pytest.raises(TokenInvalidError):
            verify_jwt_token("invalid.token.format")
        
        with pytest.raises(TokenInvalidError):
            verify_jwt_token("")
        
        with pytest.raises(TokenInvalidError):
            verify_jwt_token(None)
        
        with pytest.raises(TokenInvalidError):
            verify_jwt_token("not.a.jwt")
    
    def test_verify_token_wrong_signature(self):
        """Test verifying token with wrong signature"""
        user_id = "test_user_123"
        
        # Create token with different secret
        payload = {
            "user_id": user_id,
            "sub": user_id,
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
            "iat": datetime.now(timezone.utc),
            "iss": settings.JWT_ISSUER,
            "aud": "astro-ratan-websocket"
        }
        
        wrong_token = jwt.encode(payload, "wrong_secret", algorithm=settings.JWT_ALGORITHM)
        
        with pytest.raises(TokenInvalidError):
            verify_jwt_token(wrong_token)
    
    def test_verify_token_missing_claims(self):
        """Test verifying token with missing required claims"""
        # Create token without required claims
        payload = {
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
            "iat": datetime.now(timezone.utc),
        }
        
        token = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
        
        with pytest.raises(TokenClaimsError):
            verify_jwt_token(token)
    
    def test_verify_token_mismatched_claims(self):
        """Test verifying token with mismatched user_id and subject"""
        payload = {
            "user_id": "user1",
            "sub": "user2",  # Different from user_id
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
            "iat": datetime.now(timezone.utc),
            "iss": settings.JWT_ISSUER,
            "aud": "astro-ratan-websocket"
        }
        
        token = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
        
        with pytest.raises(TokenClaimsError):
            verify_jwt_token(token)

class TestJWTUtilityFunctions:
    """Test JWT utility functions"""
    
    def test_extract_user_id_from_valid_token(self):
        """Test extracting user_id from valid token"""
        user_id = "test_user_123"
        token = create_jwt_token(user_id)
        
        extracted_id = extract_user_id_from_token(token)
        assert extracted_id == user_id
    
    def test_extract_user_id_from_invalid_token(self):
        """Test extracting user_id from invalid token"""
        extracted_id = extract_user_id_from_token("invalid.token")
        assert extracted_id == "unknown"
    
    def test_is_token_expired_valid_token(self):
        """Test checking expiration of valid token"""
        user_id = "test_user_123"
        token = create_jwt_token(user_id)
        
        assert not is_token_expired(token)
    
    def test_is_token_expired_expired_token(self):
        """Test checking expiration of expired token"""
        user_id = "test_user_123"
        
        # Create expired token
        with patch('app.utils.jwt_handler.datetime') as mock_datetime:
            past_time = datetime.now(timezone.utc) - timedelta(hours=2)
            mock_datetime.now.return_value = past_time
            mock_datetime.fromtimestamp = datetime.fromtimestamp
            
            token = create_jwt_token(user_id, expiration_override=1)
        
        assert is_token_expired(token)
    
    def test_is_token_expired_invalid_token(self):
        """Test checking expiration of invalid token"""
        assert is_token_expired("invalid.token")
    
    def test_get_token_remaining_time_valid(self):
        """Test getting remaining time for valid token"""
        user_id = "test_user_123"
        token = create_jwt_token(user_id, expiration_override=2)
        
        remaining = get_token_remaining_time(token)
        assert remaining is not None
        assert remaining.total_seconds() > 0
        assert remaining.total_seconds() <= 2 * 3600  # Less than or equal to 2 hours
    
    def test_get_token_remaining_time_expired(self):
        """Test getting remaining time for expired token"""
        user_id = "test_user_123"
        
        # Create expired token
        with patch('app.utils.jwt_handler.datetime') as mock_datetime:
            past_time = datetime.now(timezone.utc) - timedelta(hours=2)
            mock_datetime.now.return_value = past_time
            mock_datetime.fromtimestamp = datetime.fromtimestamp
            
            token = create_jwt_token(user_id, expiration_override=1)
        
        remaining = get_token_remaining_time(token)
        assert remaining is None
    
    def test_get_token_remaining_time_invalid(self):
        """Test getting remaining time for invalid token"""
        remaining = get_token_remaining_time("invalid.token")
        assert remaining is None
    
    def test_verify_jwt_token_simple(self):
        """Test simple token verification that returns user_id"""
        user_id = "test_user_123"
        token = create_jwt_token(user_id)
        
        verified_user_id = verify_jwt_token_simple(token)
        assert verified_user_id == user_id
    
    def test_verify_jwt_token_simple_invalid(self):
        """Test simple token verification with invalid token"""
        with pytest.raises(TokenInvalidError):
            verify_jwt_token_simple("invalid.token")

class TestJWTSecurity:
    """Test JWT security features"""
    
    def test_token_uniqueness(self):
        """Test that tokens are unique even for same user"""
        user_id = "test_user_123"
        
        token1 = create_jwt_token(user_id)
        time.sleep(1)  # Ensure different iat
        token2 = create_jwt_token(user_id)
        
        assert token1 != token2
        
        # Check JTI uniqueness
        payload1 = jwt.get_unverified_claims(token1)
        payload2 = jwt.get_unverified_claims(token2)
        assert payload1["jti"] != payload2["jti"]
    
    def test_token_audience_validation(self):
        """Test that tokens validate audience correctly"""
        user_id = "test_user_123"
        
        # Create token with wrong audience
        payload = {
            "user_id": user_id,
            "sub": user_id,
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
            "iat": datetime.now(timezone.utc),
            "iss": settings.JWT_ISSUER,
            "aud": "wrong-audience"
        }
        
        token = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
        
        with pytest.raises(TokenInvalidError):
            verify_jwt_token(token)
    
    def test_token_issuer_validation(self):
        """Test that tokens validate issuer correctly"""
        user_id = "test_user_123"
        
        # Create token with wrong issuer
        payload = {
            "user_id": user_id,
            "sub": user_id,
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
            "iat": datetime.now(timezone.utc),
            "iss": "wrong-issuer",
            "aud": "astro-ratan-websocket"
        }
        
        token = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
        
        with pytest.raises(TokenInvalidError):
            verify_jwt_token(token)

class TestJWTPerformance:
    """Test JWT performance characteristics"""
    
    def test_token_creation_performance(self):
        """Test token creation performance"""
        user_id = "test_user_123"
        
        start_time = time.time()
        for i in range(100):
            create_jwt_token(f"{user_id}_{i}")
        end_time = time.time()
        
        # Should create 100 tokens in less than 1 second
        assert (end_time - start_time) < 1.0
    
    def test_token_verification_performance(self):
        """Test token verification performance"""
        user_id = "test_user_123"
        tokens = [create_jwt_token(f"{user_id}_{i}") for i in range(50)]
        
        start_time = time.time()
        for token in tokens:
            verify_jwt_token(token)
        end_time = time.time()
        
        # Should verify 50 tokens in less than 1 second
        assert (end_time - start_time) < 1.0

# Integration test for end-to-end JWT workflow
class TestJWTIntegration:
    """Test complete JWT workflow integration"""
    
    def test_complete_jwt_workflow(self):
        """Test complete JWT creation, verification, and utility workflow"""
        user_id = "integration_test_user"
        additional_claims = {"role": "premium", "subscription": "active"}
        
        # 1. Create token
        token = create_jwt_token(user_id, additional_claims)
        assert isinstance(token, str)
        
        # 2. Verify token
        payload = verify_jwt_token(token)
        assert payload["user_id"] == user_id
        assert payload["role"] == "premium"
        
        # 3. Extract user_id
        extracted_id = extract_user_id_from_token(token)
        assert extracted_id == user_id
        
        # 4. Check expiration
        assert not is_token_expired(token)
        
        # 5. Get remaining time
        remaining = get_token_remaining_time(token)
        assert remaining is not None
        assert remaining.total_seconds() > 0
        
        # 6. Simple verification
        simple_user_id = verify_jwt_token_simple(token)
        assert simple_user_id == user_id
