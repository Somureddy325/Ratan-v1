import logging
from fastapi import Request, status
from fastapi.responses import JSONResponse
from typing import Callable, Any

from ...core.errors import AstroRatanError, NotFoundError, ValidationError, SupabaseError, AstroEngineError, OpenAIError, ChartError


logger = logging.getLogger(__name__)


class ErrorHandlerMiddleware:
    """
    Middleware for handling exceptions and returning appropriate responses
    """
    def __init__(self, app):
        self.app = app
    
    async def __call__(self, scope, receive, send) -> Any:
        if scope["type"] != "http":
            # Pass through non-HTTP requests (like WebSockets)
            await self.app(scope, receive, send)
            return
            
        request = Request(scope)
        
        try:
            await self.app(scope, receive, send)
        except AstroRatanError as e:
            response = self._handle_astro_ratan_error(e)
            await response(scope, receive, send)
        except Exception as e:
            response = self._handle_unexpected_error(e, request)
            await response(scope, receive, send)
    
    def _handle_astro_ratan_error(self, error: AstroRatanError) -> JSONResponse:
        """
        Handle application-specific errors
        """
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
            status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        elif isinstance(error, OpenAIError):
            detail["type"] = "openai_error"
            status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        elif isinstance(error, ChartError):
            detail["type"] = "chart_error"
            status_code = status.HTTP_400_BAD_REQUEST
        
        logger.error(f"Application error: {detail}")
        return JSONResponse(status_code=status_code, content=detail)
    
    def _handle_unexpected_error(self, error: Exception, request: Request) -> JSONResponse:
        """
        Handle unexpected errors
        """
        status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        detail = {
            "message": "An unexpected error occurred",
            "error": str(error)
        }
        
        logger.error(f"Unexpected error: {str(error)} for request {request.url}")
        return JSONResponse(status_code=status_code, content=detail)
