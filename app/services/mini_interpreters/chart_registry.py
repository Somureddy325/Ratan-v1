"""
Central registry for all Mini LLM Interpreters
Maps chart codes to interpreter classes and provides factory functions
"""
from typing import Dict, Type, Optional
import logging

logger = logging.getLogger(__name__)

# Chart code to interpreter module mapping
MINI_INTERPRETER_CHART_CODES = {
    "D1": "natal_interpreter.py",
    "TRANSIT": "transit_interpreter.py",
    "D9": "d9_interpreter.py", 
    "D10": "d10_interpreter.py",
    "DASHAS": "dasha_interpreter.py",
    "ASTAKAVARGA": "astakavarga_interpreter.py",
    # "D2": "d2_interpreter.py",
    # "D3": "d3_interpreter.py",
    # "D4": "d4_interpreter.py",
    # "D7": "d7_interpreter.py",
    # "D12": "d12_interpreter.py",
    # "D27": "d27_interpreter.py",
    # "D30": "d30_interpreter.py",
    # "MOON": "moon_interpreter.py",
    # "BHAVA": "bhava_interpreter.py",
    # "DASHAS": "dasha_interpreter.py",
    
}

# Chart descriptions for documentation
CHART_DESCRIPTIONS = {
    "D1": "Natal Chart (Rashi) - Main birth chart",
    "D9": "Navamsa Chart - Marriage and spiritual strength",
    "D10": "Dasamsa Chart - Career and profession",
    "D2": "Hora Chart - Wealth and fortune",
    "D3": "Drekkana Chart - Siblings and courage",
    "D4": "Chaturthamsha Chart - Property and assets",
    "D7": "Saptamsa Chart - Children and creativity",
    "D12": "Dwadashamsha Chart - Parents and ancestry",
    "D27": "Bhamsha Chart - Strength and weakness",
    "D30": "Trimsamsa Chart - Misfortune and evil",
    "MOON": "Moon Chart - Emotional and mental patterns",
    "BHAVA": "Bhava Chart - House-based analysis",
    "DASHAS": "Dasha Periods - Planetary periods (±6 months)",
    "ASTAKAVARGA": "Astakavarga - Ashtakvarga strength analysis",
    "TRANSIT": "Transit Analysis - Current planetary movements"
}

def get_interpreter_class(chart_code: str) -> Optional[Type]:
    """
    Get interpreter class for given chart code.
    
    Args:
        chart_code: Chart type code (e.g., 'D1', 'D9', 'MOON')
        
    Returns:
        Interpreter class or None if not found
    """
    try:
        if chart_code not in MINI_INTERPRETER_CHART_CODES:
            logger.warning(f"Unknown chart code: {chart_code}")
            return None
            
        # Dynamic import based on chart code
        module_map = {
            "D1": "natal_interpreter",
            "D9": "d9_interpreter",
            "D10": "d10_interpreter",
            "D2": "d2_interpreter", 
            "D3": "d3_interpreter",
            "D4": "d4_interpreter",
            "D7": "d7_interpreter",
            "D12": "d12_interpreter",
            "D27": "d27_interpreter",
            "D30": "d30_interpreter",
            "MOON": "moon_interpreter",
            "BHAVA": "bhava_interpreter",
            "DASHAS": "dasha_interpreter",
            "ASTAKAVARGA": "astakavarga_interpreter",
            "TRANSIT": "transit_interpreter"
        }
        
        class_map = {
            "D1": "NatalMiniInterpreter",
            "D9": "D9MiniInterpreter",
            "D10": "D10MiniInterpreter",
            "D2": "D2MiniInterpreter",
            "D3": "D3MiniInterpreter", 
            "D4": "D4MiniInterpreter",
            "D7": "D7MiniInterpreter",
            "D12": "D12MiniInterpreter",
            "D27": "D27MiniInterpreter",
            "D30": "D30MiniInterpreter",
            "MOON": "MoonMiniInterpreter",
            "BHAVA": "BhavaMiniInterpreter",
            "DASHAS": "DashaMiniInterpreter",
            "ASTAKAVARGA": "AstakavargaMiniInterpreter",
            "TRANSIT": "TransitMiniInterpreter"
        }
        
        module_name = module_map.get(chart_code)
        class_name = class_map.get(chart_code)
        
        if not module_name or not class_name:
            return None
            
        # Import the module and get the class
        module = __import__(f"app.services.mini_interpreters.{module_name}", fromlist=[class_name])
        return getattr(module, class_name)
        
    except Exception as e:
        logger.error(f"Error getting interpreter class for {chart_code}: {str(e)}")
        return None

def get_supported_chart_codes() -> list:
    """Get list of all supported chart codes."""
    return list(MINI_INTERPRETER_CHART_CODES.keys())

def get_chart_description(chart_code: str) -> Optional[str]:
    """Get description for given chart code."""
    return CHART_DESCRIPTIONS.get(chart_code)

def create_interpreter(chart_code: str):
    """
    Factory function to create interpreter instance.
    
    Args:
        chart_code: Chart type code
        
    Returns:
        Interpreter instance or None
    """
    interpreter_class = get_interpreter_class(chart_code)
    if not interpreter_class:
        return None
        
    return interpreter_class()
