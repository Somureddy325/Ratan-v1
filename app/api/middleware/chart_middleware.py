import logging
import json
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Dict, Any, Optional

from ...services.supabase.charts import get_chart_service
from ...services.chart_interpreter.interpreter import get_chart_interpreter_service

logger = logging.getLogger(__name__)

# Global instance for service usage
_chart_service_instance = None

class ChartService:
    """
    Service to handle chart-related operations
    
    This service provides methods to enhance OpenAI instructions with chart context
    and detect astrological queries.
    """
    
    async def dispatch(self, request: Request, call_next):
        """
        Process the request and add chart data to request state if available
        """
        # Check if this is an API request that might need chart data
        if not request.url.path.startswith("/api/"):
            return await call_next(request)
        
        # Get user ID from header if present
        user_id = request.headers.get("x-user-id")
        if not user_id:
            logger.info("No user ID found in request headers")
            return await call_next(request)
        
        logger.info(f"Processing chart data for user {user_id}")
        
        try:
            # Get chart service
            chart_service = get_chart_service()
            
            # Try to get natal chart data
            logger.info(f"Fetching natal chart data for user {user_id}")
            chart_data = await chart_service.get_natal_chart(user_id)
            
            if chart_data:
                logger.info(f"Chart data retrieved successfully for user {user_id}")
                logger.debug(f"Chart data structure: {json.dumps(chart_data, default=str)[:500]}...")
                
                # Get chart interpreter
                chart_interpreter = get_chart_interpreter_service()
                
                # Create chart context
                logger.info(f"Generating chart context for user {user_id}")
                chart_context = await chart_interpreter.create_chart_context(chart_data)
                
                if not chart_context or chart_context == "CHART:ERROR":
                    logger.warning(f"Empty or error chart context generated for user {user_id}, using fallback")
                    # Provide fallback context with basic structure
                    chart_context = "SUN:Unknown/MON:Unknown/ASC:Unknown/FALLBACK:True"
                
                logger.info(f"Chart context generated: {chart_context}")
                
                # Add chart data and context to request state
                request.state.chart_data = chart_data
                request.state.chart_context = chart_context
                
                logger.info(f"Added chart data and context for user {user_id} to request state")
            else:
                logger.warning(f"No chart data found for user {user_id}, using fallback context")
                # Set fallback context
                request.state.chart_data = None
                request.state.chart_context = "SUN:Unknown/MON:Unknown/ASC:Unknown/FALLBACK:True"
        except Exception as e:
            # Log error but don't fail the request
            logger.error(f"Error in ChartMiddleware: {str(e)}")
            # Set fallback context on error
            request.state.chart_data = None
            request.state.chart_context = "SUN:Unknown/MON:Unknown/ASC:Unknown/ERROR:True"
            logger.info("Set fallback chart context due to error")
        
        # Continue processing the request
        return await call_next(request)


    def is_astrological_query(self, query: str) -> bool:
        """
        Detect if a query is related to astrology
        
        Args:
            query: The user's query text
            
        Returns:
            Boolean indicating if this is an astrological query
        """
        query = query.lower()
        astro_keywords = [
            "birth chart", "natal chart", "horoscope", "zodiac", "sign", "ascendant", "rising",
            "sun sign", "moon sign", "planet", "mercury", "venus", "mars", "jupiter", "saturn",
            "uranus", "neptune", "pluto", "house", "aspect", "conjunction", "opposition",
            "trine", "square", "sextile", "transit", "progression", "retrograde", "node",
            "lilith", "chiron", "midheaven", "descendant", "ic", "aries", "taurus", "gemini",
            "cancer", "leo", "virgo", "libra", "scorpio", "sagittarius", "capricorn", "aquarius",
            "pisces", "astrology", "astrological", "future", "prediction", "compatibility"
        ]
        
        # Check if any astrology keyword is in the query
        for keyword in astro_keywords:
            if keyword in query:
                logger.info(f"Detected astrological query with keyword: {keyword}")
                return True
        
        # If no keywords found, it's probably not an astrological query
        return False
    
    def _categorize_query(self, query: str) -> str:
        """
        Categorize an astrological query by type
        
        Args:
            query: The user's query text
            
        Returns:
            Query type (career, relationships, health, finances, spirituality, personality, general)
        """
        query = query.lower()
        
        # Career-related keywords
        career_keywords = ["career", "job", "work", "profession", "business", "success", 
                          "promotion", "employment", "boss", "colleague", "workplace"]
        
        # Relationship-related keywords
        relationship_keywords = ["relationship", "love", "marriage", "partner", "boyfriend", 
                               "girlfriend", "spouse", "dating", "romance", "compatibility",
                               "divorce", "breakup", "ex", "crush", "attraction"]
        
        # Health-related keywords
        health_keywords = ["health", "illness", "disease", "medical", "doctor", "hospital",
                         "surgery", "pain", "wellness", "fitness", "diet", "exercise", "healing"]
        
        # Finance-related keywords
        finance_keywords = ["money", "finance", "financial", "wealth", "investment", "income",
                          "savings", "debt", "loan", "mortgage", "stock", "crypto", "bitcoin",
                          "business", "profit", "loss", "budget", "expense"]
        
        # Spirituality-related keywords
        spirituality_keywords = ["spiritual", "spirituality", "soul", "meditation", "enlightenment",
                               "awakening", "consciousness", "divine", "universe", "karma",
                               "dharma", "purpose", "meaning", "life path"]
        
        # Personality-related keywords
        personality_keywords = ["personality", "character", "trait", "nature", "temperament",
                              "behavior", "attitude", "mindset", "psychology", "self"]
        
        # Check for each category
        for keyword in career_keywords:
            if keyword in query:
                logger.info(f"Categorized query as 'career' based on keyword: {keyword}")
                return "career"
        
        for keyword in relationship_keywords:
            if keyword in query:
                logger.info(f"Categorized query as 'relationships' based on keyword: {keyword}")
                return "relationships"
        
        for keyword in health_keywords:
            if keyword in query:
                logger.info(f"Categorized query as 'health' based on keyword: {keyword}")
                return "health"
        
        for keyword in finance_keywords:
            if keyword in query:
                logger.info(f"Categorized query as 'finances' based on keyword: {keyword}")
                return "finances"
        
        for keyword in spirituality_keywords:
            if keyword in query:
                logger.info(f"Categorized query as 'spirituality' based on keyword: {keyword}")
                return "spirituality"
        
        for keyword in personality_keywords:
            if keyword in query:
                logger.info(f"Categorized query as 'personality' based on keyword: {keyword}")
                return "personality"
        
        # If no specific category is detected, return general
        logger.info("No specific category detected, using 'general'")
        return "general"
    
    async def enhance_openai_instructions(self, user_id: str, original_instructions: str, 
                                        user_message: str, user_name: str = "User") -> str:
        """
        Enhance OpenAI instructions with chart context
        
        Args:
            user_id: The user ID to get chart data for
            original_instructions: Original OpenAI instructions
            user_message: The user's message/query
            user_name: The user's name for personalization
            
        Returns:
            Enhanced instructions with chart context
        """
        try:
            logger.info(f"Enhancing OpenAI instructions for user {user_id}")
            
            # First, determine if this is an astrological query
            if not self.is_astrological_query(user_message):
                logger.info("Not an astrological query, returning original instructions")
                return original_instructions
            
            # Categorize the query
            query_type = self._categorize_query(user_message)
            logger.info(f"Query categorized as: {query_type}")
            
            # Get chart service
            chart_service = get_chart_service()
            
            # Try to get natal chart data
            logger.info(f"Fetching natal chart data for user {user_id}")
            chart_data = await chart_service.get_natal_chart(user_id)
            
            if not chart_data:
                logger.warning(f"No chart data found for user {user_id}, using fallback context")
                # Create fallback context
                chart_context = f"CHART:SUN:Unknown/MON:Unknown/ASC:Unknown/QUERY:{query_type}"
            else:
                # Get chart interpreter
                chart_interpreter = get_chart_interpreter_service()
                
                # Create focused chart context based on query type
                logger.info(f"Generating focused chart context for query type: {query_type}")
                # Use the correct method name with underscore
                chart_context = chart_interpreter._create_focused_context(chart_data, query_type, token_limit=100)
                
                if not chart_context or chart_context == "CHART:ERROR":
                    logger.warning("Failed to generate focused context, using fallback")
                    chart_context = f"CHART:SUN:Unknown/MON:Unknown/ASC:Unknown/QUERY:{query_type}"
            
            logger.info(f"Generated chart context: {chart_context}")
            
            # Create ultra-minimal instructions with chart context
            # Avoid adding redundant CHART: prefix if it's already in the context
            if not chart_context.startswith("CHART:"):
                chart_context = f"CHART:{chart_context}"
                
            # Clean the user message - extract only the actual query if it contains chart context
            cleaned_message = user_message
            if "CHART:" in user_message and "\nQ:" in user_message:
                # Extract only the actual query part after Q:
                try:
                    cleaned_message = user_message.split("\nQ:", 1)[1].split("\nINSTRUCTIONS:", 1)[0]
                    logger.info(f"Extracted clean user query: {cleaned_message}")
                except Exception as e:
                    logger.warning(f"Failed to extract clean user query: {str(e)}")
            
            instructions = f"{chart_context}\nQ:{cleaned_message}\nINSTRUCTIONS: Reply in 1-2 lines, using only keywords or short phrases. DO NOT explain or elaborate. Example: 'CAP Sun = ambitious, AQU Moon = innovative, CAN Rising = caring'."
            
            logger.info(f"Enhanced instructions created with length: {len(instructions)}")
            return instructions
            
        except Exception as e:
            logger.error(f"Error enhancing OpenAI instructions: {str(e)}")
            # Return original instructions if there's an error
            return original_instructions


def get_chart_middleware():
    """
    Get the chart service instance
    """
    global _chart_service_instance
    if _chart_service_instance is None:
        _chart_service_instance = ChartService()
    return _chart_service_instance


class ChartMiddleware(BaseHTTPMiddleware):
    """
    Middleware to handle chart-related operations for requests
    
    This middleware adds chart data to the request state if a user ID is present,
    allowing endpoints to access chart data without having to fetch it repeatedly.
    """
    
    def __init__(self, app):
        super().__init__(app)
        self.chart_service = ChartService()
    
    async def dispatch(self, request: Request, call_next):
        """
        Process the request and add chart data to request state if available
        """
        # Check if this is an API request that might need chart data
        if not request.url.path.startswith("/api/"):
            return await call_next(request)
        
        # Get user ID from header if present
        user_id = request.headers.get("x-user-id")
        if not user_id:
            logger.info("No user ID found in request headers")
            return await call_next(request)
        
        logger.info(f"Processing chart data for user {user_id}")
        
        try:
            # Get chart service
            chart_service = get_chart_service()
            
            # Try to get natal chart data
            logger.info(f"Fetching natal chart data for user {user_id}")
            chart_data = await chart_service.get_natal_chart(user_id)
            
            if chart_data:
                logger.info(f"Chart data retrieved successfully for user {user_id}")
                logger.debug(f"Chart data structure: {json.dumps(chart_data, default=str)[:500]}...")
                
                # Get chart interpreter
                chart_interpreter = get_chart_interpreter_service()
                
                # Create chart context
                logger.info(f"Generating chart context for user {user_id}")
                chart_context = await chart_interpreter.create_chart_context(chart_data)
                
                if not chart_context or chart_context == "CHART:ERROR":
                    logger.warning(f"Empty or error chart context generated for user {user_id}, using fallback")
                    # Provide fallback context with basic structure
                    chart_context = "SUN:Unknown/MON:Unknown/ASC:Unknown/FALLBACK:True"
                
                logger.info(f"Chart context generated: {chart_context}")
                
                # Add chart data and context to request state
                request.state.chart_data = chart_data
                request.state.chart_context = chart_context
                
                logger.info(f"Added chart data and context for user {user_id} to request state")
            else:
                logger.warning(f"No chart data found for user {user_id}, using fallback context")
                # Set fallback context
                request.state.chart_data = None
                request.state.chart_context = "SUN:Unknown/MON:Unknown/ASC:Unknown/FALLBACK:True"
        except Exception as e:
            # Log error but don't fail the request
            logger.error(f"Error in ChartMiddleware: {str(e)}")
            # Set fallback context on error
            request.state.chart_data = None
            request.state.chart_context = "SUN:Unknown/MON:Unknown/ASC:Unknown/ERROR:True"
            logger.info("Set fallback chart context due to error")
        
        # Continue processing the request
        return await call_next(request)
