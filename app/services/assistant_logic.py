"""
Unified assistant logic for both REST API and WebSocket flows.
Handles chart fetching, intent detection, chart context, and robust astrological response.
"""

import logging
from app.services.chart_orchestrator import get_or_generate_natal_chart, get_or_generate_transit_chart
from app.services.chart_interpreter.natal import NatalChartInterpreter
from app.services.chart_interpreter.transit import TransitChartInterpreter

# Import or define these utility functions as in routes/assistant.py
# (You may want to move them here for true centralization)
def is_astrological_query(msg: str) -> bool:
    import re
    msg = msg.lower()
    msg = re.sub(r"[^\w\s]", "", msg)
    astro_keywords = [
        "astro", "astrology", "astrological", "planet", "planets", "zodiac", "sign", "signs", "natal", "transit", "birth chart", "chart", "charts", "horoscope", "kundli", "vedic", "jyotish",
        "aries", "taurus", "gemini", "cancer", "leo", "virgo", "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces",
        "sun", "moon", "ascendant", "rising", "house", "houses", "aspect", "aspects", "retrograde", "direct", "conjunction", "opposition", "trine", "square", "sextile",
        "career", "job", "profession", "work", "success", "achievement", "love", "relationship", "relationships", "marriage", "partner", "romance", "health", "wellness", "illness", "disease", "finance", "money", "wealth", "income", "salary", "spiritual", "faith", "soul", "karma", "personality", "character", "nature", "self",
        "my day", "this week", "this month", "this year", "my sign", "my chart", "my horoscope"
    ]
    return any(kw in msg for kw in astro_keywords)

def is_direct_zodiac_question(msg: str) -> bool:
    direct_patterns = [
        "what is my zodiac sign",
        "what's my zodiac sign",
        "what is my sun sign",
        "what's my sun sign",
        "my zodiac sign",
        "my sun sign",
        "which zodiac sign am i",
        "which sun sign am i"
    ]
    msg = msg.lower()
    return any(p in msg for p in direct_patterns)

def select_chart_type(message: str) -> str:
    msg = message.lower()
    if any(word in msg for word in ["today", "now", "transit", "current", "daily", "salary", "payroll", "prediction", "forecast"]):
        return "transit"
    if any(word in msg for word in ["birth", "personality", "character", "nature", "natal"]):
        return "natal"
    if any(q in msg for q in ["how will be my day", "today", "this week", "this month"]):
        return "transit"
    return "natal"

def extract_sun_sign(chart_data):
    # chart_data is normalized, expects a list of planets with 'name' and 'sign'
    planets = chart_data.get("planets", [])
    for p in planets:
        if p.get("name", "").lower() == "sun":
            return p.get("sign", "Unknown")
    return "Unknown"

def detect_query_type(msg: str) -> str:
    msg = msg.lower()
    if any(w in msg for w in ["career", "job", "profession", "work", "success", "achievement"]):
        return "career"
    if any(w in msg for w in ["love", "relationship", "marriage", "partner", "romance"]):
        return "relationships"
    if any(w in msg for w in ["health", "wellness", "illness", "disease"]):
        return "health"
    if any(w in msg for w in ["finance", "money", "wealth", "income", "salary"]):
        return "finances"
    if any(w in msg for w in ["spiritual", "faith", "soul", "karma"]):
        return "spirituality"
    if any(w in msg for w in ["personality", "character", "nature", "self"]):
        return "personality"
    return "general"

async def get_unified_assistant_response(user_id: str, message: str, thread_id: str = None, assistant_service=None):
    """
    Unified entry point for both REST and WebSocket flows.
    Handles chart fetching, intent detection, and robust chart-based response.
    """
    chart_type = select_chart_type(message)
    chart_data = None
    interpreter = None
    if chart_type == "transit":
        chart_data = await get_or_generate_transit_chart(user_id)
        if not chart_data:
            return {"response": "Transit chart not found. Please check your birth details."}
        interpreter = TransitChartInterpreter(chart_data)
    else:
        chart_data = await get_or_generate_natal_chart(user_id)
        if not chart_data:
            return {"response": "Natal chart not found. Please check your birth details."}
        interpreter = NatalChartInterpreter(chart_data)

    # Direct zodiac sign question
    if is_direct_zodiac_question(message):
        sun_sign = extract_sun_sign(chart_data)
        return {"response": f"Your zodiac sign (Sun sign) is {sun_sign}."}

    # Astrological query
    if is_astrological_query(message):
        query_type = detect_query_type(message)
        # Use interpreter for direct chart-based answer if possible
        if hasattr(interpreter, 'interpret'):
            try:
                answer = interpreter.interpret()
                if answer:
                    return {"response": answer}
            except Exception as e:
                logging.getLogger(__name__).error(f"Interpreter error: {str(e)}")

    # Fallback: generic chart-based traits
    if hasattr(interpreter, 'interpret_general_traits'):
        generic = interpreter.interpret_general_traits()
        if generic:
            return {"response": generic}

    # Final fallback: LLM with chart context (if assistant_service provided)
    if assistant_service and thread_id:
        from app.services.chart_interpreter.interpreter import ChartInterpreterService
        chart_interpreter = ChartInterpreterService()
        chart_context = await chart_interpreter.create_chart_context(chart_data)
        assistant_service.add_message(thread_id, message, chart_context=chart_context)
        response = await assistant_service.run_conversation(thread_id, user_id=user_id)
        return {"response": response.get("response", "No response from assistant.")}

    return {"response": "I'm sorry, I couldn't process your request."}
