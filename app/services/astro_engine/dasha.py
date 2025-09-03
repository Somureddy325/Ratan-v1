import logging
from typing import Dict, Any
from .client import get_astro_engine_client
from ...core.errors import ChartError

logger = logging.getLogger(__name__)

class DashaService:
    """
    Service for fetching dashas using the Astro Engine.
    """
    def __init__(self):
        self.astro_engine = get_astro_engine_client()

    async def generate_dashas(self, birth_data: dict) -> dict:
        """
        Generate dashas for a user.
        """
        required_fields = ["user_name", "birth_date", "birth_time", "latitude", "longitude", "timezone_offset"]
        for field in required_fields:
            if field not in birth_data or not birth_data[field]:
                raise ChartError(f"Missing required field: {field}")
        try:
            dashas = await self.astro_engine.generate_dashas(birth_data)
            return dashas
        except Exception as e:
            logger.error(f"Failed to generate dashas: {str(e)}")
            raise

def get_dasha_service() -> DashaService:
    """
    Get the dasha service instance.
    """
    return DashaService()
