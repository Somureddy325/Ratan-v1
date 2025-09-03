import logging
from typing import Dict, Any
from .client import get_astro_engine_client
from ...core.errors import AstroEngineError, ChartError

logger = logging.getLogger(__name__)

class AstakavargaService:
    """
    Service for Astakavarga operations: only validates input, calls Astro Engine, and returns chart data.
    """
    def __init__(self):
        self.astro_engine = get_astro_engine_client()

    async def generate_chart(self, birth_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a Astakavarga chart using the Astro Engine
        """
        try:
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
            }
            chart_data = await self.astro_engine.generate_astakavarga(chart_request)
            if not chart_data:
                raise ChartError("Failed to generate Astakavarga chart")
            return chart_data
        except AstroEngineError as e:
            logger.error(f"Astro Engine error: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Error generating Astakavarga chart: {str(e)}")
            raise ChartError(f"Error generating Astakavarga chart: {str(e)}")


def get_astakavarga_service() -> AstakavargaService:
    """
    Get the Astakavarga service instance
    """
    return AstakavargaService()
