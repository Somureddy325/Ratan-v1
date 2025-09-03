"""
Bhava Chart Interpreter using Mini LLM
- Supported chart code: "BHAVA"
- Source: Equal house system based on natal chart
- Expected structure: { planets: [...], houses: [...], bhava_positions: {...} }

The Bhava chart uses equal house divisions of 30 degrees each,
revealing house-based strengths and life area analysis.
"""
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from .base import BaseMiniInterpreter
from .prompt_builder import build_bhava_prompt, build_system_prompt
from .llm_client import call_gpt4o_mini
from .utils import validate_chart_structure, generate_cache_key
from ..cache.redis_service import chart_cache

logger = logging.getLogger(__name__)

class BhavaMiniInterpreter(BaseMiniInterpreter):
    """
    Bhava chart interpreter using GPT-4o mini.
    
    The Bhava chart uses equal house divisions of 30 degrees and reveals:
    - House-based planetary strengths and weaknesses
    - Life area analysis through equal house system
    - Balanced house significance assessment
    - Planetary influence in specific life sectors
    - Equal division house calculations
    
    This interpreter provides AI-powered analysis of the Bhava chart using
    GPT-4o mini with specialized prompts for house-based insights.
    """
    
    async def interpret(self, user_id: str, assistant_id: Optional[str] = None, chart_type: str = "BHAVA") -> str:
        """
        Generate comprehensive Bhava chart interpretation using GPT-4o mini.
        
        The interpretation covers:
        - House-based planetary strength analysis
        - Life area priorities through equal house system
        - Balanced assessment of all 12 life sectors
        - Planetary influence in each house division
        - Equal house system benefits and insights
        
        Returns:
            String interpretation of the Bhava chart focused on house-based
            strengths and life area analysis.
            Returns a graceful message if chart data is unavailable.
            
        Raises:
            RuntimeError: Only for critical system failures
        """
        try:
            logger.info(f"Starting Bhava chart interpretation for user {user_id}")
            
            # Step 1: Check cache first
            cache_key = generate_cache_key(user_id, chart_type.lower())
            cached_result = await self._get_cached_interpretation(user_id, cache_key)
            if cached_result:
                logger.info(f"Returning cached Bhava interpretation for user {user_id}")
                return cached_result
            
            # Step 2: Get Bhava chart data
            chart_data = await self._get_bhava_chart_data(user_id)
            
            # Step 3: Handle empty chart data gracefully
            if not chart_data:
                logger.warning(f"No Bhava chart data available for user {user_id}")
                return self._get_no_data_response(user_id)
            
            # Step 4: Validate Bhava chart structure
            if not self._validate_bhava_structure(chart_data):
                logger.warning(f"Invalid Bhava chart structure for user {user_id}")
                return self._get_invalid_data_response(user_id)
            
            # Step 5: Build Bhava-specific prompt
            prompt = build_bhava_prompt(chart_data)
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
            logger.info(f"Calling GPT-4o mini for Bhava interpretation (user: {user_id})")
            interpretation = await call_gpt4o_mini(
                prompt=prompt,
                system_prompt=system_prompt,
                user_id=user_id,
                assistant_id=assigned_assistant_id,  # Use local variable instead of mutated parameter
                chart_type=chart_type
            )
            
            # Step 8: Cache the result
            await self._cache_bhava_interpretation(user_id, cache_key, interpretation, chart_data)
            
            logger.info(f"Generated Bhava interpretation for user {user_id} (length: {len(interpretation)})")
            return interpretation
            
        except Exception as e:
            logger.error(f"Error generating Bhava interpretation for user {user_id}: {str(e)}")
            # Return graceful error message instead of raising
            return f"I apologize, but I'm currently unable to generate your Bhava chart interpretation. This could be due to missing birth data or a temporary system issue. Please ensure your birth details are complete and try again later."
    
    def _get_no_data_response(self, user_id: str = None) -> str:
        """
        Return a graceful response when no Bhava chart data is available.
        
        Returns:
            Informative message about missing Bhava chart data
        """
        return """I apologize, but I don't currently have access to your Bhava chart data. 

The Bhava chart is crucial for understanding house-based planetary strengths and life area analysis. To generate this interpretation, I need:

1. **Complete birth details**: Date, time, and location of birth
2. **Accurate birth time**: Even a few minutes can significantly affect the Bhava chart
3. **Valid birth location**: City/coordinates for precise calculations

Please ensure your birth information is complete and accurate, then try requesting your Bhava chart interpretation again. If you continue to experience issues, please contact support."""

    def _get_invalid_data_response(self, user_id: str = None) -> str:
        """
        Return a graceful response when Bhava chart data structure is invalid.
        
        Returns:
            Informative message about data quality issues
        """
        return """I apologize, but there appears to be an issue with your Bhava chart data structure. 

This could be due to:
- Incomplete planetary position calculations
- Missing essential astrological data
- System synchronization issues

The Bhava chart requires precise planetary positions and equal house calculations for accurate interpretation. Please try again in a few moments, or contact support if the issue persists."""
    
    def _validate_bhava_structure(self, chart_data: Dict[str, Any]) -> bool:
        """
        Validate Bhava-specific chart structure based on actual AstroEngine format.
        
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
            True if chart structure is valid for Bhava interpretation
        """
        try:
            # Check if chart_data is valid
            if not chart_data or not isinstance(chart_data, dict):
                logger.warning("Chart data is None or not a dictionary")
                return False
            
            # Check for ascendant (required for Bhava chart calculations)
            ascendant = chart_data.get("ascendant", {})
            if not ascendant or not ascendant.get("sign"):
                logger.warning("Missing Bhava ascendant information")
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
                logger.warning(f"Insufficient core planets for Bhava analysis. Present: {core_planets_present}")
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
            
            # Check for houses (optional for Bhava chart since planetary house positions are provided)
            houses = chart_data.get("houses", {})
            if houses and len(houses) < 12:
                logger.warning(f"Incomplete house data for Bhava chart: {len(houses)} houses found")
                # Don't fail validation - houses are optional for Bhava when planetary house positions exist
            
            # For Bhava chart, verify equal house divisions are properly calculated via planetary house positions
            logger.info(f"Bhava chart structure validation passed - {len(planetary_positions)} planets, ascendant: {ascendant.get('sign')}")
            return True
            
        except Exception as e:
            logger.error(f"Error validating Bhava structure: {str(e)}")
            return False
    
    async def _get_bhava_chart_data(self, user_id: str) -> Dict[str, Any]:
        """
        Get Bhava chart data following the cache → DB → AstroEngine pattern.
        Returns empty dict if chart cannot be obtained (graceful degradation).
        
        Returns:
            Dictionary containing Bhava chart data or empty dict if unavailable
            
        Raises:
            RuntimeError: Only for critical system errors
        """
        try:
                        # Step 1: Check Redis cache for existing Bhava chart
            logger.info(f"Checking cache for Bhava chart (user: {user_id})")
            try:
                from app.services.cache.redis_service import chart_cache
                cached_chart = await chart_cache.get_chart(user_id, "bhava")
                if cached_chart and self._validate_bhava_structure(cached_chart):
                    logger.info(f"Retrieved Bhava chart from cache for user {user_id}")
                    return cached_chart
            except Exception as e:
                logger.warning(f"Cache access failed for Bhava chart: {str(e)}")
            
            # Step 2: Check database for existing Bhava chart
            logger.info(f"Checking database for Bhava chart (user: {user_id})")
            try:
                # TODO: Implement BhavaDb class in derived_charts.py when Bhava chart storage is available
                # from app.services.supabase.derived_charts import BhavaDb
                # bhava_db = BhavaDb()
                # db_chart = await bhava_db.get_bhava_chart(user_id)
                # if db_chart and self._validate_bhava_structure(db_chart):
                #     logger.info(f"Retrieved Bhava chart from database for user {user_id}")
                #     # Try to cache the DB chart for future use
                #     try:
                #         from app.services.cache.redis_service import chart_cache
                #         await chart_cache.set_chart(user_id, "bhava", db_chart)
                #     except Exception:
                #         pass  # Cache failure shouldn't break the flow
                #     return db_chart
                logger.info("Bhava chart database storage not yet implemented - skipping DB lookup")
            except Exception as e:
                logger.warning(f"Database access failed for Bhava chart: {str(e)}")
            
            # Step 3: Generate new Bhava chart from user birth data
            logger.info(f"Generating new Bhava chart for user {user_id}")
            try:
                birth_data = await self._get_birth_data_from_user_profile(user_id)
                self._validate_birth_data(birth_data)
                
                # Generate Bhava chart using AstroEngine
                from app.services.astro_engine.client import AstroEngineClient
                astro_client = AstroEngineClient()
                raw_chart_data = await astro_client.generate_bhava_chart(birth_data)
                
                # Transform AstroEngine format to expected Bhava interpreter format
                chart_data = self._transform_astro_engine_bhava_format(raw_chart_data)
                
                # Validate generated chart structure
                if not self._validate_bhava_structure(chart_data):
                    logger.error("Generated Bhava chart has invalid structure")
                    return {}
                
                # Cache the generated chart for immediate future use (but don't store in DB)
                try:
                    from app.services.cache.redis_service import chart_cache
                    await chart_cache.set_chart(user_id, "bhava", chart_data)
                except Exception:
                    pass  # Cache failure shouldn't break the flow
                
                logger.info(f"Generated and cached new Bhava chart for user {user_id}")
                return chart_data
                
            except Exception as e:
                logger.error(f"Failed to generate Bhava chart: {str(e)}")
                return {}
            
        except Exception as e:
            logger.error(f"Critical error in Bhava chart data retrieval for user {user_id}: {str(e)}")
            # Return empty dict for graceful degradation
            return {}

    def _transform_astro_engine_bhava_format(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Transform AstroEngine Bhava response format to the format expected by Bhava interpreter.
        
        AstroEngine Bhava format:
        {
            "ascendant": {"degrees": 1.2092, "nakshatra": "...", "pada": ..., "sign": "..."},
            "planets": {
                "Sun": {"degrees": 29.123, "house": 4, "nakshatra": "...", "pada": ..., "retrograde": "...", "sign": "..."},
                ...
            }
        }
        
        Expected Bhava interpreter format:
        {
            "ascendant": {"sign": "...", "degrees": "...", ...},
            "planetary_positions": {
                "Sun": {"sign": "...", "house": ..., "degrees": "...", ...},
                ...
            }
        }
        
        Args:
            raw_data: Raw response from AstroEngine Bhava endpoint
            
        Returns:
            Transformed data in expected Bhava interpreter format
        """
        try:
            if not raw_data or not isinstance(raw_data, dict):
                logger.warning("Invalid raw Bhava data for transformation")
                return {}
            
            # Extract ascendant data
            ascendant_data = raw_data.get("ascendant", {})
            if not ascendant_data:
                logger.warning("No ascendant found in Bhava chart")
                return {}
            
            # Extract planets data and rename to planetary_positions
            planets_data = raw_data.get("planets", {})
            if not planets_data:
                logger.warning("No planets found in Bhava chart")
                return {}
            
            transformed_data = {
                "ascendant": ascendant_data,
                "planetary_positions": planets_data
            }
            
            logger.info(f"Successfully transformed Bhava chart: {len(planets_data)} planets, ascendant: {ascendant_data.get('sign')}")
            return transformed_data
            
        except Exception as e:
            logger.error(f"Error transforming AstroEngine Bhava format: {str(e)}")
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
        Get cached Bhava interpretation if available.
        
        Args:
            cache_key: Cache key for the interpretation
            
        Returns:
            Cached interpretation string or None
        """
        try:
            print(f"[DEBUG BHAVA] Getting cache key '{cache_key}' for user {user_id}")
            cached_data = await chart_cache.get_chart(user_id, "bhava_interpreted")
            print(f"[DEBUG BHAVA] Retrieved cached_data: {bool(cached_data)}")
            if cached_data:
                print(f"[DEBUG BHAVA] Cached data keys: {list(cached_data.keys()) if isinstance(cached_data, dict) else 'not a dict'}")
                if "interpretation" in cached_data:
                    print(f"[DEBUG BHAVA] Found interpretation in cache, length: {len(cached_data['interpretation'])}")
                    return cached_data["interpretation"]
            
            logger.info(f"Cache check for Bhava interpretation (user: {user_id}) - No cache found")
            return None
            
        except Exception as e:
            logger.warning(f"Error getting cached Bhava interpretation: {str(e)}")
            return None
    
    async def _cache_bhava_interpretation(self, user_id: str, cache_key: str, interpretation: str, chart_data: Dict[str, Any]) -> None:
        """
        Cache the Bhava interpretation with source chart data.
        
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
            
            await chart_cache.set_chart(user_id, "bhava_interpreted", cache_data, ttl=ttl_for_interpretation)
            logger.info(f"Cached Bhava interpretation for user {user_id} (length: {len(interpretation)}) with TTL {ttl_for_interpretation}s")
            
        except Exception as e:
            logger.warning(f"Error caching Bhava interpretation: {str(e)}")
            # Don't raise - caching failure shouldn't break the interpretation
