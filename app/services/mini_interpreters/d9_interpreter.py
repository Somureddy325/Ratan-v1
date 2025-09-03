"""
D9 (Navamsa) Interpreter using Mini LLM
- Supported chart code: "D9"
- Source: Derived chart engine (9th divisional chart)
- Expected structure: { planets: [...], houses: [...], ascendant: {...} }

The D9 (Navamsa) chart is the most important divisional chart in Vedic astrology,
revealing marriage compatibility, spouse characteristics, and spiritual strength.
"""


import logging
from typing import Dict, Any, Optional
from datetime import datetime
from .base import BaseMiniInterpreter
from .prompt_builder import build_d9_prompt, build_system_prompt
from .llm_client import call_gpt4o_mini
from .utils import validate_chart_structure, generate_cache_key
from app.services.supabase.interpreted_charts_service import interpreted_charts_service


logger = logging.getLogger(__name__)

class D9MiniInterpreter(BaseMiniInterpreter):
    """
    D9 (Navamsa) chart interpreter using GPT-4o mini.
    
    The Navamsa chart is the 9th divisional chart that reveals:
    - Marriage compatibility and spouse characteristics
    - Inner spiritual strength and dharma
    - Marital harmony and relationship dynamics
    - Soul-level karmic connections and spiritual development
    
    This interpreter provides AI-powered analysis of the D9 chart using
    GPT-4o mini with specialized prompts for relationship and spiritual insights.
    """
    
    async def interpret(self, user_id: str, assistant_id: Optional[str] = None, chart_type: str = "D9") -> str:
        """
        Generate comprehensive D9 chart interpretation using GPT-4o mini.
        
        The interpretation covers:
        - Marriage and partnership analysis
        - Spouse characteristics and compatibility
        - Spiritual strength and inner development
        - Marital harmony and relationship dynamics
        
        Args:
            user_id: The user identifier
            assistant_id: Optional assistant identifier
            chart_type: Chart type identifier (defaults to "D9")
        
        Returns:
            String interpretation of the D9 chart focused on marriage,
            spouse characteristics, and spiritual development.
            Returns a graceful message if chart data is unavailable.
            
        Raises:
            RuntimeError: Only for critical system failures
        """
        try:
            logger.info(f"Starting D9 interpretation for user {user_id}")
            
            # Step 1: Check InterpretedChartsService first (persistent storage)
            logger.info(f"Checking InterpretedChartsService for d9 interpretation (user: {user_id})")
            try:
                stored_interpretation = await interpreted_charts_service.get_interpretation(
                    user_id=user_id, 
                    chart_type="d9"
                )
                if stored_interpretation and stored_interpretation.get('interpretation_data'):
                    interpretation_text = stored_interpretation['interpretation_data'].get('interpretation', '')
                    if interpretation_text:
                        logger.info(f"Found d9 interpretation in InterpretedChartsService for user {user_id}")
                        return interpretation_text
            except Exception as e:
                logger.warning(f"InterpretedChartsService lookup failed: {str(e)}")
            
            # # Step 2: Check Redis cache as fallback (COMMENTED OUT)
            # cache_key = generate_cache_key(user_id, chart_type.lower())
            # cached_result = await self._get_cached_interpretation(user_id, cache_key)
            # if cached_result:
            #     logger.info(f"Found d9 interpretation in Redis cache for user {user_id}")
            #     return cached_result
            
            # Step 3: Get D9 chart data for computation
            chart_data = await self._get_d9_chart_data(user_id)
            
            # Step 3: Handle empty chart data gracefully
            if not chart_data:
                logger.warning(f"No D9 chart data available for user {user_id}")
                return self._get_no_data_response()
            
            # Step 4: Validate D9 chart structure
            if not self._validate_d9_structure(chart_data):
                logger.warning(f"Invalid D9 chart structure for user {user_id}")
                return self._get_invalid_data_response()
            
            # Step 5: Build D9-specific prompt
            prompt = build_d9_prompt(chart_data)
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
            logger.info(f"Calling GPT-4o mini for D9 interpretation (user: {user_id})")
            interpretation = await call_gpt4o_mini(
                prompt=prompt,
                system_prompt=system_prompt,
                user_id=user_id,
                assistant_id=assigned_assistant_id,  # Use local variable instead of mutated parameter
                chart_type=chart_type
            )
            
            # Step 8: Store the result in InterpretedChartsService only (no Redis)
            await self._store_interpretation_persistent_only(user_id, interpretation, chart_data)
            
            logger.info(f"Generated D9 interpretation for user {user_id} (length: {len(interpretation)})")
            return interpretation
            
        except Exception as e:
            logger.error(f"Error generating D9 interpretation for user {user_id}: {str(e)}")
            # Return graceful error message instead of raising
            return f"I apologize, but I'm currently unable to generate your D9 (Navamsa) chart interpretation. This could be due to missing birth data or a temporary system issue. Please ensure your birth details are complete and try again later."
    
    def _get_no_data_response(self) -> str:
        """
        Return a graceful response when no D9 chart data is available.
        
        Returns:
            Informative message about missing D9 chart data
        """
        return """I apologize, but I don't currently have access to your D9 (Navamsa) chart data. 

The D9 chart is crucial for understanding marriage compatibility, spouse characteristics, and spiritual strength. To generate this interpretation, I need:

1. **Complete birth details**: Date, time, and location of birth
2. **Accurate birth time**: Even a few minutes can significantly affect the D9 chart
3. **Valid birth location**: City/coordinates for precise calculations

Please ensure your birth information is complete and accurate, then try requesting your D9 interpretation again. If you continue to experience issues, please contact support."""

    def _get_invalid_data_response(self) -> str:
        """
        Return a graceful response when D9 chart data structure is invalid.
        
        Returns:
            Informative message about data quality issues
        """
        return """I apologize, but there appears to be an issue with your D9 (Navamsa) chart data structure. 

This could be due to:
- Incomplete planetary position calculations
- Missing essential astrological data
- System synchronization issues

The D9 chart requires precise planetary positions and house calculations for accurate interpretation. Please try again in a few moments, or contact support if the issue persists."""
    
    def _validate_d9_structure(self, chart_data: Dict[str, Any]) -> bool:
        """
        Validate D9-specific chart structure based on actual AstroEngine format.
        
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
            True if chart structure is valid for D9 interpretation
        """
        try:
            # Check if chart_data is valid
            if not chart_data or not isinstance(chart_data, dict):
                logger.warning("Chart data is None or not a dictionary")
                return False
            
            # Check for ascendant (required)
            ascendant = chart_data.get("ascendant", {})
            if not ascendant or not ascendant.get("sign"):
                logger.warning("Missing D9 ascendant information")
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
                logger.warning(f"Insufficient core planets for D9 analysis. Present: {core_planets_present}")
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
                # Don't fail validation - houses are optional for D9 interpretation
            
            logger.info(f"D9 chart structure validation passed - {len(planetary_positions)} planets, ascendant: {ascendant.get('sign')}")
            return True
            
        except Exception as e:
            logger.error(f"Error validating D9 structure: {str(e)}")
            return False
    
    async def _get_d9_chart_data(self, user_id: str) -> Dict[str, Any]:
        """
        Get D9 chart data following the cache → DB → AstroEngine pattern.
        Returns empty dict if chart cannot be obtained (graceful degradation).
        
        Args:
            user_id: The user identifier
        
        Returns:
            Dictionary containing D9 chart data or empty dict if unavailable
            
        Raises:
            RuntimeError: Only for critical system errors
        """
        try:
            # Step 1: Check Redis cache for existing D9 chart
            logger.info(f"Checking cache for D9 chart (user: {user_id})")
            try:
                from app.services.cache.redis_service import chart_cache
                cached_chart = await chart_cache.get_chart(user_id, "d9")
                if cached_chart and self._validate_d9_structure(cached_chart):
                    logger.info(f"Retrieved D9 chart from cache for user {user_id}")
                    return cached_chart
            except Exception as e:
                logger.warning(f"Cache access failed for D9 chart: {str(e)}")
            
            # Step 2: Check database for existing D9 chart via Main Astro Server
            logger.info(f"Checking Main Astro Server for D9 chart (user: {user_id})")
            try:
                from app.services.main_astro_server.client import get_main_astro_server_client
                main_astro_client = get_main_astro_server_client()
                db_chart = await main_astro_client.get_chart_data(user_id, "d9")
                if db_chart and self._validate_d9_structure(db_chart):
                    logger.info(f"Retrieved D9 chart from Main Astro Server for user {user_id}")
                    # Try to cache the DB chart for future use
                    try:
                        from app.services.cache.redis_service import chart_cache
                        await chart_cache.set_chart(user_id, "d9", db_chart)
                    except Exception:
                        pass  # Cache failure shouldn't break the flow
                    return db_chart
            except Exception as e:
                logger.warning(f"Main Astro Server access failed for D9 chart: {str(e)}")
            
            # Step 3: Generate new D9 chart from user birth data
            logger.info(f"Generating new D9 chart for user {user_id}")
            try:
                birth_data = await self._get_birth_data_from_user_profile(user_id)
                self._validate_birth_data(birth_data)
                
                # Generate D9 chart using AstroEngine
                from app.services.astro_engine.client import AstroEngineClient
                astro_client = AstroEngineClient()
                chart_data = await astro_client.generate_navamsa_chart(birth_data)
                
                # Validate generated chart structure
                if not self._validate_d9_structure(chart_data):
                    logger.error("Generated D9 chart has invalid structure")
                    return {}
                
                # Cache the generated chart for immediate future use (but don't store in DB)
                try:
                    from app.services.cache.redis_service import chart_cache
                    await chart_cache.set_chart(user_id, "d9", chart_data)
                except Exception:
                    pass  # Cache failure shouldn't break the flow
                
                logger.info(f"Generated and cached new D9 chart for user {user_id}")
                return chart_data
                
            except Exception as e:
                logger.error(f"Failed to generate D9 chart: {str(e)}")
                return {}
            
        except Exception as e:
            logger.error(f"Critical error in D9 chart data retrieval for user {user_id}: {str(e)}")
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
        
        Args:
            user_id: The user identifier
        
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
        Get cached D9 interpretation if available.
        
        Args:
            user_id: The user identifier
            cache_key: Cache key for the interpretation
            
        Returns:
            Cached interpretation string or None
        """
        try:
            from app.services.cache.redis_service import chart_cache
            # DEBUG: Log the cache key being used for retrieval
            logger.debug(f"DEBUG D9 CACHE GET - cache_key: {cache_key}")
            cached_data = await chart_cache.get_chart(user_id, "d9_interpreted")
            logger.debug(f"DEBUG D9 RETRIEVED CACHE DATA: {cached_data}")
            if cached_data and "interpretation" in cached_data:
                logger.info(f"Retrieved cached D9 interpretation for user {user_id}")
                return cached_data["interpretation"]
            
            logger.info(f"Cache miss for D9 interpretation (user: {user_id})")
            return None  # Return None if cache miss or error
            
        except Exception as e:
            logger.warning(f"Error getting cached D9 interpretation: {str(e)}")
            return None
    
    async def _store_interpretation_persistent_only(self, user_id: str, interpretation: str, chart_data: Dict[str, Any]) -> None:
        """
        Store interpretation in InterpretedChartsService only (no Redis caching).
        
        Args:
            user_id: User identifier
            interpretation: Generated interpretation text
            chart_data: Source chart data
        """
        # Store in InterpretedChartsService (persistent database storage only)
        try:
            # Structure the interpretation data for storage
            interpretation_data = {
                "interpretation": interpretation,
                "source_chart": chart_data,
                "generated_at": datetime.now().isoformat(),
                "chart_type": "d9"
            }
            
            await interpreted_charts_service.store_interpretation(
                user_id=user_id,
                chart_type="d9",
                interpretation_data=interpretation_data,
                summary=f"D9 chart interpretation generated on {datetime.now().strftime('%Y-%m-%d')}",
                token_count=len(interpretation.split()) * 1.3,  # Rough token estimate
                llm_model="gpt-4o-mini",
                interpreter_version="1.0"
            )
            logger.info(f"✅ Stored d9 interpretation in InterpretedChartsService for user {user_id}")
            
        except Exception as e:
            logger.error(f"❌ Failed to store interpretation in InterpretedChartsService: {str(e)}")
            # Don't fail the whole process if persistent storage fails

    async def _store_interpretation_dual(self, user_id: str, interpretation: str, chart_data: Dict[str, Any], cache_key: str) -> None:
        """
        Store interpretation in both InterpretedChartsService (persistent) and Redis (temporary cache).
        
        Args:
            user_id: User identifier
            interpretation: Generated interpretation text
            chart_data: Source chart data
            cache_key: Redis cache key
        """
        # Store in InterpretedChartsService (persistent database storage)
        try:
            # Structure the interpretation data for storage
            interpretation_data = {
                "interpretation": interpretation,
                "source_chart": chart_data,
                "generated_at": datetime.now().isoformat(),
                "chart_type": "d9"
            }
            
            await interpreted_charts_service.store_interpretation(
                user_id=user_id,
                chart_type="d9",
                interpretation_data=interpretation_data,
                summary=f"D9 chart interpretation generated on {datetime.now().strftime('%Y-%m-%d')}",
                token_count=len(interpretation.split()) * 1.3,  # Rough token estimate
                llm_model="gpt-4o-mini",
                interpreter_version="1.0"
            )
            logger.info(f"✅ Stored d9 interpretation in InterpretedChartsService for user {user_id}")
            
        except Exception as e:
            logger.error(f"❌ Failed to store interpretation in InterpretedChartsService: {str(e)}")
            # Don't fail the whole process if persistent storage fails
        
        # Also store in Redis cache (existing functionality)
        try:
            await self._cache_d9_interpretation(user_id, cache_key, interpretation, chart_data)
        except Exception as e:
            logger.warning(f"Redis caching failed: {str(e)}")
            # Redis failure shouldn't break the flow

    async def _cache_d9_interpretation(self, user_id: str, cache_key: str, interpretation: str, chart_data: Dict[str, Any]) -> None:
        """
        Cache the D9 interpretation with source chart data.
        
        Args:
            user_id: The user identifier
            cache_key: Cache key for storing the interpretation
            interpretation: The interpretation to cache
            chart_data: Source chart data
        """
        try:
            from app.services.cache.redis_service import chart_cache
            from datetime import datetime
            
            # Implement actual caching
            cache_data = {
                "interpretation": interpretation,
                "source_chart": chart_data,
                "generated_at": datetime.now().isoformat()  # Use ISO format for datetime
            }
            # DEBUG: Log the cache data being stored
            logger.debug(f"DEBUG D9 CACHE SET - cache_key: {cache_key}")
            logger.debug(f"DEBUG D9 CACHE DATA: {cache_data}")
            await chart_cache.set_chart(user_id, "d9_interpreted", cache_data)
            
            logger.info(f"Cached D9 interpretation for user {user_id} (length: {len(interpretation)})")
            
        except Exception as e:
            logger.warning(f"Error caching D9 interpretation: {str(e)}")
            # Don't raise - caching failure shouldn't break the interpretation
