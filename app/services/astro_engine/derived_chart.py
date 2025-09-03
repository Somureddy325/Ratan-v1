import logging
from typing import Dict, Any
from .client import get_astro_engine_client
from ...core.errors import AstroEngineError, ChartError

logger = logging.getLogger(__name__)

class DerivedChartService:
    """
    Service for derived chart operations: validates input, calls Astro Engine for multiple derived chart types, and returns chart data.
    """
    CHART_METHODS = {
        "MOON": "generate_moon_chart",
        "BHAVA": "generate_bhava_chart",
        "D-9": "generate_navamsa_chart",
        "D-10": "generate_d10_chart",
        "D-2": "generate_d2_chart",
        "D-4": "generate_d4_chart",
        "D-3": "generate_d3_chart",
        "D-12": "generate_d12_chart",
        "D-27": "generate_d27_chart",
        "D-30": "generate_d30_chart",
        # Add more derived chart methods as needed
    }
    

    def __init__(self):
        self.astro_engine = get_astro_engine_client()

    async def generate_all_charts(self, birth_data: dict) -> dict:
        """
        Generate all fixed derived charts (MOON, BHAVA, D-9, D-10) and return as a unified dict.
        Logs and continues on error for individual charts.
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
        }
        charts = {}
        for code in self.CHART_METHODS:
            try:
                method = getattr(self.astro_engine, self.CHART_METHODS[code])
                chart_data = await method(birth_data)
                charts[code] = chart_data
            except Exception as e:
                logger.error(f"Failed to generate {code} chart: {str(e)}")
                charts[code] = None
        return charts

    async def generate_missing_charts(self, birth_data: dict, chart_codes: list[str]) -> dict:
        """
        Generate only the missing derived charts specified in chart_codes.
        Logs and continues on error for individual charts.
        Returns a dict with only the requested codes as keys.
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
        }
        results = {}
        for code in chart_codes:
            method_name = self.CHART_METHODS.get(code)
            if not method_name:
                logger.error(f"Unknown derived chart code: {code}")
                results[code] = None
                continue
            try:
                method = getattr(self.astro_engine, method_name)
                chart_data = await method(birth_data)
                results[code] = chart_data
            except Exception as e:
                logger.error(f"Failed to generate {code} chart: {str(e)}")
                results[code] = None
        return results


def get_derived_chart_service() -> DerivedChartService:
    """
    Get the derived chart service instance
    """
    return DerivedChartService()
