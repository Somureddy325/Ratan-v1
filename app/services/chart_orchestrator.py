import logging
from typing import Dict, Any, Optional
from datetime import datetime
from app.services.supabase.users import get_user_service
from app.services.supabase.charts import get_chart_service
from app.services.astro_engine.natal_chart import get_natal_chart_service
from app.services.chart_utils import normalize_chart_data
from app.services.supabase.natal import NatalChartDB
from app.services.supabase.transit import TransitChartDB

logger = logging.getLogger(__name__)

async def get_or_generate_natal_chart(user_id: str) -> Optional[Dict[str, Any]]:
    """
    Fetches natal chart from DB (using validated accessor), or generates via Astro Engine if not found. Prints raw chart data for debugging.
    """
    user_service = get_user_service()
    user_data = await user_service.get_user_by_id(user_id)
    if not user_data:
        logger.warning(f"User {user_id} not found.")
        return None
    required_fields = ["full_name", "date_of_birth", "time_of_birth", "latitude", "longitude", "timezone_offset"]
    if not all(user_data.get(f) for f in required_fields):
        logger.warning(f"User {user_id} missing required birth details.")
        return None
    # Use validated DB accessor
    natal_chart = await NatalChartDB.get_natal_chart(user_id)
    print(f"[DEBUG] Raw natal chart data for user {user_id}: {natal_chart}")
    if natal_chart:
        return normalize_chart_data(natal_chart)
    # Prepare data for Astro Engine and delegate all interaction to natal_chart_service
    natal_chart_service = get_natal_chart_service()
    try:
        birth_data = {
            "user_name": user_data["full_name"],
            "birth_date": user_data["date_of_birth"],
            "birth_time": user_data["time_of_birth"],
            "latitude": str(user_data["latitude"]),
            "longitude": str(user_data["longitude"]),
            "timezone_offset": user_data["timezone_offset"],
        }
        chart_data = await natal_chart_service.generate_chart(birth_data)
        print(f"[DEBUG] Raw generated natal chart data for user {user_id}: {chart_data}")
        return normalize_chart_data(chart_data)
    except Exception as e:
        logger.error(f"Failed to generate natal chart for user {user_id}: {str(e)}")
        return None

async def get_or_generate_transit_chart(user_id: str) -> Optional[Dict[str, Any]]:
    """
    Fetches transit chart from DB (using validated accessor). Prints raw chart data for debugging.
    """
    user_service = get_user_service()
    user_data = await user_service.get_user_by_id(user_id)
    if not user_data:
        logger.warning(f"User {user_id} not found.")
        return None
    required_fields = ["full_name", "date_of_birth", "time_of_birth", "latitude", "longitude", "timezone_offset"]
    if not all(user_data.get(f) for f in required_fields):
        logger.warning(f"User {user_id} missing required birth details.")
        return None
    # Use validated DB accessor
    transit_chart = await TransitChartDB.get_transit_chart(user_id)
    print(f"[DEBUG] Raw transit chart data for user {user_id}: {transit_chart}")
    if transit_chart:
        return normalize_chart_data(transit_chart)
    logger.warning(f"No transit chart found for user {user_id} in DB.")
    return None

# get_or_generate_transit_chart implemented above using TransitChartDB
