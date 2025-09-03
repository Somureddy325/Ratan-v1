from fastapi import HTTPException, status
from typing import Dict, Any, Optional


class AstroRatanError(Exception):
    """Base exception class for Astro Ratan application"""
    def __init__(self, message: str):
        self.message = message
        super().__init__(self.message)


class SupabaseError(AstroRatanError):
    """Exception raised for Supabase-related errors"""
    pass


class AstroEngineError(AstroRatanError):
    """Exception raised for Astro Engine-related errors"""
    pass


class OpenAIError(AstroRatanError):
    """Exception raised for OpenAI-related errors"""
    pass


class ChartError(AstroRatanError):
    """Exception raised for chart generation or interpretation errors"""
    pass


class NotFoundError(AstroRatanError):
    """Exception raised when a resource is not found"""
    pass


class ValidationError(AstroRatanError):
    """Exception raised for data validation errors"""
    pass


def http_error_handler(error: AstroRatanError) -> HTTPException:
    """Convert application errors to HTTPExceptions"""
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    detail = {"message": str(error)}
    
    if isinstance(error, NotFoundError):
        status_code = status.HTTP_404_NOT_FOUND
    elif isinstance(error, ValidationError):
        status_code = status.HTTP_400_BAD_REQUEST
    elif isinstance(error, SupabaseError):
        detail["type"] = "database_error"
    elif isinstance(error, AstroEngineError):
        detail["type"] = "astro_engine_error"
    elif isinstance(error, OpenAIError):
        detail["type"] = "openai_error"
    elif isinstance(error, ChartError):
        detail["type"] = "chart_error"
    
    return HTTPException(status_code=status_code, detail=detail)
