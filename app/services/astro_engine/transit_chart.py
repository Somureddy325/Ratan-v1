import logging
from typing import Dict, Any
from .client import get_astro_engine_client
from ...core.errors import ChartError

logger = logging.getLogger(__name__)

class TransitChartService:
    def __init__(self):
        self.astro_engine = get_astro_engine_client()

    async def generate_chart(self, birth_data: Dict[str, Any], transit_date: str) -> Dict[str, Any]:
        """
        Generate a transit chart using Astro Engine.
        :param birth_data: Dict with user_name, birth_date, birth_time, latitude, longitude, timezone_offset
        :param transit_date: The date for which the transit chart is to be generated
        """
        required_fields = ["user_name", "birth_date", "birth_time", "latitude", "longitude", "timezone_offset"]
        for field in required_fields:
            if field not in birth_data or not birth_data[field]:
                raise ChartError(f"Missing required field: {field}")

        chart_request = {
            "user_name": birth_data["user_name"],
            "birth_date": birth_data["birth_date"],
            "birth_time": birth_data["birth_time"],
            "latitude": float(birth_data["latitude"]),
            "longitude": float(birth_data["longitude"]),
            "timezone_offset": float(birth_data["timezone_offset"]),
            "transit_date": transit_date
        }

        logger.info(f"Sending transit chart request: {chart_request}")
        chart_data = await self.astro_engine.generate_transit_chart(chart_request, transit_date)
        if not chart_data:
            raise ChartError("Failed to generate transit chart")
        return chart_data
