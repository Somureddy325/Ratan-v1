"""
ChartService: Unified service for chart operations.
Combines natal, transit, derived, and interpreted chart services.
"""
import logging
from typing import Optional, Any, Dict
from .natal import NatalChartDB
from .transit import TransitChartDB
from .derived import DerivedChartDB
from .interpreted_charts_service import InterpretedChartsService

logger = logging.getLogger(__name__)

class ChartService:
    """
    Unified chart service combining all chart-related operations.
    """
    
    def __init__(self):
        self.natal = None
        self.transit = None
        self.derived = None
        self.interpreted = None
    
    async def initialize(self):
        """Initialize all chart services."""
        self.natal = await NatalChartDB.create()
        self.transit = await TransitChartDB.create()
        self.derived = await DerivedChartDB.create()
        self.interpreted = await InterpretedChartsService.create()
    
    async def get_natal_chart(self, user_id: str) -> Optional[Any]:
        """Get natal chart for user."""
        if not self.natal:
            await self.initialize()
        return await self.natal.get_natal_chart(user_id)
    
    async def get_transit_chart(self, user_id: str) -> Optional[Any]:
        """Get transit chart for user."""
        if not self.transit:
            await self.initialize()
        return await self.transit.get_transit_chart(user_id)
    
    async def get_d9_chart(self, user_id: str) -> Optional[Any]:
        """Get D9 chart for user."""
        if not self.derived:
            await self.initialize()
        return await self.derived.get_d9_chart(user_id)
    
    async def get_interpretation(self, user_id: str, chart_type: str = "natal") -> Optional[Dict]:
        """Get chart interpretation for user."""
        if not self.interpreted:
            await self.initialize()
        return await self.interpreted.get_interpretation(user_id, chart_type)


# Factory function for dependency injection
def get_chart_service():
    """
    Factory function to create ChartService instance.
    Used by FastAPI dependency injection system.
    """
    return ChartService
