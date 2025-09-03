"""
Chart Interpreter Service: Unified service for chart interpretation operations.
"""
import logging
from .natal_interpreter import NatalChartInterpreter
from .transit_interpreter import TransitChartInterpreter  
# from .derived_interpreter import DerivedChartInterpreter  # Commented out - not implemented

logger = logging.getLogger(__name__)

class ChartInterpreterService:
    """
    Unified chart interpreter service.
    """
    
    def __init__(self):
        self.natal_interpreter = None
        self.transit_interpreter = None
        # self.derived_interpreter = None
    
    def initialize(self):
        """Initialize interpreter services."""
        self.natal_interpreter = NatalChartInterpreter()
        self.transit_interpreter = TransitChartInterpreter()
        # self.derived_interpreter = DerivedChartInterpreter()
    
    def get_natal_interpreter(self):
        """Get natal interpreter instance."""
        if not self.natal_interpreter:
            self.initialize()
        return self.natal_interpreter
    
    def get_transit_interpreter(self):
        """Get transit interpreter instance."""
        if not self.transit_interpreter:
            self.initialize()
        return self.transit_interpreter
    
    # def get_derived_interpreter(self):
    #     """Get derived interpreter instance."""
    #     if not self.derived_interpreter:
    #         self.initialize()
    #     return self.derived_interpreter


# Factory function for dependency injection
def get_chart_interpreter_service():
    """
    Factory function to create ChartInterpreterService instance.
    Used by FastAPI dependency injection system.
    """
    return ChartInterpreterService
