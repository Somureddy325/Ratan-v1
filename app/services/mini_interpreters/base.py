from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
import logging

logger = logging.getLogger(__name__)

class BaseMiniInterpreter(ABC):
    """
    Abstract base class for all Mini LLM Interpreters.
    Provides common structure and interface for chart interpretation.
    Refactored to be stateless for better orchestrator integration.
    """
    
    def __init__(self):
        """Initialize the base interpreter with no dependencies for stateless operation."""
        logger.info(f"Initialized {self.__class__.__name__} interpreter")

    @abstractmethod
    async def interpret(self, user_id: str, chart_type: str, assistant_id: Optional[str] = None) -> str:
        """
        Run GPT-4o mini and return interpretation.
        Must be implemented by subclasses.
        
        Args:
            user_id: The user identifier
            chart_type: Chart type identifier (e.g., "D1", "D9", "Transit") - must be provided by subclasses
            assistant_id: Optional assistant identifier
        """
        pass

    def _validate_chart_data(self, chart_data: Dict[str, Any], required_fields: list) -> bool:
        """Validate that chart data contains required fields."""
        for field in required_fields:
            if field not in chart_data:
                logger.warning(f"Missing required field: {field}")
                return False
        return True
