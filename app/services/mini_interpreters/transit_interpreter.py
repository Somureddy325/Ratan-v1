"""
Transit Chart Interpreter using Mini LLM
- Supported chart code: "TRANSIT"
- Source: Current planetary positions vs natal chart
- Expected structure: { current_positions: [...], natal_positions: [...], transits: {...} }

The Transit chart analyzes current planetary movements relative to the natal chart,
revealing timing-based influences and predictive insights.
"""
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from .base import BaseMiniInterpreter
from .prompt_builder import build_transit_prompt, build_system_prompt
from .llm_client import call_gpt4o_mini
from .utils import validate_chart_structure, generate_cache_key

logger = logging.getLogger(__name__)

class TransitMiniInterpreter(BaseMiniInterpreter):
    """
    Transit chart interpreter using GPT-4o mini.
    
    The Transit chart compares current planetary positions with natal chart and reveals:
    - Current planetary influences and timing
    - Favorable and challenging periods
    - Career, relationship, and life timing insights
    - Short-term and long-term transit effects
    - Retrograde and direct motion impacts
    
    This interpreter provides AI-powered analysis of transit patterns using
    GPT-4o mini with specialized prompts for timing and predictive insights.
    """
    
    async def interpret(self, user_id: str, assistant_id: Optional[str] = None, chart_type: str = "TRANSIT") -> str:
        """
        Generate comprehensive Transit chart interpretation using GPT-4o mini.
        
        The interpretation covers:
        - Current major transit influences
        - Timing for important life decisions
        - Favorable periods for career and relationships
        - Challenges and opportunities ahead
        - Planetary retrograde and direct motion effects
        
        Returns:
            String interpretation of the Transit chart focused on timing,
            current influences, and predictive insights.
            Returns a graceful message if chart data is unavailable.
            
        Raises:
            RuntimeError: Only for critical system failures
        """
        try:
            logger.info(f"Starting Transit interpretation for user {user_id}")
            
            # Step 1: Check cache first
            cache_key = generate_cache_key(user_id, chart_type.lower())
            cached_result = await self._get_cached_interpretation(user_id, cache_key)
            if cached_result:
                logger.info(f"Returning cached Transit interpretation for user {user_id}")
                return cached_result
            
            # Step 2: Get Transit chart data
            chart_data = await self._get_transit_chart_data(user_id)
            
            # Step 3: Handle empty chart data gracefully
            if not chart_data:
                logger.warning(f"No Transit chart data available for user {user_id}")
                return self._get_no_data_response(user_id)
            
            # Step 4: Validate Transit chart structure
            if not self._validate_transit_structure(chart_data):
                logger.warning(f"Invalid Transit chart structure for user {user_id}")
                return self._get_invalid_data_response(user_id)
            
            # Step 5: Build Transit-specific prompt
            prompt = build_transit_prompt(chart_data)
            system_prompt = build_system_prompt()
            
            # Step 6: Get assistant assignment for this user (optional)
            assigned_assistant_id = assistant_id  # Use input param as initial value
            if assigned_assistant_id is None:
                try:
                    from app.services.openai.user_session_router import get_user_session_router
                    router = await get_user_session_router()
                    assignment = await router.assign_user(user_id)
                    if assignment:
                        assigned_assistant_id, _ = assignment  # Assign to new local variable
                        logger.info(f"Assigned assistant {assigned_assistant_id} for user {user_id}")
                    else:
                        logger.warning(f"No assistant available for user {user_id}")
                except (ImportError, AttributeError, Exception) as e:  # Combine common exceptions
                    logger.warning(f"Assistant assignment failed for user {user_id}: {str(e)}")
            
            # Step 7: Call GPT-4o mini with token tracking
            logger.info(f"Calling GPT-4o mini for Transit interpretation (user: {user_id})")
            interpretation = await call_gpt4o_mini(
                prompt=prompt,
                system_prompt=system_prompt,
                user_id=user_id,
                assistant_id=assigned_assistant_id,  # Use local variable instead of mutated parameter
                chart_type=chart_type
            )
            
            # Step 8: Add current date context to interpretation (for internal use only)
            current_date = datetime.now().strftime("%B %d, %Y")  # e.g., "August 04, 2025"
            current_weekday = datetime.now().strftime("%A")      # e.g., "Sunday"
            
            # Prepend current date information to the interpretation (internal context only)
            date_enhanced_interpretation = f"""[INTERNAL DATE CONTEXT: {current_weekday}, {current_date} - Use for calculations but don't mention specific dates to users]

{interpretation}

*Note: When discussing timing, use general terms like "this month", "currently", "these days", "in the coming weeks" instead of specific dates.*"""
            
            # Step 9: Cache the result (cache the date-enhanced version)
            await self._cache_transit_interpretation(user_id, cache_key, date_enhanced_interpretation, chart_data)
            
            logger.info(f"Generated Transit interpretation with current date context for user {user_id} (length: {len(date_enhanced_interpretation)})")
            return date_enhanced_interpretation
            
        except Exception as e:
            logger.error(f"Error generating Transit interpretation for user {user_id}: {str(e)}")
            # Return graceful error message instead of raising
            return f"I apologize, but I'm currently unable to generate your Transit chart interpretation. This could be due to missing birth data or a temporary system issue. Please ensure your birth details are complete and try again later."
    
    def _get_no_data_response(self, user_id: str = None) -> str:
        """
        Return a graceful response when no Transit chart data is available.
        
        Returns:
            Informative message about missing Transit chart data
        """
        return """I apologize, but I don't currently have access to your Transit chart data. 

The Transit chart is crucial for understanding current planetary influences and timing patterns. To generate this interpretation, I need:

1. **Complete birth details**: Date, time, and location of birth for natal chart
2. **Current date and time**: For accurate current planetary positions
3. **Valid birth location**: City/coordinates for precise calculations

Please ensure your birth information is complete and accurate, then try requesting your Transit interpretation again. If you continue to experience issues, please contact support."""

    def _get_invalid_data_response(self, user_id: str = None) -> str:
        """
        Return a graceful response when Transit chart data structure is invalid.
        
        Returns:
            Informative message about data quality issues
        """
        return """I apologize, but there appears to be an issue with your Transit chart data structure. 

This could be due to:
- Incomplete current planetary position calculations
- Missing natal chart comparison data
- System synchronization issues

The Transit chart requires both natal positions and current planetary positions for accurate interpretation. Please try again in a few moments, or contact support if the issue persists."""
    
    def _validate_transit_structure(self, chart_data: Dict[str, Any]) -> bool:
        """
        Validate Transit chart specific structure.
        
        Expected AstroEngine Transit structure:
        {
            "birth_details": {...},
            "natal_ascendant": {"sign": "...", "degrees": "...", ...},
            "transit_positions": {
                "Sun": {"sign": "...", "degrees": "...", "house": ...},
                ...
            },
            "transit_time": "2025-07-18 01:30:56 UTC",
            "user_name": "...",
            "notes": {...}
        }
        """
        try:
            # Check if chart_data is valid
            if not chart_data or not isinstance(chart_data, dict):
                logger.warning("Chart data is None or not a dictionary")
                return False
            
            # Check for transit positions (main data)
            transit_positions = chart_data.get("transit_positions", {})
            if not isinstance(transit_positions, dict):
                logger.warning("Missing or invalid transit_positions")
                return False
            
            if len(transit_positions) < 7:
                logger.warning(f"Insufficient transit positions for analysis. Found: {len(transit_positions)}")
                return False
            
            # Check for core planets in transit positions
            core_planets = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
            available_transits = list(transit_positions.keys())
            core_present = [p for p in core_planets if p in available_transits]
            
            if len(core_present) < 7:
                logger.warning(f"Missing core planets in transit positions. Present: {core_present}")
                return False
            
            # Validate transit planetary data structure
            for planet_name, planet_data in transit_positions.items():
                if not isinstance(planet_data, dict):
                    logger.warning(f"Invalid transit position data structure for {planet_name}")
                    return False
                
                if not planet_data.get("sign"):
                    logger.warning(f"Missing sign for transit {planet_name} position")
                    return False
            
            # Check for natal ascendant (basic natal reference)
            natal_ascendant = chart_data.get("natal_ascendant", {})
            if not isinstance(natal_ascendant, dict) or not natal_ascendant.get("sign"):
                logger.warning("Missing or invalid natal_ascendant data")
                return False
            
            # Check for transit time
            transit_time = chart_data.get("transit_time")
            if not transit_time:
                logger.warning("Missing transit_time")
                return False
            
            logger.info(f"Transit chart validation passed: {len(transit_positions)} transit positions available")
            return True
            
        except Exception as e:
            logger.error(f"Error validating Transit structure: {str(e)}")
            return False
    
    async def _get_transit_chart_data(self, user_id: str) -> Dict[str, Any]:
        """
        Get Transit chart data following the cache → DB → AstroEngine pattern.
        Returns empty dict if chart cannot be obtained (graceful degradation).
        
        Returns:
            Dictionary containing Transit chart data or empty dict if unavailable
            
        Raises:
            RuntimeError: Only for critical system errors
        """
        try:
                        # Step 1: Check Redis cache for existing Transit chart
            logger.info(f"Checking cache for Transit chart (user: {user_id})")
            try:
                from app.services.cache.redis_service import chart_cache
                cached_chart = await chart_cache.get_chart(user_id, "transit")
                if cached_chart and self._validate_transit_structure(cached_chart):
                    logger.info(f"Retrieved Transit chart from cache for user {user_id}")
                    return cached_chart
            except Exception as e:
                logger.warning(f"Cache access failed for Transit chart: {str(e)}")
            
            # Step 2: Check database for existing Transit chart
            logger.info(f"Checking database for Transit chart (user: {user_id})")
            try:
                # TODO: Implement TransitDb class in supabase/transit.py when Transit chart storage is available
                # from app.services.supabase.transit import TransitService
                # transit_service = TransitService()
                # db_chart = await transit_service.get_current_transits(user_id)
                # if db_chart and self._validate_transit_structure(db_chart):
                #     logger.info(f"Retrieved Transit chart from database for user {user_id}")
                #     # Try to cache the DB chart for future use
                #     try:
                #         from app.services.cache.redis_service import chart_cache
                #         await chart_cache.set_chart(user_id, "transit", db_chart)
                #     except Exception:
                #         pass  # Cache failure shouldn't break the flow
                #     return db_chart
                logger.info("Transit chart database storage not yet implemented - skipping DB lookup")
            except Exception as e:
                logger.warning(f"Database access failed for Transit chart: {str(e)}")
            
            # Step 3: Generate new Transit chart from user birth data and current time
            logger.info(f"Generating new Transit chart for user {user_id}")
            try:
                birth_data = await self._get_birth_data_from_user_profile(user_id)
                self._validate_birth_data(birth_data)
                
                # Generate Transit chart using AstroEngine
                from app.services.astro_engine.client import AstroEngineClient
                from datetime import datetime
                
                astro_client = AstroEngineClient()
                # Use current date for transit analysis
                current_date = datetime.now().strftime("%Y-%m-%d")
                chart_data = await astro_client.generate_transit_chart(birth_data, current_date)
                
                # Validate generated chart structure
                if not self._validate_transit_structure(chart_data):
                    logger.error("Generated Transit chart has invalid structure")
                    return {}
                
                # Cache the generated chart for immediate future use (short TTL for transits)
                try:
                    from app.services.cache.redis_service import chart_cache
                    await chart_cache.set_chart(user_id, "transit", chart_data, ttl=3600)  # 1 hour TTL
                except Exception:
                    pass  # Cache failure shouldn't break the flow
                
                logger.info(f"Generated and cached new Transit chart for user {user_id}")
                return chart_data
                
            except Exception as e:
                logger.error(f"Failed to generate Transit chart: {str(e)}")
                return {}
            
        except Exception as e:
            logger.error(f"Critical error in Transit chart data retrieval for user {user_id}: {str(e)}")
            # Return empty dict for graceful degradation
            return {}

    def _validate_birth_data(self, birth_data: Dict[str, Any]) -> None:
        """
        Validate birth data has all required fields for AstroEngine chart generation.
        
        Args:
            birth_data: Birth data dictionary to validate
            
        Raises:
            ValueError: If required fields are missing or invalid
        """
        # Required fields for AstroEngine API
        required_fields = ["user_name", "birth_date", "birth_time", "latitude", "longitude", "timezone_offset"]
        
        for field in required_fields:
            if birth_data.get(field) is None:
                raise ValueError(f"Missing required birth data field: {field}")
        
        # Validate coordinate ranges
        lat = birth_data.get("latitude")
        lng = birth_data.get("longitude")
        
        try:
            lat = float(lat)
            lng = float(lng)
        except (ValueError, TypeError):
            raise ValueError("Latitude and longitude must be valid numbers")
            
        if not (-90 <= lat <= 90):
            raise ValueError(f"Invalid latitude: {lat}. Must be between -90 and 90")
        if not (-180 <= lng <= 180):
            raise ValueError(f"Invalid longitude: {lng}. Must be between -180 and 180")
        
        # Validate timezone_offset
        try:
            tz_offset = float(birth_data.get("timezone_offset"))
            
            # Handle timezone stored as minutes (e.g., 330 for India +5:30) vs hours
            # AstroEngine typically expects timezone in hours, but database may store in minutes
            if tz_offset > 24 or tz_offset < -24:
                # Likely stored as minutes, convert to hours for validation
                tz_offset_hours = tz_offset / 60
                if not (-12 <= tz_offset_hours <= 14):
                    raise ValueError(f"Invalid timezone_offset: {tz_offset} minutes ({tz_offset_hours:.2f} hours). Must be between -12 and 14 hours")
            else:
                # Already in hours format
                if not (-12 <= tz_offset <= 14):
                    raise ValueError(f"Invalid timezone_offset: {tz_offset} hours. Must be between -12 and 14 hours")
                    
        except (ValueError, TypeError):
            raise ValueError("timezone_offset must be a valid number")
        
        logger.info("Birth data validation passed for AstroEngine format")

    async def _get_birth_data_from_user_profile(self, user_id: str) -> Dict[str, Any]:
        """
        Get birth data from user profile in Supabase using the exact same mapping
        as used in bootstrap.py for consistency and reliability.
        
        Returns:
            Dictionary containing birth data formatted for AstroEngine
            
        Raises:
            ValueError: If user profile not found or incomplete
            RuntimeError: If database access fails
        """
        try:
            from app.services.main_astro_server.client import get_main_astro_server_client
            
            # Fetch user birth data from Main Astro Server
            main_astro_client = get_main_astro_server_client()
            user_profile_data = await main_astro_client.get_user_profile(user_id)
            
            if not user_profile_data:
                raise ValueError(f"No user profile found for user {user_id} from Main Astro Server.")
            
            # Use EXACTLY the same mapping as bootstrap.py for consistency
            chart_input = {
                "user_name": user_profile_data.get("full_name"),
                "birth_date": user_profile_data.get("date_of_birth"),
                "birth_time": user_profile_data.get("time_of_birth"),
                "latitude": str(user_profile_data["latitude"]) if user_profile_data.get("latitude") is not None else None,
                "longitude": str(user_profile_data["longitude"]) if user_profile_data.get("longitude") is not None else None,
                "timezone_offset": float(user_profile_data["timezone_offset"]) if user_profile_data.get("timezone_offset") is not None else None
            }
            
            # Validate required fields as done in bootstrap.py
            required = [k for k in ["user_name", "birth_date", "birth_time", "latitude", "longitude", "timezone_offset"] if not chart_input.get(k)]
            if required:
                raise ValueError(f"Missing required fields: {', '.join(required)}")
            
            logger.info(f"Retrieved and formatted birth data for user {user_id} using bootstrap.py mapping")
            return chart_input
            
        except ValueError:
            raise  # Re-raise validation errors
        except Exception as e:
            logger.error(f"Error getting birth data for user {user_id}: {str(e)}")
            raise RuntimeError(f"Failed to get birth data: {str(e)}")

    async def _get_cached_interpretation(self, user_id: str, cache_key: str) -> Optional[str]:
        """
        Get cached Transit interpretation if available.
        
        Args:
            cache_key: Cache key for the interpretation
            
        Returns:
            Cached interpretation string or None
        """
        try:
            from app.services.cache.redis_service import chart_cache
            
            # Check cache for existing transit interpretation
            cached_data = await chart_cache.get_chart(user_id, "transit_interpreted")
            if cached_data and "interpretation" in cached_data:
                logger.info(f"Retrieved cached Transit interpretation for user {user_id}")
                return cached_data["interpretation"]
            
            logger.info(f"Cache miss for Transit interpretation (user: {user_id})")
            return None
            
        except Exception as e:
            logger.warning(f"Error getting cached Transit interpretation: {str(e)}")
            return None
    
    async def _cache_transit_interpretation(self, user_id: str, cache_key: str, interpretation: str, chart_data: Dict[str, Any]) -> None:
        """
        Cache the Transit interpretation with source chart data.
        
        Args:
            cache_key: Cache key for storing the interpretation
            interpretation: The interpretation to cache
            chart_data: Source chart data
        """
        try:
            from app.services.cache.redis_service import chart_cache
            from datetime import datetime
            from app.core.config import settings
            
            # Implement actual caching with short TTL for transits
            cache_data = {
                "interpretation": interpretation,
                "source_chart": chart_data,
                "generated_at": datetime.now().isoformat()  # Proper ISO 8601 format
            }
            
            # Use shorter TTL for time-sensitive transit data (1 hour)
            ttl_for_interpretation = getattr(settings, "CACHE_TTL_TRANSIT", 3600)  # Default to 1 hour
            
            await chart_cache.set_chart(user_id, "transit_interpreted", cache_data, ttl=ttl_for_interpretation)
            logger.info(f"Cached Transit interpretation for user {user_id} (length: {len(interpretation)}) with TTL {ttl_for_interpretation}s")
            
        except Exception as e:
            logger.warning(f"Error caching Transit interpretation: {str(e)}")
            # Don't raise - caching failure shouldn't break the interpretation