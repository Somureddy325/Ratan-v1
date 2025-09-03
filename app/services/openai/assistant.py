"""
Assistant Service: Unified service for OpenAI assistant operations.
"""
import logging
from .astrology_assistant import AstrologyAssistant
from .assistant_provider import AssistantProvider

logger = logging.getLogger(__name__)

class AssistantService:
    """
    Unified assistant service for OpenAI operations.
    """
    
    def __init__(self):
        self.astrology_assistant = None
        self.provider = None
    
    def initialize(self):
        """Initialize assistant services."""
        self.provider = AssistantProvider()
        self.astrology_assistant = AstrologyAssistant()
    
    def get_astrology_assistant(self):
        """Get astrology assistant instance."""
        if not self.astrology_assistant:
            self.initialize()
        return self.astrology_assistant
    
    def get_provider(self):
        """Get assistant provider instance."""
        if not self.provider:
            self.initialize()
        return self.provider


# Factory function for dependency injection
def get_assistant_service():
    """
    Factory function to create AssistantService instance.
    Used by FastAPI dependency injection system.
    """
    return AssistantService
