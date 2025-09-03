"""
D3 (Drekkana) Interpreter using Mini LLM
- Supported chart code: "D3"
- Source: Derived chart engine (3rd divisional)
- Expected structure: { planets: [...], houses: [...], ascendant: {...} }

The D3 (Drekkana) chart is the 3rd divisional chart in Vedic astrology,
revealing siblings, courage, and short journeys.
"""
import logging
from typing import Dict, Any, Optional
from .base import BaseMiniInterpreter
from .prompt_builder import build_d3_prompt, build_system_prompt
from .llm_client import call_gpt4o_mini
from .utils import validate_chart_structure, generate_cache_key

logger = logging.getLogger(__name__)

class D3MiniInterpreter(BaseMiniInterpreter):
    """
    D3 (Drekkana) chart interpreter using GPT-4o mini.
    
    The Drekkana chart is the 3rd divisional chart that reveals:
    - Siblings relationships and dynamics
    - Courage, bravery, and mental strength
    - Short journeys and communication skills
    - Initiative taking and leadership qualities
    - Brother/sister influences and support systems
    
    This interpreter provides AI-powered analysis of the D3 chart using
    GPT-4o mini with specialized prompts for sibling and courage insights.
    """
    
    async def interpret(self, user_id: str, assistant_id: Optional[str] = None, chart_type: str = "D3") -> str:
        """
        Generate comprehensive D3 chart interpretation using GPT-4o mini.
        
        The interpretation covers:
        - Sibling relationships and family dynamics
        - Courage, bravery, and mental fortitude
        - Communication skills and short travels
        - Initiative taking and leadership potential
        - Support systems and collaborative abilities
        
        Returns:
            String interpretation of the D3 chart focused on siblings,
            courage, and communication patterns.
            Returns a graceful message if chart data is unavailable.
            
        Raises:
            RuntimeError: Only for critical system failures
        """
        try:
            logger.info(f"Starting D3 interpretation for user {user_id}")
            
            # Step 1: Check cache first
            cache_key = generate_cache_key(user_id, chart_type.lower())
            cached_result = await self._get_cached_interpretation(user_id, cache_key)
            if cached_result:
                logger.info(f"Returning cached D3 interpretation for user {user_id}")
                return cached_result
            
            # Step 2: Get D3 chart data
            chart_data = await self._get_d3_chart_data(user_id)
            
            # Step 3: Handle empty chart data gracefully
            if not chart_data:
                logger.warning(f"No D3 chart data available for user {user_id}")
                return self._get_no_data_response(user_id)
            
            # Step 4: Validate D3 chart structure
            if not self._validate_d3_structure(chart_data):
                logger.warning(f"Invalid D3 chart structure for user {user_id}")
                return self._get_invalid_data_response(user_id)
            
            # Step 5: Build D3-specific prompt
            prompt = build_d3_prompt(chart_data)
            system_prompt = build_system_prompt()
            
            # Step 6: Get assistant assignment for this user (optional)
            assigned_assistant_id = assistant_id  # Use input param as initial value
            if assigned_assistant_id is None:
                try:
                    from app.services.openai.user_session_router import get_user_session_router
                    router = get_user_session_router()
                    assignment = router.assign_user(user_id)
                    if assignment:
                        assigned_assistant_id, _ = assignment  # Assign to new local variable
                        logger.info(f"Assigned assistant {assigned_assistant_id} for user {user_id}")
                    else:
                        logger.warning(f"No assistant available for user {user_id}")
                except (ImportError, AttributeError, Exception) as e:  # Combine common exceptions
                    logger.warning(f"Assistant assignment failed for user {user_id}: {str(e)}")
            
            # Step 7: Call GPT-4o mini with token tracking
            logger.info(f"Calling GPT-4o mini for D3 interpretation (user: {user_id})")
            interpretation = await call_gpt4o_mini(
                prompt=prompt,
                system_prompt=system_prompt,
                user_id=user_id,
                assistant_id=assigned_assistant_id,  # Use local variable instead of mutated parameter
                chart_type=chart_type
            )
            
            # Step 8: Cache the result
            await self._cache_d3_interpretation(user_id, cache_key, interpretation, chart_data)
            
            logger.info(f"Generated D3 interpretation for user {user_id} (length: {len(interpretation)})")
            return interpretation
            
        except Exception as e:
            logger.error(f"Error generating D3 interpretation for user {user_id}: {str(e)}")
            # Return graceful error message instead of raising
            return f"I apologize, but I'm currently unable to generate your D3 (Drekkana) chart interpretation. This could be due to missing birth data or a temporary system issue. Please ensure your birth details are complete and try again later."
    
    def _get_no_data_response(self, user_id: str = None) -> str:
        """
        Return a graceful response when no D3 chart data is available.
        
        Returns:
            Informative message about missing D3 chart data
        """
        return """I apologize, but I don't currently have access to your D3 (Drekkana) chart data. 

The D3 chart is crucial for understanding sibling relationships, courage levels, and communication patterns. To generate this interpretation, I need:

1. **Complete birth details**: Date, time, and location of birth
2. **Accurate birth time**: Even a few minutes can significantly affect the D3 chart
3. **Valid birth location**: City/coordinates for precise calculations

Please ensure your birth information is complete and accurate, then try requesting your D3 interpretation again. If you continue to experience issues, please contact support."""

    def _get_invalid_data_response(self, user_id: str = None) -> str:
        """
        Return a graceful response when D3 chart data structure is invalid.
        
        Returns:
            Informative message about data quality issues
        """
        return """I apologize, but there appears to be an issue with your D3 (Drekkana) chart data structure. 

This could be due to:
- Incomplete planetary position calculations
- Missing essential astrological data
- System synchronization issues

The D3 chart requires precise planetary positions and house calculations for accurate interpretation. Please try again in a few moments, or contact support if the issue persists."""
    
    def _validate_d3_structure(self, chart_data: Dict[str, Any]) -> bool:
        """
        Validate D3-specific chart structure based on actual AstroEngine format.
        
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
            True if chart structure is valid for D3 interpretation
        """
        try:
            # Check if chart_data is valid
            if not chart_data or not isinstance(chart_data, dict):
                logger.warning("Chart data is None or not a dictionary")
                return False
            
            # Check for ascendant (required)
            ascendant = chart_data.get("ascendant", {})
            if not ascendant or not ascendant.get("sign"):
                logger.warning("Missing D3 ascendant information")
                return False
            
            # Check for planetary_positions (should be a dict, not list)
            planetary_positions = chart_data.get("planetary_positions", {})
            if not isinstance(planetary_positions, dict):
                logger.warning("planetary_positions should be a dictionary, not a list")
                return False
            
            # Check for sufficient planetary positions (at least 7 core planets)
            core_planets = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
            available_planets = list(planetary_positions.keys())
            core_planets_present = [p for p in core_planets if p in available_planets]
            
            if len(core_planets_present) < 7:
                logger.warning(f"Insufficient core planets for D3 analysis. Present: {core_planets_present}")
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
                # Don't fail validation - houses are optional for D3 interpretation
            
            logger.info(f"D3 chart structure validation passed - {len(planetary_positions)} planets, ascendant: {ascendant.get('sign')}")
            return True
            
        except Exception as e:
            logger.error(f"Error validating D3 structure: {str(e)}")
            return False
    
    async def _get_d3_chart_data(self, user_id: str) -> Dict[str, Any]:
        """
        Get D3 chart data following the cache → DB → AstroEngine pattern.
        Returns empty dict if chart cannot be obtained (graceful degradation).
        
        Returns:
            Dictionary containing D3 chart data or empty dict if unavailable
            
        Raises:
            RuntimeError: Only for critical system errors
        """
        try:
                        # Step 1: Check Redis cache for existing D3 chart
            logger.info(f"Checking cache for D3 chart (user: {user_id})")
            try:
                from app.services.cache.redis_service import chart_cache
                cached_chart = await chart_cache.get_chart(user_id, "d3")
                if cached_chart and self._validate_d3_structure(cached_chart):
                    logger.info(f"Retrieved D3 chart from cache for user {user_id}")
                    return cached_chart
            except Exception as e:
                logger.warning(f"Cache access failed for D3 chart: {str(e)}")
            
            # Step 2: Check database for existing D3 chart via Main Astro Server
            logger.info(f"Checking Main Astro Server for D3 chart (user: {user_id})")
            try:
                from app.services.main_astro_server.client import get_main_astro_server_client
                main_astro_client = get_main_astro_server_client()
                db_chart = await main_astro_client.get_chart_data(user_id, "d3")
                if db_chart and self._validate_d3_structure(db_chart):
                    logger.info(f"Retrieved D3 chart from Main Astro Server for user {user_id}")
                    # Try to cache the DB chart for future use
                    try:
                        from app.services.cache.redis_service import chart_cache
                        await chart_cache.set_chart(user_id, "d3", db_chart)
                    except Exception:
                        pass  # Cache failure shouldn't break the flow
                    return db_chart
            except Exception as e:
                logger.warning(f"Main Astro Server access failed for D3 chart: {str(e)}")
            
            # Step 3: Generate new D3 chart from user birth data
            logger.info(f"Generating new D3 chart for user {user_id}")
            try:
                birth_data = await self._get_birth_data_from_user_profile(user_id)
                self._validate_birth_data(birth_data)
                
                # Generate D3 chart using AstroEngine
                from app.services.astro_engine.client import AstroEngineClient
                astro_client = AstroEngineClient()
                raw_chart_data = await astro_client.generate_d3_chart(birth_data)
                
                # Transform AstroEngine format to expected format
                chart_data = self._transform_astro_engine_d3_format(raw_chart_data)
                
                # Validate transformed chart structure
                if not self._validate_d3_structure(chart_data):
                    logger.error("Generated D3 chart has invalid structure after transformation")
                    return {}
                
                # Cache the generated chart for immediate future use (but don't store in DB)
                try:
                    from app.services.cache.redis_service import chart_cache
                    await chart_cache.set_chart(user_id, "d3", chart_data)
                except Exception:
                    pass  # Cache failure shouldn't break the flow
                
                logger.info(f"Generated and cached new D3 chart for user {user_id}")
                return chart_data
                
            except Exception as e:
                logger.error(f"Failed to generate D3 chart: {str(e)}")
                return {}
            
        except Exception as e:
            logger.error(f"Critical error in D3 chart data retrieval for user {user_id}: {str(e)}")
            # Return empty dict for graceful degradation
            return {}

    def _transform_astro_engine_d3_format(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Transform AstroEngine D3 response format to expected D3 interpreter format.
        
        AstroEngine format:
        {
          "ascendant": {"d3_sign": "Pisces", "degrees": 1.20869, "house": 1},
          "planets": {"Sun": {"d3_sign": "Cancer", "degrees": 6.067401, "house": 5}, ...}
        }
        
        Expected format:
        {
          "ascendant": {"sign": "Pisces", "degrees": "1° 20' 52.04\"", "house": 1},
          "planetary_positions": {"Sun": {"sign": "Cancer", "house": 5}, ...}
        }
        
        Args:
            raw_data: Raw AstroEngine response
            
        Returns:
            Transformed data in expected format
        """
        try:
            if not raw_data or not isinstance(raw_data, dict):
                logger.warning("Empty or invalid AstroEngine D3 response")
                return {}
            
            # Transform ascendant
            raw_ascendant = raw_data.get("ascendant", {})
            transformed_ascendant = {}
            if raw_ascendant:
                sign = raw_ascendant.get("d3_sign", "")
                degree = raw_ascendant.get("degrees", 0)
                house = raw_ascendant.get("house", 1)
                nakshatra = raw_ascendant.get("nakshatra", "")
                pada = raw_ascendant.get("pada", 0)
                
                # Convert decimal degree to DMS format
                degrees_dms = self._decimal_to_dms(degree)
                
                transformed_ascendant = {
                    "sign": sign,
                    "degrees": degrees_dms,
                    "house": house,
                    "nakshatra": nakshatra,
                    "pada": pada
                }
            
            # Transform planets
            raw_planets = raw_data.get("planets", {})
            transformed_planets = {}
            
            for planet_name, planet_data in raw_planets.items():
                if not isinstance(planet_data, dict):
                    continue
                
                sign = planet_data.get("d3_sign", "")
                degree = planet_data.get("degrees", 0)
                house = planet_data.get("house", 1)
                nakshatra = planet_data.get("nakshatra", "")
                pada = planet_data.get("pada", 0)
                retrograde_flag = planet_data.get("retrograde", "")
                retrograde = retrograde_flag == "R"
                
                # Convert decimal degree to DMS format
                degrees_dms = self._decimal_to_dms(degree)
                
                transformed_planets[planet_name] = {
                    "sign": sign,
                    "degrees": degrees_dms,
                    "house": house,
                    "nakshatra": nakshatra,
                    "pada": pada,
                    "retrograde": retrograde
                }
            
            # Create the expected structure
            transformed_data = {
                "ascendant": transformed_ascendant,
                "planetary_positions": transformed_planets
            }
            
            logger.info(f"Successfully transformed AstroEngine D3 data: {len(transformed_planets)} planets, ascendant in {transformed_ascendant.get('sign', 'Unknown')}")
            return transformed_data
            
        except Exception as e:
            logger.error(f"Error transforming AstroEngine D3 format: {str(e)}")
            return {}
    
    def _decimal_to_dms(self, decimal_degree: float) -> str:
        """
        Convert decimal degrees to degrees-minutes-seconds format.
        
        Args:
            decimal_degree: Decimal degree value
            
        Returns:
            String in format "25° 30' 15.23\""
        """
        try:
            degrees = int(decimal_degree)
            minutes_float = (decimal_degree - degrees) * 60
            minutes = int(minutes_float)
            seconds = (minutes_float - minutes) * 60
            
            return f"{degrees}° {minutes}' {seconds:.2f}\""
        except Exception:
            return f"{decimal_degree:.2f}°"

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
        Get cached D3 interpretation if available.
        
        Args:
            cache_key: Cache key for the interpretation
            
        Returns:
            Cached interpretation string or None
        """
        try:
            from app.services.cache.redis_service import chart_cache
            # DEBUG: Log the cache key being used for retrieval
            logger.debug(f"DEBUG D3 CACHE GET - cache_key: {cache_key}")
            cached_data = await chart_cache.get_chart(user_id, "d3_interpreted")
            logger.debug(f"DEBUG D3 RETRIEVED CACHE DATA: {cached_data}")
            if cached_data and isinstance(cached_data, dict) and "interpretation" in cached_data:
                logger.info(f"Retrieved cached D3 interpretation for user {user_id}")
                return cached_data["interpretation"]
            
            logger.info(f"No cached D3 interpretation found for user {user_id}")
            return None
            
        except Exception as e:
            logger.warning(f"Error getting cached D3 interpretation: {str(e)}")
            return None
    
    async def _cache_d3_interpretation(self, user_id: str, cache_key: str, interpretation: str, chart_data: Dict[str, Any]) -> None:
        """
        Cache the D3 interpretation with source chart data.
        
        Args:
            cache_key: Cache key for storing the interpretation
            interpretation: The interpretation to cache
            chart_data: Source chart data
        """
        try:
            # Don't cache mock/placeholder data
            if "Leo" in str(chart_data.get("ascendant", {})) and chart_data.get("ascendant", {}).get("degree") == 10.20:
                logger.warning("🛑 REFUSING TO CACHE MOCK DATA - This appears to be placeholder data")
                return
            
            from app.services.cache.redis_service import chart_cache
            from datetime import datetime
            
            cache_data = {
                "interpretation": interpretation,
                "source_chart": chart_data,
                "generated_at": datetime.now().isoformat()
            }
            # DEBUG: Log the cache data being stored
            logger.debug(f"DEBUG D3 CACHE SET - cache_key: {cache_key}")
            logger.debug(f"DEBUG D3 CACHE DATA: {cache_data}")
            await chart_cache.set_chart(user_id, "d3_interpreted", cache_data)
            
            logger.info(f"Cached D3 interpretation for user {user_id} (length: {len(interpretation)})")
            
        except Exception as e:
            logger.warning(f"Error caching D3 interpretation: {str(e)}")
            # Don't raise - caching failure shouldn't break the interpretation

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
        Get cached D3 interpretation if available.
        
        Args:
            cache_key: Cache key for the interpretation
            
        Returns:
            Cached interpretation string or None
        """
        try:
            from app.services.cache.redis_service import chart_cache
            
            # Check cache for existing d3 interpretation
            cached_data = await chart_cache.get_chart(user_id, "d3_interpreted")
            if cached_data and "interpretation" in cached_data:
                logger.info(f"Retrieved cached D3 interpretation for user {user_id}")
                return cached_data["interpretation"]
            
            logger.info(f"Cache miss for D3 interpretation (user: {user_id})")
            return None
            
        except Exception as e:
            logger.warning(f"Error getting cached D3 interpretation: {str(e)}")
            return None
    
    async def _cache_d3_interpretation(self, user_id: str, cache_key: str, interpretation: str, chart_data: Dict[str, Any]) -> None:
        """
        Cache the D3 interpretation with source chart data.
        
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
            
            await chart_cache.set_chart(user_id, "d3_interpreted", cache_data, ttl=ttl_for_interpretation)
            logger.info(f"Cached D3 interpretation for user {user_id} (length: {len(interpretation)}) with TTL {ttl_for_interpretation}s")
            
        except Exception as e:
            logger.warning(f"Error caching D3 interpretation: {str(e)}")
            # Don't raise - caching failure shouldn't break the interpretation
