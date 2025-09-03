"""
D30 (Trimsamsa) Interpreter using Mini LLM
- Supported chart code: "D30"
- Source: Derived chart engine (30th divisional)
- Expected structure: { planets: [...], houses: [...], ascendant: {...} }

The D30 (Trimsamsa) chart is the 30th divisional chart in Vedic astrology,
revealing challenges, misfortunes, and protective measures.
"""
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from .base import BaseMiniInterpreter
from .prompt_builder import build_d30_prompt, build_system_prompt
from .llm_client import call_gpt4o_mini
from .utils import validate_chart_structure, generate_cache_key
from ..cache.redis_service import chart_cache

logger = logging.getLogger(__name__)

class D30MiniInterpreter(BaseMiniInterpreter):
    """
    D30 (Trimsamsa) chart interpreter using GPT-4o mini.
    
    The Trimsamsa chart is the 30th divisional chart that reveals:
    - Sources of misfortune and challenges
    - Potential obstacles and difficulties
    - Hidden enemies and adversities
    - Protective measures and remedial actions
    - Areas requiring caution and vigilance
    
    This interpreter provides AI-powered analysis of the D30 chart using
    GPT-4o mini with specialized prompts for challenge identification and protection.
    """
    
    async def interpret(self, user_id: str, assistant_id: Optional[str] = None, chart_type: str = "D30") -> str:
        """
        Generate comprehensive D30 chart interpretation using GPT-4o mini.
        
        The interpretation covers:
        - Potential sources of misfortune and challenges
        - Hidden obstacles and adversities
        - Areas of vulnerability requiring protection
        - Remedial measures and protective strategies
        - Timing of challenges and protective periods
        
        Returns:
            String interpretation of the D30 chart focused on challenges,
            protective measures, and remedial guidance.
            Returns a graceful message if chart data is unavailable.
            
        Raises:
            RuntimeError: Only for critical system failures
        """
        try:
            logger.info(f"Starting D30 interpretation for user {user_id}")
            
            # Step 1: Check cache first
            cache_key = generate_cache_key(user_id, chart_type.lower())
            cached_result = await self._get_cached_interpretation(user_id, cache_key)
            if cached_result:
                logger.info(f"Returning cached D30 interpretation for user {user_id}")
                return cached_result
            
            # Step 2: Get D30 chart data
            chart_data = await self._get_d30_chart_data(user_id)
            
            # Step 3: Handle empty chart data gracefully
            if not chart_data:
                logger.warning(f"No D30 chart data available for user {user_id}")
                return self._get_no_data_response(user_id)
            
            # Step 4: Validate D30 chart structure
            if not self._validate_d30_structure(chart_data):
                logger.warning(f"Invalid D30 chart structure for user {user_id}")
                return self._get_invalid_data_response(user_id)
            
            # Step 5: Build D30-specific prompt
            prompt = build_d30_prompt(chart_data)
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
            logger.info(f"Calling GPT-4o mini for D30 interpretation (user: {user_id})")
            interpretation = await call_gpt4o_mini(
                prompt=prompt,
                system_prompt=system_prompt,
                user_id=user_id,
                assistant_id=assistant_id,
                chart_type=chart_type
            )
            
            # Step 8: Cache the result
            await self._cache_d30_interpretation(user_id, cache_key, interpretation, chart_data)
            
            logger.info(f"Generated D30 interpretation for user {user_id} (length: {len(interpretation)})")
            return interpretation
            
        except Exception as e:
            logger.error(f"Error generating D30 interpretation for user {user_id}: {str(e)}")
            # Return graceful error message instead of raising
            return f"I apologize, but I'm currently unable to generate your D30 (Trimsamsa) chart interpretation. This could be due to missing birth data or a temporary system issue. Please ensure your birth details are complete and try again later."
    
    def _get_no_data_response(self, user_id: str = None) -> str:
        """
        Return a graceful response when no D30 chart data is available.
        
        Returns:
            Informative message about missing D30 chart data
        """
        return """I apologize, but I don't currently have access to your D30 (Trimsamsa) chart data. 

The D30 chart is crucial for understanding potential challenges, protective measures, and remedial guidance. To generate this interpretation, I need:

1. **Complete birth details**: Date, time, and location of birth
2. **Accurate birth time**: Even a few minutes can significantly affect the D30 chart
3. **Valid birth location**: City/coordinates for precise calculations

Please ensure your birth information is complete and accurate, then try requesting your D30 interpretation again. If you continue to experience issues, please contact support."""

    def _get_invalid_data_response(self, user_id: str = None) -> str:
        """
        Return a graceful response when D30 chart data structure is invalid.
        
        Returns:
            Informative message about data quality issues
        """
        return """I apologize, but there appears to be an issue with your D30 (Trimsamsa) chart data structure. 

This could be due to:
- Incomplete planetary position calculations
- Missing essential astrological data
- System synchronization issues

The D30 chart requires precise planetary positions and house calculations for accurate interpretation. Please try again in a few moments, or contact support if the issue persists."""
    
    def _validate_d30_structure(self, chart_data: Dict[str, Any]) -> bool:
        """
        Validate D30-specific chart structure based on actual AstroEngine format.
        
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
            True if chart structure is valid for D30 interpretation
        """
        try:
            # Check if chart_data is valid
            if not chart_data or not isinstance(chart_data, dict):
                logger.warning("Chart data is None or not a dictionary")
                return False
            
            # Check for ascendant (required)
            ascendant = chart_data.get("ascendant", {})
            if not ascendant or not ascendant.get("sign"):
                logger.warning("Missing D30 ascendant information")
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
                logger.warning(f"Insufficient core planets for D30 analysis. Present: {core_planets_present}")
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
                # Don't fail validation - houses are optional for D30 interpretation
            
            logger.info(f"D30 chart structure validation passed - {len(planetary_positions)} planets, ascendant: {ascendant.get('sign')}")
            return True
            
        except Exception as e:
            logger.error(f"Error validating D30 structure: {str(e)}")
            return False
    
    async def _get_d30_chart_data(self, user_id: str) -> Dict[str, Any]:
        """
        Get D30 chart data following the cache → DB → AstroEngine pattern.
        Returns empty dict if chart cannot be obtained (graceful degradation).
        
        Returns:
            Dictionary containing D30 chart data or empty dict if unavailable
            
        Raises:
            RuntimeError: Only for critical system errors
        """
        try:
                        # Step 1: Check Redis cache for existing D30 chart
            logger.info(f"Checking cache for D30 chart (user: {user_id})")
            try:
                from app.services.cache.redis_service import chart_cache
                cached_chart = await chart_cache.get_chart(user_id, "d30")
                if cached_chart and self._validate_d30_structure(cached_chart):
                    logger.info(f"Retrieved D30 chart from cache for user {user_id}")
                    return cached_chart
            except Exception as e:
                logger.warning(f"Cache access failed for D30 chart: {str(e)}")
            
            # Step 2: Check database for existing D30 chart via Main Astro Server
            logger.info(f"Checking Main Astro Server for D30 chart (user: {user_id})")
            try:
                from app.services.main_astro_server.client import get_main_astro_server_client
                main_astro_client = get_main_astro_server_client()
                db_chart = await main_astro_client.get_chart_data(user_id, "d30")
                if db_chart and self._validate_d30_structure(db_chart):
                    logger.info(f"Retrieved D30 chart from Main Astro Server for user {user_id}")
                    # Try to cache the DB chart for future use
                    try:
                        from app.services.cache.redis_service import chart_cache
                        await chart_cache.set_chart(user_id, "d30", db_chart)
                    except Exception:
                        pass  # Cache failure shouldn't break the flow
                    return db_chart
            except Exception as e:
                logger.warning(f"Main Astro Server access failed for D30 chart: {str(e)}")
            
            # Step 3: Generate new D30 chart from user birth data
            logger.info(f"Generating new D30 chart for user {user_id}")
            try:
                birth_data = await self._get_birth_data_from_user_profile(user_id)
                self._validate_birth_data(birth_data)
                
                # Generate D30 chart using AstroEngine
                from app.services.astro_engine.client import AstroEngineClient
                astro_client = AstroEngineClient()
                raw_chart_data = await astro_client.generate_d30_chart(birth_data)
                
                # Transform AstroEngine format to expected D30 interpreter format
                chart_data = self._transform_astro_engine_d30_format(raw_chart_data)
                
                # Validate generated chart structure
                if not self._validate_d30_structure(chart_data):
                    logger.error("Generated D30 chart has invalid structure")
                    return {}
                
                # Cache the generated chart for immediate future use (but don't store in DB)
                try:
                    from app.services.cache.redis_service import chart_cache
                    await chart_cache.set_chart(user_id, "d30", chart_data)
                except Exception:
                    pass  # Cache failure shouldn't break the flow
                
                logger.info(f"Generated and cached new D30 chart for user {user_id}")
                return chart_data
                
            except Exception as e:
                logger.error(f"Failed to generate D30 chart: {str(e)}")
                return {}
            
        except Exception as e:
            logger.error(f"Critical error in D30 chart data retrieval for user {user_id}: {str(e)}")
            # Return empty dict for graceful degradation
            return {}

    def _transform_astro_engine_d30_format(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Transform AstroEngine D30 response format to the format expected by D30 interpreter.
        
        AstroEngine D30 format:
        {
            "d30_chart": {
                "Ascendant": {"sign": "Taurus", "house": 1, "degree": "7° 15' 19.23\"", ...},
                "Sun": {"sign": "Leo", "house": 4, "degree": "29° 15' 19.23\"", ...},
                ...
            },
            "natal_positions": {...},
            "user_name": "..."
        }
        
        Expected D30 interpreter format:
        {
            "ascendant": {"sign": "Taurus", "house": 1, "degrees": "7° 15' 19.23\"", ...},
            "planetary_positions": {
                "Sun": {"sign": "Leo", "house": 4, "degrees": "29° 15' 19.23\"", ...},
                ...
            }
        }
        
        Args:
            raw_data: Raw response from AstroEngine D30 endpoint
            
        Returns:
            Transformed data in expected D30 interpreter format
        """
        try:
            if not raw_data or not isinstance(raw_data, dict):
                logger.warning("Invalid raw D30 data for transformation")
                return {}
            
            d30_chart = raw_data.get("d30_chart", {})
            if not d30_chart:
                logger.warning("No d30_chart found in AstroEngine response")
                return {}
            
            # Extract Ascendant (with capital A) and convert to ascendant (lowercase)
            ascendant_data = d30_chart.get("Ascendant", {})
            if not ascendant_data:
                logger.warning("No Ascendant found in D30 chart")
                return {}
            
            # Convert 'degree' to 'degrees' for consistency with other interpreters
            ascendant = dict(ascendant_data)
            if "degree" in ascendant:
                ascendant["degrees"] = ascendant.pop("degree")
            
            # Extract planetary positions (exclude Ascendant)
            planetary_positions = {}
            for planet_name, planet_data in d30_chart.items():
                if planet_name != "Ascendant":
                    # Convert 'degree' to 'degrees' for each planet
                    planet_info = dict(planet_data)
                    if "degree" in planet_info:
                        planet_info["degrees"] = planet_info.pop("degree")
                    planetary_positions[planet_name] = planet_info
            
            transformed_data = {
                "ascendant": ascendant,
                "planetary_positions": planetary_positions
            }
            
            logger.info(f"Successfully transformed D30 chart: {len(planetary_positions)} planets, ascendant: {ascendant.get('sign')}")
            return transformed_data
            
        except Exception as e:
            logger.error(f"Error transforming AstroEngine D30 format: {str(e)}")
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
        Get cached D30 interpretation if available.
        
        Args:
            cache_key: Cache key for the interpretation
            
        Returns:
            Cached interpretation string or None
        """
        try:
            print(f"[DEBUG D30] Getting cache key '{cache_key}' for user {user_id}")
            cached_data = await chart_cache.get_chart(user_id, "d30_interpreted")
            print(f"[DEBUG D30] Retrieved cached_data: {bool(cached_data)}")
            if cached_data:
                print(f"[DEBUG D30] Cached data keys: {list(cached_data.keys()) if isinstance(cached_data, dict) else 'not a dict'}")
                if "interpretation" in cached_data:
                    print(f"[DEBUG D30] Found interpretation in cache, length: {len(cached_data['interpretation'])}")
                    return cached_data["interpretation"]
            
            logger.info(f"Cache check for D30 interpretation (user: {user_id}) - No cache found")
            return None
            
        except Exception as e:
            logger.warning(f"Error getting cached D30 interpretation: {str(e)}")
            return None
    
    async def _cache_d30_interpretation(self, user_id: str, cache_key: str, interpretation: str, chart_data: Dict[str, Any]) -> None:
        """
        Cache the D30 interpretation with source chart data.
        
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
            
            await chart_cache.set_chart(user_id, "d30_interpreted", cache_data, ttl=ttl_for_interpretation)
            logger.info(f"Cached D30 interpretation for user {user_id} (length: {len(interpretation)}) with TTL {ttl_for_interpretation}s")
            
        except Exception as e:
            logger.warning(f"Error caching D30 interpretation: {str(e)}")
            # Don't raise - caching failure shouldn't break the interpretation
