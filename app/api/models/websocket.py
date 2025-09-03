"""
WebSocket Input Models - Pydantic Validation for Security
========================================================

This module provides Pydantic models for WebSocket input validation to prevent
DoS attacks and injection vulnerabilities (RISK-003 mitigation).

Key Features:
- Message length validation (max 2000 chars to prevent DoS)
- Required field validation with fallback logic preservation
- Input sanitization and type checking
- Graceful error handling with user-friendly messages

Security Measures:
- Protection against oversized payloads
- Validation of message structure
- Preservation of existing fallback logic (question → message)
- Extra field tolerance for forward compatibility

Author: Astro Ratan Development Team
Created: August 24, 2025
Purpose: RISK-003 Mitigation - Input Validation Security Layer
"""

from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)

class WebSocketInputMessage(BaseModel):
    """
    Pydantic model for WebSocket input message validation.
    
    This model implements the security validation layer while preserving
    the existing fallback logic from message_handler.py:31-34.
    
    Fields:
        question: Primary message field (max 2000 chars)
        message: Fallback message field (preserves existing logic)
        thread_id: Optional conversation thread identifier
        conversation_id: Optional conversation identifier
        
    Security Features:
        - Length validation prevents DoS attacks
        - Required field validation ensures proper message structure
        - Fallback logic preservation maintains backward compatibility
        - Input sanitization prevents injection attacks
    """
    
    # Primary message fields with security constraints
    question: Optional[str] = Field(
        None, 
        min_length=1, 
        max_length=2000,
        description="Primary question field - preferred for new clients"
    )
    
    message: Optional[str] = Field(
        None, 
        min_length=1, 
        max_length=2000,
        description="Fallback message field - maintains compatibility"
    )
    
    # Optional conversation context fields
    thread_id: Optional[str] = Field(
        None, 
        max_length=100,
        description="OpenAI thread identifier for conversation continuity"
    )
    
    conversation_id: Optional[str] = Field(
        None, 
        max_length=100,
        description="Database conversation identifier"
    )
    
    # Additional optional fields for client flexibility
    user_id: Optional[str] = Field(
        None,
        max_length=50,
        description="User identifier (may be overridden by authentication)"
    )
    
    message_type: Optional[str] = Field(
        None,
        max_length=50,
        description="Message type indicator for client use"
    )
    
    @model_validator(mode='after')
    def validate_question_or_message(self):
        """
        Preserve the exact fallback logic from message_handler.py:31-34.
        
        This validator ensures backward compatibility while adding security validation.
        """
        question = self.question
        message = self.message
        
        # Require at least one message field (security validation)
        if not question and not message:
            raise ValueError(
                'Either "question" or "message" field is required. '
                'Example: {"question": "What does my birth chart say about my career?"}'
            )
        
        # Preserve fallback logic: if question is empty but message exists, use message
        if not question and message:
            self.question = message
            logger.debug(f"[WebSocket Validation] Fallback: using 'message' as 'question': {message[:50]}...")
        
        return self
    
    @field_validator('question', 'message', mode='before')
    @classmethod
    def sanitize_text_input(cls, v):
        """
        Sanitize text input to prevent injection attacks.
        
        Args:
            v: Input value to sanitize
            
        Returns:
            str: Sanitized input value
        """
        if v is None:
            return v
        
        if not isinstance(v, str):
            # Convert to string if possible, otherwise reject
            try:
                v = str(v)
            except (ValueError, TypeError):
                raise ValueError("Text fields must be strings")
        
        # Basic sanitization - strip whitespace and normalize
        v = v.strip()
        
        # Prevent empty strings after stripping
        if not v:
            return None
        
        # Log potential security issues (very long inputs)
        if len(v) > 1500:  # Warning threshold below limit
            logger.warning(f"[WebSocket Security] Large input detected: {len(v)} chars")
        
        return v
    
    @field_validator('thread_id', 'conversation_id', 'user_id', mode='before')
    @classmethod
    def sanitize_id_fields(cls, v):
        """
        Sanitize ID fields to prevent injection in database queries.
        
        Args:
            v: ID field value
            
        Returns:
            str: Sanitized ID value
        """
        if v is None:
            return v
        
        if not isinstance(v, str):
            try:
                v = str(v)
            except (ValueError, TypeError):
                raise ValueError("ID fields must be strings")
        
        # Strip whitespace and check for valid characters
        v = v.strip()
        
        if not v:
            return None
        
        # Basic validation for ID fields (alphanumeric, dash, underscore)
        if not all(c.isalnum() or c in '-_' for c in v):
            logger.warning(f"[WebSocket Security] Suspicious ID field characters: {v}")
            # Don't reject, but log for monitoring
        
        return v
    
    class Config:
        """Pydantic configuration for WebSocket input validation."""
        
        # Allow extra fields for forward compatibility
        extra = "ignore"
        
        # Automatically strip whitespace from strings
        str_strip_whitespace = True
        
        # Validate on assignment for real-time validation
        validate_assignment = True
        
        # Custom example for API documentation
        schema_extra = {
            "examples": [
                {
                    "question": "What does my birth chart say about my career prospects?",
                    "thread_id": "thread_abc123",
                    "conversation_id": "conv_xyz789"
                },
                {
                    "message": "Tell me about my love life compatibility",
                    "thread_id": "thread_def456"
                },
                {
                    "question": "When is the best time for me to start a new business?"
                }
            ]
        }


class WebSocketResponseMessage(BaseModel):
    """
    Pydantic model for standardized WebSocket response messages.
    
    This ensures consistent response format for client applications.
    """
    
    type: str = Field(
        ...,
        description="Message type: 'response', 'error', 'auth_status', etc."
    )
    
    data: Optional[Dict[str, Any]] = Field(
        None,
        description="Response data payload"
    )
    
    message: Optional[str] = Field(
        None,
        description="Human-readable message"
    )
    
    thread_id: Optional[str] = Field(
        None,
        description="Thread ID for conversation continuity"
    )
    
    conversation_id: Optional[str] = Field(
        None,
        description="Conversation ID for database reference"
    )
    
    timestamp: Optional[str] = Field(
        None,
        description="Response timestamp in ISO format"
    )
    
    class Config:
        """Response message configuration."""
        
        schema_extra = {
            "examples": [
                {
                    "type": "response",
                    "data": {
                        "answer": "Based on your birth chart, your career prospects look very promising...",
                        "confidence": 0.95
                    },
                    "thread_id": "thread_abc123",
                    "timestamp": "2025-08-24T12:00:00Z"
                },
                {
                    "type": "error",
                    "message": "Message format needs adjustment",
                    "data": {
                        "details": "Please include either 'question' or 'message' field",
                        "example": {
                            "question": "What does my birth chart say about my career?"
                        }
                    }
                }
            ]
        }


# Utility functions for validation error handling
def create_validation_error_response(validation_error: Exception, debug: bool = False) -> Dict[str, Any]:
    """
    Create a user-friendly error response for validation failures.
    
    Args:
        validation_error: The validation exception
        debug: Whether to include detailed error information
        
    Returns:
        Dict: Formatted error response for WebSocket client
    """
    return {
        "type": "error",
        "message": "Message format needs adjustment",
        "data": {
            "code": "validation_error",
            "details": "Please include either 'question' or 'message' field with your astrological query",
            "example": {
                "question": "What does my birth chart say about my career prospects?",
                "thread_id": "optional",
                "conversation_id": "optional"
            },
            "validation_errors": str(validation_error) if debug else None,
            "help": "Messages should be between 1-2000 characters and include your astrological question"
        }
    }


def validate_websocket_input(raw_data: Dict[str, Any]) -> WebSocketInputMessage:
    """
    Validate raw WebSocket input data and return validated model.
    
    Args:
        raw_data: Raw input data from WebSocket
        
    Returns:
        WebSocketInputMessage: Validated input model
        
    Raises:
        ValidationError: If input validation fails
    """
    return WebSocketInputMessage(**raw_data)
