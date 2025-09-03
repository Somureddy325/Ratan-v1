import logging
from typing import Dict, Any, Optional
from datetime import datetime
from .base import BaseMiniInterpreter
from .prompt_builder import build_natal_prompt, build_system_prompt
from .llm_client import call_gpt4o_mini
from .utils import generate_cache_key
from app.services.astro_engine.client import AstroEngineClient
from app.services.main_astro_server.client import get_main_astro_server_client
from app.services.supabase.interpreted_charts_service import interpreted_charts_service

logger = logging.getLogger(__name__)

class NatalMiniInterpreter(BaseMiniInterpreter):
    """
    Natal chart interpreter using GPT-4o mini.
    Handles D1 chart interpretation with caching.
    """
    
    async def interpret(self, user_id: str, assistant_id: Optional[str] = None, chart_type: str = "Natal") -> str:
        """
        Generate natal chart interpretation using GPT-4o mini.
        
        Returns:
            String interpretation of the natal chart
        """
        try:
            logger.info(f"Starting Natal interpretation for user {user_id}")
            
            # Step 1: Check InterpretedChartsService first (persistent storage)
            logger.info(f"Checking InterpretedChartsService for natal interpretation (user: {user_id})")
            try:
                stored_interpretation = await interpreted_charts_service.get_interpretation(
                    user_id=user_id, 
                    chart_type="natal"
                )
                if stored_interpretation and stored_interpretation.get('interpretation_data'):
                    interpretation_text = stored_interpretation['interpretation_data'].get('interpretation', '')
                    if interpretation_text:
                        logger.info(f"Found natal interpretation in InterpretedChartsService for user {user_id}")
                        return interpretation_text
            except Exception as e:
                logger.warning(f"InterpretedChartsService lookup failed: {str(e)}")
            
            # # Step 2: Check Redis cache as fallback (COMMENTED OUT)
            # cache_key = generate_cache_key(user_id, chart_type.lower())
            # cached_result = await self._get_cached_interpretation(user_id, cache_key)
            # if cached_result:
            #     logger.info(f"Found natal interpretation in Redis cache for user {user_id}")
            #     return cached_result
            
            # Step 3: Get natal chart data for computation
            chart_data = await self._get_chart_data(user_id)
            
            # Step 4: Handle empty chart data gracefully
            if not chart_data:
                logger.warning(f"No natal chart data available for user {user_id}")
                return self._get_no_data_response()
            
            # Step 5: Validate natal chart structure
            # if not self._validate_natal_structure(chart_data):
            #     logger.warning(f"Invalid natal chart structure for user {user_id}")
            #     return self._get_invalid_data_response()
            
            # Step 6: Build natal-specific prompt
            prompt = build_natal_prompt(chart_data)
            system_prompt = build_system_prompt()
            
            logger.info(f"Calling GPT-4o mini for natal interpretation (user: {user_id})")
            interpretation = await call_gpt4o_mini(
                prompt=prompt,
                system_prompt=system_prompt,
                user_id=user_id,
                assistant_id=assistant_id,
                chart_type=chart_type
                # No max_tokens limit - let AI generate complete interpretation
            )
            
            # Step 7: Store the result in InterpretedChartsService only (no Redis)
            await self._store_interpretation_persistent_only(user_id, interpretation, chart_data)
            
            logger.info(f"Generated natal interpretation for user {user_id} (length: {len(interpretation)})")
            return interpretation
            
        except Exception as e:
            logger.error(f"Error generating natal interpretation for user {user_id}: {str(e)}")
            # Return graceful error message instead of raising
            return f"I apologize, but I'm currently unable to generate your Natal chart interpretation. This could be due to missing birth data or a temporary system issue. Please ensure your birth details are complete and try again later."
    
    async def _get_chart_data(self, user_id: str) -> Dict[str, Any]:
        """
        Get natal chart data following the cache → DB → AstroEngine pattern.
        Returns empty dict if chart cannot be obtained (graceful degradation).
        
        Args:
            user_id: The user identifier
        
        Returns:
            Dictionary containing natal chart data or empty dict if unavailable
        """
        try:
            # Step 1: Check Redis cache for existing natal chart
            logger.info(f"Checking cache for natal chart (user: {user_id})")
            try:
                from app.services.cache.redis_service import chart_cache
                cached_chart = await chart_cache.get_chart(user_id, "natal")
                if cached_chart and self._validate_natal_structure(cached_chart):
                    logger.info(f"Retrieved natal chart from cache for user {user_id}")
                    return cached_chart
            except Exception as e:
                logger.warning(f"Cache access failed for natal chart: {str(e)}")
            
            # Step 2: Check database for existing natal chart via Main Astro Server
            logger.info(f"Checking Main Astro Server for natal chart (user: {user_id})")
            try:
                main_astro_client = get_main_astro_server_client()
                db_chart = await main_astro_client.get_chart_data(user_id, "natal")
                if db_chart and self._validate_natal_structure(db_chart):
                    logger.info(f"Retrieved natal chart from Main Astro Server for user {user_id}")
                    # Try to cache the DB chart for future use
                    try:
                        from app.services.cache.redis_service import chart_cache
                        await chart_cache.set_chart(user_id, "natal", db_chart)
                    except Exception:
                        pass  # Cache failure shouldn't break the flow
                    return db_chart
            except Exception as e:
                logger.warning(f"Main Astro Server access failed for natal chart: {str(e)}")
            
            # Step 3: Generate new natal chart from user birth data
            logger.info(f"Generating new natal chart for user {user_id}")
            try:
                birth_data = await self._get_birth_data_from_user_profile(user_id)
                self._validate_birth_data(birth_data)
                
                # Generate natal chart using AstroEngine
                astro_client = AstroEngineClient()
                chart_data = await astro_client.generate_natal_chart(birth_data)
                logger.info(f"Generated natal chart for user {user_id} is {chart_data})")
                
                # Validate generated chart structure
                if not self._validate_natal_structure(chart_data):
                    logger.error("Generated natal chart has invalid structure")
                    return {}
                
                # Cache the generated chart for immediate future use
                try:
                    from app.services.cache.redis_service import chart_cache
                    await chart_cache.set_chart(user_id, "natal", chart_data)
                except Exception:
                    pass  # Cache failure shouldn't break the flow
                
                logger.info(f"Generated and cached new natal chart for user {user_id}")
                return chart_data
                
            except Exception as e:
                logger.warning(f"Failed to generate natal chart for user {user_id}: {str(e)}")
                return {}
            
        except Exception as e:
            logger.error(f"Critical error in _get_chart_data for user {user_id}: {str(e)}")
            return {}
    
    def _validate_natal_structure(self, chart_data: Dict[str, Any]) -> bool:
        """
        Validate natal-specific chart structure based on actual AstroEngine format.
        
        Expected structure:
        {
            "ascendant": {"sign": "Aries", "degrees": "10° 20' 0.00\"", "house": 1},
            "planetary_positions": {
                "Sun": {"sign": "Leo", "degrees": "15° 30' 0.00\"", "house": 5},
                "Moon": {...}, ...
            },
            "houses": {"House 1": {"sign": "Aries", "start_longitude": "..."}, ...}
        }
        
        Args:
            chart_data: Chart data to validate
            
        Returns:
            True if chart structure is valid for natal interpretation
        """
        try:
            # Check if chart_data is valid
            if not chart_data or not isinstance(chart_data, dict):
                logger.warning("Chart data is None or not a dictionary")
                return False
            
            # Check for ascendant (required)
            ascendant = chart_data.get("ascendant", {})
            if not ascendant or not ascendant.get("sign"):
                logger.warning("Missing natal ascendant information")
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
                logger.warning(f"Insufficient core planets for natal analysis. Present: {core_planets_present}")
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
                # Don't fail validation - houses are optional for natal interpretation
            
            logger.info(f"Natal chart structure validation passed - {len(planetary_positions)} planets, ascendant: {ascendant.get('sign')}")
            return True
            
        except Exception as e:
            logger.error(f"Error validating natal structure: {str(e)}")
            return False

    def _validate_birth_data(self, birth_data: Dict[str, Any]) -> None:
        """
        Validate birth data format for AstroEngine compatibility.
        
        Args:
            birth_data: Birth data dictionary to validate
            
        Raises:
            ValueError: If birth data is invalid or incomplete
        """
        if not birth_data or not isinstance(birth_data, dict):
            raise ValueError("Birth data must be a non-empty dictionary")
        
        required_fields = ["user_name", "birth_date", "birth_time", "latitude", "longitude", "timezone_offset"]
        for field in required_fields:
            if field not in birth_data or birth_data[field] is None:
                raise ValueError(f"Missing required field: {field}")
        
        # Validate specific field formats
        try:
            lat = float(birth_data["latitude"])
            if not (-90 <= lat <= 90):
                raise ValueError(f"Latitude must be between -90 and 90 degrees, got: {lat}")
        except (ValueError, TypeError):
            raise ValueError("latitude must be a valid number")
        
        try:
            lon = float(birth_data["longitude"])
            if not (-180 <= lon <= 180):
                raise ValueError(f"Longitude must be between -180 and 180 degrees, got: {lon}")
        except (ValueError, TypeError):
            raise ValueError("longitude must be a valid number")
        
        # Validate timezone_offset
        try:
            tz_offset = birth_data["timezone_offset"]
            if isinstance(tz_offset, str):
                tz_offset = float(tz_offset)
            
            # Handle both minute and hour formats
            if abs(tz_offset) > 20:  # Likely in minutes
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

    def _get_no_data_response(self, user_id: str = None) -> str:
        """
        Return user-friendly message when natal chart data is unavailable.
        
        Args:
            user_id: Optional user identifier for logging
            
        Returns:
            Helpful error message for missing natal chart data
        """
        return """I'm unable to generate your Natal chart interpretation because your birth data appears to be incomplete or unavailable.

To create your Natal chart, I need the following information:
- **Birth Date**: Your complete date of birth (day/month/year)
- **Birth Time**: Your exact time of birth (hour:minute, including AM/PM)
- **Birth Location**: Your place of birth (city/country or coordinates)

**Why this matters**: Your Natal chart is the foundation of Vedic astrology, representing the exact planetary positions at the moment of your birth. Even a few minutes difference in birth time can significantly change your chart and interpretation.

Please update your profile with complete birth details and try again. If you're unsure about your exact birth time, check your birth certificate or contact your birth hospital for accurate records."""

    def _get_invalid_data_response(self, user_id: str = None) -> str:
        """
        Return user-friendly message when natal chart data structure is invalid.
        
        Args:
            user_id: Optional user identifier for logging
            
        Returns:
            Helpful error message for invalid natal chart data
        """
        return """I'm experiencing difficulty processing your Natal chart data due to structural inconsistencies.

This could be due to:
- Missing essential astrological data
- Incomplete planetary position calculations
- System synchronization issues

The Natal chart requires precise planetary positions and house calculations for accurate interpretation. Please try again in a few moments, or contact support if the issue persists.

**Note**: If you recently updated your birth information, please allow a few minutes for the system to recalculate your chart data."""
    
    async def _get_birth_data_from_user_profile(self, user_id: str) -> Dict[str, Any]:
        """
        Get birth data from user profile in Supabase using the exact same mapping
        as used in other interpreters for consistency and reliability.
        
        Args:
            user_id: The user identifier
        
        Returns:
            Dictionary containing birth data formatted for AstroEngine
            
        Raises:
            ValueError: If user profile not found or incomplete
            RuntimeError: If database access fails
        """
        try:
            # Fetch user birth data from Main Astro Server
            main_astro_client = get_main_astro_server_client()
            user_profile_data = await main_astro_client.get_user_profile(user_id)
            
            if not user_profile_data:
                raise ValueError(f"No user profile found for user {user_id} from Main Astro Server.")
            
            # Use EXACTLY the same mapping as other interpreters for consistency
            chart_input = {
                "user_name": user_profile_data.get("full_name"),
                "birth_date": user_profile_data.get("date_of_birth"),
                "birth_time": user_profile_data.get("time_of_birth"),
                "latitude": str(user_profile_data["latitude"]) if user_profile_data.get("latitude") is not None else None,
                "longitude": str(user_profile_data["longitude"]) if user_profile_data.get("longitude") is not None else None,
                "timezone_offset": float(user_profile_data["timezone_offset"]) if user_profile_data.get("timezone_offset") is not None else None
            }
            
            # Validate required fields
            required = [k for k in ["user_name", "birth_date", "birth_time", "latitude", "longitude", "timezone_offset"] if not chart_input.get(k)]
            if required:
                raise ValueError(f"Missing required fields: {', '.join(required)}")
            
            logger.info(f"Successfully retrieved birth data for user {user_id}")
            return chart_input
            
        except ValueError:
            # Re-raise ValueError as-is for missing data
            raise
        except Exception as e:
            logger.error(f"Error getting birth data for user {user_id}: {str(e)}")
            raise RuntimeError(f"Failed to get birth data: {str(e)}")
    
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
                "chart_type": "natal"
            }
            
            await interpreted_charts_service.store_interpretation(
                user_id=user_id,
                chart_type="natal",
                interpretation_data=interpretation_data,
                summary=f"Natal chart interpretation generated on {datetime.now().strftime('%Y-%m-%d')}",
                token_count=len(interpretation.split()) * 1.3,  # Rough token estimate
                llm_model="gpt-4o-mini",
                interpreter_version="1.0"
            )
            logger.info(f"✅ Stored natal interpretation in InterpretedChartsService for user {user_id}")
            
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
                "chart_type": "natal"
            }
            
            await interpreted_charts_service.store_interpretation(
                user_id=user_id,
                chart_type="natal",
                interpretation_data=interpretation_data,
                summary=f"Natal chart interpretation generated on {datetime.now().strftime('%Y-%m-%d')}",
                token_count=len(interpretation.split()) * 1.3,  # Rough token estimate
                llm_model="gpt-4o-mini",
                interpreter_version="1.0"
            )
            logger.info(f"✅ Stored natal interpretation in InterpretedChartsService for user {user_id}")
            
        except Exception as e:
            logger.error(f"❌ Failed to store interpretation in InterpretedChartsService: {str(e)}")
            # Don't fail the whole process if persistent storage fails
        
        # Also store in Redis cache (existing functionality)
        try:
            await self._cache_interpretation(user_id, cache_key, interpretation, chart_data)
        except Exception as e:
            logger.warning(f"Redis caching failed: {str(e)}")
            # Redis failure shouldn't break the flow

    async def _get_cached_interpretation(self, user_id: str, cache_key: str) -> Optional[str]:
        """
        Get cached interpretation from Redis.
        This method is kept for fallback when InterpretedChartsService fails.
        """
        try:
            from app.services.cache.redis_service import chart_cache
            cached_data = await chart_cache.get_chart(user_id, "natal_interpreted")
            if cached_data and "interpretation" in cached_data:
                return cached_data["interpretation"]
            return None
        except Exception as e:
            logger.warning(f"Error getting cached interpretation from Redis: {str(e)}")
            return None
    
    async def _cache_interpretation(self, user_id: str, cache_key: str, interpretation: str, chart_data: Dict[str, Any]) -> None:
        """
        Cache the interpretation in Redis with source chart data.
        This method is kept for temporary caching alongside persistent storage.
        """
        try:
            cache_data = {
                "interpretation": interpretation,
                "source_chart": chart_data,
                "generated_at": datetime.now().isoformat()  # Proper ISO 8601 timestamp
            }
            from app.services.cache.redis_service import chart_cache
            await chart_cache.set_chart(user_id, "natal_interpreted", cache_data)
            logger.info(f"✅ Cached natal interpretation in Redis for user {user_id}")
        except Exception as e:
            logger.warning(f"Error caching interpretation in Redis: {str(e)}")
            # Don't raise - caching failure shouldn't break the interpretation
