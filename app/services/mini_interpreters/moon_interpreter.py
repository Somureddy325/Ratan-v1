"""
Moon Chart Interpreter using Mini LLM
- Supported chart code: "MOON"
- Source: Moon chart engine
- Expected structure: { planets: [...], houses: [...], ascendant: {...} }

The Moon chart is calculated with Moon as the 1st house instead of the rising sign,
revealing lunar-based themes and emotional patterns.
"""
import logging
from typing import Dict, Any, Optional
from .base import BaseMiniInterpreter
from .prompt_builder import build_moon_prompt, build_system_prompt
from .llm_client import call_gpt4o_mini
from .utils import validate_chart_structure, generate_cache_key

logger = logging.getLogger(__name__)

class MoonMiniInterpreter(BaseMiniInterpreter):
    """
    Moon chart interpreter using GPT-4o mini.
    
    The Moon chart places the Moon as the 1st house (ascendant) and reveals:
    - Emotional nature and mental patterns
    - Subconscious drives and instinctive responses
    - Maternal influences and family dynamics
    - Intuitive capabilities and psychic sensitivity
    - Comfort zones and emotional security needs
    
    This interpreter provides AI-powered analysis of the Moon chart using
    GPT-4o mini with specialized prompts for lunar and emotional insights.
    """
    
    async def interpret(self, user_id: str, assistant_id: Optional[str] = None, chart_type: str = "MOON") -> str:
        """
        Generate comprehensive Moon chart interpretation using GPT-4o mini.
        
        The interpretation covers:
        - Emotional nature and instinctive responses
        - Mental patterns and subconscious drives
        - Maternal influences and family connections
        - Intuitive abilities and psychic sensitivity
        - Comfort zones and emotional security patterns
        
        Returns:
            String interpretation of the Moon chart focused on emotional,
            mental, and intuitive patterns.
            Returns a graceful message if chart data is unavailable.
            
        Raises:
            RuntimeError: Only for critical system failures
        """
        try:
            logger.info(f"Starting Moon chart interpretation for user {user_id}")
            
            # Step 1: Check cache first
            cache_key = generate_cache_key(user_id, chart_type.lower())
            cached_result = await self._get_cached_interpretation(user_id, cache_key)
            if cached_result:
                logger.info(f"Returning cached Moon interpretation for user {user_id}")
                return cached_result
            
            # Step 2: Get Moon chart data
            chart_data = await self._get_moon_chart_data(user_id)
            
            # Step 3: Handle empty chart data gracefully
            if not chart_data:
                logger.warning(f"No Moon chart data available for user {user_id}")
                return self._get_no_data_response(user_id)
            
            # Step 4: Validate Moon chart structure
            if not self._validate_moon_structure(chart_data):
                logger.warning(f"Invalid Moon chart structure for user {user_id}")
                return self._get_invalid_data_response(user_id)
            
            # Step 5: Build Moon-specific prompt
            prompt = build_moon_prompt(chart_data)
            system_prompt = build_system_prompt()
            
            # Step 6: Get assistant assignment for this user (optional)
            if assistant_id is None:
                try:
                    from app.services.openai.user_session_router import get_user_session_router
                    router = get_user_session_router()
                    assignment = router.assign_user(user_id)
                    if assignment:
                        assistant_id, _ = assignment
                        logger.info(f"Assigned assistant {assistant_id} for user {user_id}")
                    else:
                        logger.warning(f"No assistant available for user {user_id}")
                except ImportError as e:
                    logger.warning(f"UserSessionRouter not available: {str(e)}")
                except AttributeError as e:
                    logger.warning(f"Assistant registry configuration missing: {str(e)}")
                except Exception as e:
                    logger.warning(f"Assistant assignment failed for user {user_id}: {str(e)}")
            
            # Step 7: Call GPT-4o mini with token tracking
            logger.info(f"Calling GPT-4o mini for Moon interpretation (user: {user_id})")
            interpretation = await call_gpt4o_mini(
                prompt=prompt,
                system_prompt=system_prompt,
                user_id=user_id,
                assistant_id=assistant_id,
                chart_type=chart_type
            )
            
            # Step 8: Cache the result
            await self._cache_moon_interpretation(user_id, cache_key, interpretation, chart_data)
            
            logger.info(f"Generated Moon interpretation for user {user_id} (length: {len(interpretation)})")
            return interpretation
            
        except Exception as e:
            logger.error(f"Error generating Moon interpretation for user {user_id}: {str(e)}")
            # Return graceful error message instead of raising
            return f"I apologize, but I'm currently unable to generate your Moon chart interpretation. This could be due to missing birth data or a temporary system issue. Please ensure your birth details are complete and try again later."
    
    def _get_no_data_response(self, user_id: str = None) -> str:
        """
        Return a graceful response when no Moon chart data is available.
        
        Returns:
            Informative message about missing Moon chart data
        """
        return """I apologize, but I don't currently have access to your Moon chart data. 

The Moon chart is crucial for understanding emotional nature, mental patterns, and intuitive capabilities. To generate this interpretation, I need:

1. **Complete birth details**: Date, time, and location of birth
2. **Accurate birth time**: Even a few minutes can significantly affect the Moon chart
3. **Valid birth location**: City/coordinates for precise calculations

Please ensure your birth information is complete and accurate, then try requesting your Moon chart interpretation again. If you continue to experience issues, please contact support."""

    def _get_invalid_data_response(self, user_id: str = None) -> str:
        """
        Return a graceful response when Moon chart data structure is invalid.
        
        Returns:
            Informative message about data quality issues
        """
        return """I apologize, but there appears to be an issue with your Moon chart data structure. 

This could be due to:
- Incomplete planetary position calculations
- Missing essential astrological data
- System synchronization issues

The Moon chart requires precise planetary positions and house calculations for accurate interpretation. Please try again in a few moments, or contact support if the issue persists."""
    
    def _validate_moon_structure(self, chart_data: Dict[str, Any]) -> bool:
        """
        Validate Moon-specific chart structure based on actual AstroEngine format.
        
        Expected structure:
        {
            "ascendant": {"sign": "Aries", "degrees": "10° 20' 0.00\"", "house": 1},
            "planetary_positions": {
                "Sun": {"sign": "Leo", "degrees": "15° 30' 0.00\"", "house": 5, "nakshatra": "...", "pada": 2},
                "Moon": {...}, ...
            },
            "houses": {"House 1": {"sign": "Aries", "start_longitude": "..."}, ...}
        }
        
        Args:
            chart_data: Chart data to validate
            
        Returns:
            True if chart structure is valid for Moon interpretation
        """
        try:
            # Check if chart_data is valid
            if not chart_data or not isinstance(chart_data, dict):
                logger.warning("Chart data is None or not a dictionary")
                return False
            
            # For Moon chart, the Moon's position is particularly critical
            planetary_positions = chart_data.get("planetary_positions", {})
            if not isinstance(planetary_positions, dict):
                logger.warning("planetary_positions should be a dictionary, not a list")
                return False
            
            # Check for Moon position (especially critical for Moon chart)
            moon_data = planetary_positions.get("Moon")
            if not moon_data or not isinstance(moon_data, dict):
                logger.warning("Missing or invalid Moon position in Moon chart")
                return False
            
            if not moon_data.get("sign") or not moon_data.get("house"):
                logger.warning("Moon missing sign or house information")
                return False
            
            # Check for sufficient planetary positions (at least 7 core planets)
            core_planets = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
            available_planets = list(planetary_positions.keys())
            core_planets_present = [p for p in core_planets if p in available_planets]
            
            if len(core_planets_present) < 7:
                logger.warning(f"Insufficient core planets for Moon chart analysis. Present: {core_planets_present}")
                return False
            
            # Validate individual planetary data
            for planet_name, planet_data in planetary_positions.items():
                if not isinstance(planet_data, dict):
                    logger.warning(f"Invalid planet data structure for {planet_name}: {planet_data}")
                    return False
                
                # Check required fields for each planet
                if not planet_data.get("sign"):
                    logger.warning(f"Missing sign for planet {planet_name}")
                    return False
                
                if not planet_data.get("house"):
                    logger.warning(f"Missing house for planet {planet_name}")
                    return False
            
            # Check for houses (optional but recommended)
            houses = chart_data.get("houses", {})
            if houses and len(houses) < 12:
                logger.warning(f"Incomplete house data: {len(houses)} houses found")
                # Don't fail validation - houses are optional for Moon interpretation
            
            # For Moon chart, verify Moon is treated as the reference point
            moon_sign = moon_data.get("sign")
            logger.info(f"Moon chart structure validation passed - {len(planetary_positions)} planets, Moon in: {moon_sign}")
            return True
            
        except Exception as e:
            logger.error(f"Error validating Moon chart structure: {str(e)}")
            return False
    
    async def _get_moon_chart_data(self, user_id: str) -> Dict[str, Any]:
        """
        Get Moon chart data following the cache → DB → AstroEngine pattern.
        Returns empty dict if chart cannot be obtained (graceful degradation).
        
        Returns:
            Dictionary containing Moon chart data or empty dict if unavailable
            
        Raises:
            RuntimeError: Only for critical system errors
        """
        try:
                        # Step 1: Check Redis cache for existing Moon chart
            logger.info(f"Checking cache for Moon chart (user: {user_id})")
            try:
                from app.services.cache.redis_service import chart_cache
                cached_chart = await chart_cache.get_chart(user_id, "moon")
                if cached_chart and self._validate_moon_structure(cached_chart):
                    logger.info(f"Retrieved Moon chart from cache for user {user_id}")
                    return cached_chart
            except Exception as e:
                logger.warning(f"Cache access failed for Moon chart: {str(e)}")
            
            # Step 2: Check database for existing Moon chart
            logger.info(f"Checking database for Moon chart (user: {user_id})")
            try:
                # TODO: Implement MoonDb class in derived_charts.py when Moon chart storage is available
                # from app.services.supabase.derived_charts import MoonDb
                # moon_db = MoonDb()
                # db_chart = await moon_db.get_moon_chart(user_id)
                # if db_chart and self._validate_moon_structure(db_chart):
                #     logger.info(f"Retrieved Moon chart from database for user {user_id}")
                #     # Try to cache the DB chart for future use
                #     try:
                #         from app.services.cache.redis_service import chart_cache
                #         await chart_cache.set_chart(user_id, "moon", db_chart)
                #     except Exception:
                #         pass  # Cache failure shouldn't break the flow
                #     return db_chart
                logger.info("Moon chart database storage not yet implemented - skipping DB lookup")
            except Exception as e:
                logger.warning(f"Database access failed for Moon chart: {str(e)}")
            
            # Step 3: Generate new Moon chart from user birth data
            logger.info(f"Generating new Moon chart for user {user_id}")
            try:
                birth_data = await self._get_birth_data_from_user_profile(user_id)
                logger.info(f"Birth data retrieved successfully: {bool(birth_data)}")
                
                self._validate_birth_data(birth_data)
                logger.info("Birth data validation passed")
                
                # Generate Moon chart using AstroEngine
                from app.services.astro_engine.client import AstroEngineClient
                astro_client = AstroEngineClient()
                logger.info("Calling AstroEngine for Moon chart...")
                raw_chart_data = await astro_client.generate_moon_chart(birth_data)
                logger.info(f"AstroEngine response received: {bool(raw_chart_data)}")
                
                # Transform AstroEngine format to expected Moon interpreter format
                logger.info("Transforming chart data...")
                chart_data = self._transform_astro_engine_moon_format(raw_chart_data)
                logger.info(f"Chart data transformed: {bool(chart_data)}")
                
                # Validate generated chart structure
                logger.info("Validating chart structure...")
                if not self._validate_moon_structure(chart_data):
                    logger.error("Generated Moon chart has invalid structure")
                    return {}
                logger.info("Chart structure validation passed")
                
                # Cache the generated chart for immediate future use (but don't store in DB)
                logger.info("Caching chart data...")
                try:
                    from app.services.cache.redis_service import chart_cache
                    await chart_cache.set_chart(user_id, "moon", chart_data)
                    logger.info("Chart cached successfully")
                except Exception as cache_error:
                    logger.warning(f"Cache storage failed: {str(cache_error)}")
                    pass  # Cache failure shouldn't break the flow
                
                logger.info(f"Generated and cached new Moon chart for user {user_id}")
                return chart_data
                
            except Exception as e:
                logger.error(f"Failed to generate Moon chart: {str(e)}")
                return {}
            
        except Exception as e:
            logger.error(f"Critical error in Moon chart data retrieval for user {user_id}: {str(e)}")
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
        Get cached Moon interpretation if available.
        
        Args:
            cache_key: Cache key for the interpretation
            
        Returns:
            Cached interpretation string or None
        """
        try:
            from app.services.cache.redis_service import chart_cache
            
            # Check cache for existing moon interpretation
            cached_data = await chart_cache.get_chart(user_id, "moon_interpreted")
            if cached_data and "interpretation" in cached_data:
                logger.info(f"Retrieved cached Moon interpretation for user {user_id}")
                return cached_data["interpretation"]
            
            logger.info(f"Cache miss for Moon interpretation (user: {user_id})")
            return None
            
        except Exception as e:
            logger.warning(f"Error getting cached Moon interpretation: {str(e)}")
            return None
    
    async def _cache_moon_interpretation(self, user_id: str, cache_key: str, interpretation: str, chart_data: Dict[str, Any]) -> None:
        """
        Cache the Moon interpretation with source chart data.
        
        Args:
            cache_key: Cache key for storing the interpretation
            interpretation: The interpretation to cache
            chart_data: Source chart data
        """
        try:
            from app.services.cache.redis_service import chart_cache
            from datetime import datetime
            from app.core.config import settings
            
            # Implement actual caching
            cache_data = {
                "interpretation": interpretation,
                "source_chart": chart_data,
                "generated_at": datetime.now().isoformat()  # Proper ISO 8601 format
            }
            
            # Use standard TTL for static chart interpretation (7 days)
            ttl_for_interpretation = getattr(settings, "CACHE_TTL_STATIC_CHART", 604800)  # Default to 7 days
            
            await chart_cache.set_chart(user_id, "moon_interpreted", cache_data, ttl=ttl_for_interpretation)
            logger.info(f"Cached Moon interpretation for user {user_id} (length: {len(interpretation)}) with TTL {ttl_for_interpretation}s")
            
            logger.info(f"Cached Moon interpretation for user {user_id} (length: {len(interpretation)})")
            
        except Exception as e:
            logger.warning(f"Error caching Moon interpretation: {str(e)}")
            # Don't raise - caching failure shouldn't break the interpretation
            
            # TODO: Call GPT-4o mini
            # interpretation = await call_gpt4o_mini(prompt, system_prompt)
            
            # TODO: Cache the result
            # await self._cache_moon_interpretation(cache_key, interpretation)
            
            logger.info(f"Moon interpretation requested for user {user_id}")
            return "Moon chart interpretation not yet implemented"
            
        except Exception as e:
            logger.error(f"Error generating Moon interpretation for user {user_id}: {str(e)}")
            raise RuntimeError(f"Failed to generate Moon interpretation: {str(e)}")
    
    def _validate_moon_structure(self, chart_data: Dict[str, Any]) -> bool:
        """Validate Moon chart specific structure."""
        # TODO: Implement Moon chart validation
        # - Check for Moon position as ascendant
        # - Validate planetary positions from Moon
        # - Ensure emotional/mental analysis is possible
        return validate_chart_structure(chart_data)
    
    def _transform_astro_engine_moon_format(self, raw_response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Transform AstroEngine Moon chart response format to expected interpreter format.
        
        AstroEngine returns planetary_positions as a list of objects with 'planet' field,
        but the interpreter expects a dictionary with planet names as keys.
        Also maps chandra_lagna to ascendant for validation compatibility.
        
        Args:
            raw_response: Raw response from AstroEngine Moon chart API
            
        Returns:
            Transformed chart data in expected format
        """
        try:
            if not isinstance(raw_response, dict):
                logger.error(f"Expected dict from AstroEngine, got {type(raw_response)}")
                return {}
                
            # Get planetary positions list
            planetary_positions = raw_response.get('planetary_positions', [])
            
            if not isinstance(planetary_positions, list):
                logger.error(f"Expected list for planetary_positions, got {type(planetary_positions)}")
                return {}
            
            # Transform list to dictionary with planet names as keys
            planets_dict = {}
            for planet_data in planetary_positions:
                if isinstance(planet_data, dict) and 'planet' in planet_data:
                    planet_name = planet_data['planet']
                    # Create a copy without the 'planet' key
                    planet_info = {k: v for k, v in planet_data.items() if k != 'planet'}
                    planets_dict[planet_name] = planet_info
                    
            # Create transformed response
            transformed_data = {
                'planetary_positions': planets_dict,
                'metadata': raw_response.get('metadata', {}),
                'user_name': raw_response.get('user_name', ''),
                'ascendant': raw_response.get('chandra_lagna', {}),  # Map chandra_lagna to ascendant
                'chandra_lagna': raw_response.get('chandra_lagna', {})  # Keep original as well
            }
            
            logger.info(f"Successfully transformed Moon chart data with {len(planets_dict)} planets")
            return transformed_data
            
        except Exception as e:
            logger.error(f"Failed to transform AstroEngine Moon format: {str(e)}")
            return {}
