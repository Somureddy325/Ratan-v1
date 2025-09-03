"""
Utility functions for Mini LLM Interpreters
"""
import logging
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)

def format_degree(degree: float) -> str:
    """Format degree with proper precision."""
    return f"{degree:.2f}°"

def sort_planets_by_house(planets: List[Dict]) -> List[Dict]:
    """Sort planets by house number for consistent ordering."""
    try:
        return sorted(planets, key=lambda p: int(p.get("house", 0)))
    except (ValueError, TypeError):
        logger.warning("Could not sort planets by house")
        return planets

def extract_dominant_planets(chart_data: Dict[str, Any]) -> List[str]:
    """Extract dominant planets from chart data."""
    try:
        dominant = chart_data.get("dominant_planets", [])
        if isinstance(dominant, str):
            return [dominant]
        elif isinstance(dominant, list):
            return dominant
        else:
            return []
    except Exception as e:
        logger.error(f"Error extracting dominant planets: {str(e)}")
        return []

def validate_chart_structure(chart_data: Dict[str, Any]) -> bool:
    """
    Validate that chart data has minimum required structure.
    
    Expected AstroEngine structure:
    {
        "ascendant": {"sign": "Aries", "degrees": "10° 20' 0.00\"", "house": 1},
        "planetary_positions": {
            "Sun": {"sign": "Leo", "degrees": "15° 30' 0.00\"", "house": 5},
            ...
        }
    }
    
    Args:
        chart_data: Chart data to validate
        
    Returns:
        True if chart structure meets minimum requirements
    """
    if not chart_data or not isinstance(chart_data, dict):
        logger.warning("Chart data is None or not a dictionary")
        return False
    
    required_fields = ["planetary_positions", "ascendant"]
    
    for field in required_fields:
        if field not in chart_data:
            logger.warning(f"Missing required field: {field}")
            return False
    
    # Validate planetary_positions structure (should be dict, not list)
    planetary_positions = chart_data.get("planetary_positions", {})
    if not isinstance(planetary_positions, dict):
        logger.warning("planetary_positions should be a dictionary")
        return False
    
    if len(planetary_positions) == 0:
        logger.warning("Empty planetary_positions data")
        return False
    
    # Validate ascendant structure
    ascendant = chart_data.get("ascendant", {})
    if not isinstance(ascendant, dict) or not ascendant.get("sign"):
        logger.warning("Invalid ascendant data structure")
        return False
    
    return True

def generate_cache_key(user_id: str, chart_type: str) -> str:
    """
    Generate standardized cache key for chart interpretations.
    
    Args:
        user_id: User identifier (must be non-empty string)
        chart_type: Chart type identifier (must be non-empty string)
        
    Returns:
        Formatted cache key string
        
    Raises:
        ValueError: If user_id or chart_type are invalid
    """
    if not user_id or not isinstance(user_id, str):
        logger.error(f"Invalid user_id for cache key: {user_id}")
        raise ValueError("Invalid user ID for cache key generation.")
    if not chart_type or not isinstance(chart_type, str):
        logger.error(f"Invalid chart_type for cache key: {chart_type}")
        raise ValueError("Invalid chart type for cache key generation.")
    return f"chart:{user_id}:{chart_type.lower()}_interpreted"
