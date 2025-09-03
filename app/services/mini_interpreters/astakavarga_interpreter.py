"""
Astakavarga interpreter using Mini LLM
- Supported chart code: "ASTAKAVARGA"
- Source: Calculated from natal chart (Ashtaka Varga points)
- Expected structure: { ascendant: {...}, planetary_positions: {...}, astakavarga_scores: {...} }

The Astakavarga system is a quantitative approach in Vedic astrology that assigns
numerical values to assess planetary strength and predict favorable/unfavorable periods.
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime
from .base import BaseMiniInterpreter
from .prompt_builder import build_astakavarga_prompt, build_system_prompt
from .llm_client import call_gpt4o_mini
from .utils import validate_chart_structure, generate_cache_key
from app.services.supabase.interpreted_charts_service import interpreted_charts_service

logger = logging.getLogger(__name__)

class AstakavargaMiniInterpreter(BaseMiniInterpreter):
    """
    Astakavarga interpreter using GPT-4o mini.
    
    The Astakavarga system reveals:
    - Planetary strength through numerical scoring
    - Life area potential and success probability
    - Timing predictions based on numerical patterns
    - Balance analysis and remedial priorities
    
    This interpreter provides AI-powered analysis of Astakavarga charts using
    GPT-4o mini with specialized prompts for quantitative astrological insights.
    """
    
    async def interpret(self, user_id: str, assistant_id: Optional[str] = None, chart_type: str = "ASTAKAVARGA") -> str:
        """
        Generate comprehensive Astakavarga interpretation using GPT-4o mini.
        
        The interpretation covers:
        - Planetary strength assessment through numerical scoring
        - Life area potential and success probability analysis
        - Timing predictions based on Astakavarga patterns
        - Balance analysis and remedial recommendations
        
        Args:
            user_id: The user identifier
            assistant_id: Optional assistant identifier
            chart_type: Chart type identifier (defaults to "ASTAKAVARGA")
        
        Returns:
            String interpretation of the Astakavarga chart focused on planetary
            strength, life balance, and timing predictions.
            Returns a graceful message if chart data is unavailable.
            
        Raises:
            RuntimeError: Only for critical system failures
        """
        try:
            logger.info(f"Starting Astakavarga interpretation for user {user_id}")
            
            # Step 1: Check InterpretedChartsService for existing interpretation
            try:
                stored_interpretation = await interpreted_charts_service.get_interpretation(
                    user_id=user_id,
                    chart_type="astakavarga"
                )
                if stored_interpretation and stored_interpretation.get('interpretation_data'):
                    interpretation_text = stored_interpretation['interpretation_data'].get('interpretation', '')
                    if interpretation_text:
                        logger.info(f"Found stored Astakavarga interpretation for user {user_id}")
                        return interpretation_text
            except Exception as e:
                logger.warning(f"Failed to retrieve stored Astakavarga interpretation: {str(e)}")
            
            # # Step 2: Check Redis cache if database lookup failed (COMMENTED OUT)
            # cache_key = generate_cache_key(user_id, chart_type.lower())
            # cached_result = await self._get_cached_interpretation(user_id, cache_key)
            # if cached_result:
            #     logger.info(f"Returning cached Astakavarga interpretation for user {user_id}")
            #     return cached_result
            
            # Step 3: Get Astakavarga chart data
            chart_data = await self._get_astakavarga_chart_data(user_id)
            
            # Step 3: Handle empty chart data gracefully
            if not chart_data:
                logger.warning(f"No Astakavarga chart data available for user {user_id}")
                return self._get_no_data_response()
            
            # Step 4: Validate Astakavarga chart structure
            if not self._validate_astakavarga_structure(chart_data):
                logger.warning(f"Invalid Astakavarga chart structure for user {user_id}")
                return self._get_invalid_data_response()
            
            # Step 5: Build Astakavarga-specific prompt
            prompt = build_astakavarga_prompt(chart_data)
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
            logger.info(f"Calling GPT-4o mini for Astakavarga interpretation (user: {user_id})")
            interpretation = await call_gpt4o_mini(
                prompt=prompt,
                system_prompt=system_prompt,
                user_id=user_id,
                assistant_id=assigned_assistant_id,  # Use local variable instead of mutated parameter
                chart_type=chart_type
            )
            
            # Step 8: Store in persistent storage only (no Redis cache)
            try:
                await self._store_interpretation_persistent_only(user_id, interpretation, chart_data)
            except Exception as e:
                logger.warning(f"Failed to store Astakavarga interpretation in database: {str(e)}")
            
            # await self._cache_astakavarga_interpretation(user_id, cache_key, interpretation, chart_data)  # COMMENTED OUT
            
            logger.info(f"Generated Astakavarga interpretation for user {user_id} (length: {len(interpretation)})")
            return interpretation
            
        except Exception as e:
            logger.error(f"Error generating Astakavarga interpretation for user {user_id}: {str(e)}")
            # Return graceful error message instead of raising
            return f"I apologize, but I'm currently unable to generate your Astakavarga chart interpretation. This could be due to missing birth data or a temporary system issue. Please ensure your birth details are complete and try again later."

    async def _store_interpretation_persistent_only(self, user_id: str, interpretation: str, chart_data: dict = None):
        """Store Astakavarga interpretation in persistent storage only (no Redis cache)"""
        try:
            interpretation_payload = {
                "astakavarga_chart": chart_data.get("astakavarga_chart", {}) if chart_data else {},
                "interpretation": interpretation,
                "generated_at": datetime.now().isoformat(),
                "interpreter_version": "astakavarga_2024_v1"
            }
            
            await interpreted_charts_service.store_interpretation(
                user_id=user_id,
                chart_type="astakavarga",
                interpretation_data=interpretation_payload,
                summary=f"Astakavarga Chart Analysis ({len(interpretation)} chars)",
                token_count=len(interpretation),
                llm_model="gpt-4o-mini",
                interpreter_version="1.0"
            )
            logger.info(f"Stored astakavarga interpretation in InterpretedChartsService for user {user_id}")
        except Exception as e:
            logger.error(f"Error storing astakavarga interpretation: {str(e)}")
            # Don't raise - let interpretation succeed even if storage fails

    def _get_no_data_response(self) -> str:
        """
        Return a graceful response when no Astakavarga chart data is available.
        
        Returns:
            Informative message about missing Astakavarga chart data
        """
        return """I apologize, but I don't currently have access to your Astakavarga chart data. 

The Astakavarga system is crucial for understanding planetary strength through numerical scoring and timing predictions. To generate this interpretation, I need:

1. **Complete birth details**: Date, time, and location of birth
2. **Accurate birth time**: Even a few minutes can significantly affect the calculations
3. **Valid birth location**: City/coordinates for precise astronomical calculations

Please ensure your birth information is complete and accurate, then try requesting your Astakavarga interpretation again. If you continue to experience issues, please contact support."""

    def _get_invalid_data_response(self) -> str:
        """
        Return a graceful response when Astakavarga chart data structure is invalid.
        
        Returns:
            Informative message about data quality issues
        """
        return """I apologize, but there appears to be an issue with your Astakavarga chart data structure. 

This could be due to:
- Incomplete planetary strength calculations
- Missing essential numerical scoring data
- System synchronization issues

The Astakavarga system requires precise planetary positions and numerical calculations for accurate interpretation. Please try again in a few moments, or contact support if the issue persists."""

    async def _get_astakavarga_chart_data(self, user_id: str) -> Dict[str, Any]:
        """
        Get Astakavarga chart data following the cache → AstroEngine pattern.
        Returns empty dict if chart cannot be obtained (graceful degradation).
        
        Args:
            user_id: The user identifier
        
        Returns:
            Dictionary containing Astakavarga chart data or empty dict if unavailable
        """
        try:
            # Step 1: Check Redis cache for existing Astakavarga chart
            logger.info(f"Checking cache for Astakavarga chart (user: {user_id})")
            try:
                from app.services.cache.redis_service import chart_cache
                cached_chart = await chart_cache.get_chart(user_id, "astakavarga")
                if cached_chart and self._validate_astakavarga_structure(cached_chart):
                    logger.info(f"Retrieved Astakavarga chart from cache for user {user_id}")
                    return cached_chart
            except Exception as e:
                logger.warning(f"Cache access failed for Astakavarga chart: {str(e)}")
            
            # Step 2: Generate new Astakavarga chart from user birth data
            logger.info(f"Generating new Astakavarga chart for user {user_id}")
            try:
                birth_data = await self._get_birth_data_from_user_profile(user_id)
                self._validate_birth_data(birth_data)
                
                # Generate Astakavarga chart using AstroEngine
                from app.services.astro_engine.client import AstroEngineClient
                astro_client = AstroEngineClient()
                raw_chart_data = await astro_client.generate_astakavarga(birth_data)
                
                # Transform AstroEngine response to expected format
                chart_data = self._transform_astro_engine_astakavarga_format(raw_chart_data)
                
                # Validate transformed chart structure
                if not self._validate_astakavarga_structure(chart_data):
                    logger.error("Generated Astakavarga chart has invalid structure after transformation")
                    return {}
                
                # Cache the transformed chart for immediate future use
                try:
                    from app.services.cache.redis_service import chart_cache
                    await chart_cache.set_chart(user_id, "astakavarga", chart_data)
                except Exception:
                    pass  # Cache failure shouldn't break the flow
                
                logger.info(f"Generated and cached new Astakavarga chart for user {user_id}")
                return chart_data
                
            except Exception as e:
                logger.warning(f"Failed to generate Astakavarga chart for user {user_id}: {str(e)}")
                return {}
            
        except Exception as e:
            logger.error(f"Critical error in _get_astakavarga_chart_data for user {user_id}: {str(e)}")
            return {}

    def _transform_astro_engine_astakavarga_format(self, raw_chart_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Transform AstroEngine's Astakavarga response format to the interpreter's expected structure.
        
        AstroEngine format:
        {
            "ascendant": {"degrees": "1° 12' 31\"", "sign": "Pisces"},
            "planetary_positions": {"Sun": {"degrees": "6° 4' 3\"", "sign": "Cancer"}, ...},
            "bhinnashtakavarga": {"Sun": {"Aries": 5, "Taurus": 5, ...}, ...},
            "sarvashtakavarga": {"houses": {"House 1": 24, ...}, "signs": {"Aries": 30, ...}, ...}
        }
        
        Expected format:
        {
            "ascendant": {"sign": "pisces", "degrees": "1° 12' 31\"", "house": 1},
            "planetary_positions": {"Sun": {"sign": "cancer", "degrees": "6° 4' 3\"", "house": 5}, ...},
            "astakavarga_scores": {"bhinnashtakavarga": {...}, "sarvashtakavarga": {...}}
        }
        
        Args:
            raw_chart_data: Raw chart data from AstroEngine
            
        Returns:
            Transformed chart data in expected format
        """
        try:
            if not raw_chart_data or not isinstance(raw_chart_data, dict):
                logger.error("Invalid raw chart data for transformation")
                return {}
            
            transformed_data = {}
            
            # Transform ascendant
            if "ascendant" in raw_chart_data:
                raw_ascendant = raw_chart_data["ascendant"]
                transformed_data["ascendant"] = {
                    "sign": raw_ascendant.get("sign", "").lower(),
                    "degrees": raw_ascendant.get("degrees", ""),
                    "house": 1  # Ascendant is always in the 1st house
                }
            
            # Transform planetary positions
            if "planetary_positions" in raw_chart_data:
                transformed_planets = {}
                raw_planets = raw_chart_data["planetary_positions"]
                
                for planet, planet_data in raw_planets.items():
                    if isinstance(planet_data, dict):
                        transformed_planets[planet] = {
                            "sign": planet_data.get("sign", "").lower(),
                            "degrees": planet_data.get("degrees", ""),
                            "house": self._calculate_house_from_sign_and_ascendant(
                                planet_data.get("sign", ""), 
                                raw_chart_data.get("ascendant", {}).get("sign", "")
                            )
                        }
                
                transformed_data["planetary_positions"] = transformed_planets
            
            # Transform Astakavarga scores (the key differentiator)
            astakavarga_scores = {}
            
            # Include bhinnashtakavarga (planet-wise scores)
            if "bhinnashtakavarga" in raw_chart_data:
                astakavarga_scores["bhinnashtakavarga"] = raw_chart_data["bhinnashtakavarga"]
            
            # Include sarvashtakavarga (combined scores)
            if "sarvashtakavarga" in raw_chart_data:
                astakavarga_scores["sarvashtakavarga"] = raw_chart_data["sarvashtakavarga"]
            
            transformed_data["astakavarga_scores"] = astakavarga_scores
            
            # Preserve additional metadata
            if "birth_details" in raw_chart_data:
                transformed_data["birth_details"] = raw_chart_data["birth_details"]
            if "user_name" in raw_chart_data:
                transformed_data["user_name"] = raw_chart_data["user_name"]
            if "notes" in raw_chart_data:
                transformed_data["notes"] = raw_chart_data["notes"]
            
            logger.info(f"Successfully transformed Astakavarga chart data: {len(transformed_data.get('planetary_positions', {}))} planets, astakavarga scores included")
            return transformed_data
            
        except Exception as e:
            logger.error(f"Error transforming AstroEngine Astakavarga format: {str(e)}")
            return {}

    def _calculate_house_from_sign_and_ascendant(self, planet_sign: str, ascendant_sign: str) -> int:
        """
        Calculate house position based on sign and ascendant sign.
        
        Args:
            planet_sign: The sign where the planet is located
            ascendant_sign: The ascendant sign
            
        Returns:
            House number (1-12)
        """
        signs = ["aries", "taurus", "gemini", "cancer", "leo", "virgo", 
                "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces"]
        
        try:
            planet_sign_lower = planet_sign.lower()
            ascendant_sign_lower = ascendant_sign.lower()
            
            if planet_sign_lower in signs and ascendant_sign_lower in signs:
                planet_index = signs.index(planet_sign_lower)
                ascendant_index = signs.index(ascendant_sign_lower)
                
                # Calculate house (1-12)
                house = ((planet_index - ascendant_index) % 12) + 1
                return house
            else:
                return 1  # Default to 1st house if calculation fails
        except Exception:
            return 1  # Default to 1st house if calculation fails

    def _validate_astakavarga_structure(self, chart_data: Dict[str, Any]) -> bool:
        """
        Validate Astakavarga-specific chart structure based on actual AstroEngine format.
        
        Expected structure:
        {
            "ascendant": {"sign": "Aries", "degrees": "10° 20' 0.00\"", "house": 1},
            "planetary_positions": {
                "Sun": {"sign": "Leo", "degrees": "15° 30' 0.00\"", "house": 5},
                "Moon": {...}, ...
            },
            "astakavarga_scores": {
                "sarvashtakavarga": {...},
                "bhinnashtakavarga": {...}
            }
        }
        
        Args:
            chart_data: Chart data to validate
            
        Returns:
            True if chart structure is valid for Astakavarga interpretation
        """
        try:
            # Check if chart_data is valid
            if not chart_data or not isinstance(chart_data, dict):
                logger.warning("Chart data is None or not a dictionary")
                return False
            
            # Check for ascendant (required)
            ascendant = chart_data.get("ascendant", {})
            if not ascendant or not ascendant.get("sign"):
                logger.warning("Missing Astakavarga ascendant information")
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
                logger.warning(f"Insufficient core planets for Astakavarga analysis. Present: {core_planets_present}")
                return False
            
            # Check for Astakavarga-specific data (key differentiator from other charts)
            astakavarga_scores = chart_data.get("astakavarga_scores", {})
            if not astakavarga_scores or not isinstance(astakavarga_scores, dict):
                logger.warning("Missing or invalid astakavarga_scores structure")
                return False
            
            # Check for either sarvashtakavarga or bhinnashtakavarga data
            has_sarva = astakavarga_scores.get("sarvashtakavarga")
            has_bhinna = astakavarga_scores.get("bhinnashtakavarga")
            
            if not has_sarva and not has_bhinna:
                logger.warning("Missing both sarvashtakavarga and bhinnashtakavarga data")
                return False
            
            # Additional validation for Astakavarga score structure
            if has_sarva and isinstance(has_sarva, dict):
                # Sarvashtakavarga should have houses, signs, or similar scoring data
                expected_sarva_keys = ["houses", "signs", "matrix_table"]
                sarva_keys_present = [key for key in expected_sarva_keys if key in has_sarva]
                if not sarva_keys_present:
                    logger.warning(f"Sarvashtakavarga missing expected keys. Found: {list(has_sarva.keys())}")
                    return False
            
            if has_bhinna and isinstance(has_bhinna, dict):
                # Bhinnashtakavarga should have planet-wise scoring data
                planet_scores = [key for key in has_bhinna.keys() if key in core_planets]
                if len(planet_scores) < 5:  # At least 5 planets should have scores
                    logger.warning(f"Bhinnashtakavarga has insufficient planet scores. Found: {planet_scores}")
                    return False
            
            logger.info(f"Astakavarga chart structure validation passed - {len(core_planets_present)} planets, astakavarga scores: sarva={bool(has_sarva)}, bhinna={bool(has_bhinna)}")
            return True
            
        except Exception as e:
            logger.error(f"Error validating Astakavarga chart structure: {str(e)}")
            return False

    def _validate_birth_data(self, birth_data: Dict[str, Any]) -> None:
        """
        Validate birth data structure for AstroEngine compatibility.
        
        Args:
            birth_data: Birth data dictionary to validate
            
        Raises:
            ValueError: If birth data is invalid or incomplete
        """
        if not birth_data or not isinstance(birth_data, dict):
            raise ValueError("Birth data must be a non-empty dictionary")
        
        required_fields = ["user_name", "birth_date", "birth_time", "latitude", "longitude", "timezone_offset"]
        missing_fields = [field for field in required_fields if not birth_data.get(field)]
        
        if missing_fields:
            raise ValueError(f"Missing required birth data fields: {', '.join(missing_fields)}")
        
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
            
        except Exception as e:
            logger.error(f"Failed to get birth data for user {user_id}: {str(e)}")
            raise

    async def _get_cached_interpretation(self, user_id: str, cache_key: str) -> Optional[str]:
        """
        Get cached Astakavarga interpretation if available.
        
        Args:
            user_id: The user identifier
            cache_key: Cache key for the interpretation
        
        Returns:
            Cached interpretation string or None if not found
        """
        try:
            from app.services.cache.redis_service import chart_cache
            cached_data = await chart_cache.get_chart(user_id, f"astakavarga_interpreted")
            
            if cached_data and isinstance(cached_data, dict):
                interpretation = cached_data.get("interpretation")
                if interpretation:
                    logger.info(f"Retrieved cached Astakavarga interpretation for user {user_id}")
                    return interpretation
            
            return None
        except Exception as e:
            logger.warning(f"Failed to get cached Astakavarga interpretation for user {user_id}: {str(e)}")
            return None

    async def _cache_astakavarga_interpretation(self, user_id: str, cache_key: str, interpretation: str, chart_data: Dict[str, Any]) -> None:
        """
        Cache the Astakavarga interpretation for future use.
        
        Args:
            user_id: The user identifier
            cache_key: Cache key for the interpretation
            interpretation: The interpretation to cache
            chart_data: The chart data used for interpretation
        """
        try:
            from datetime import datetime
            from app.services.cache.redis_service import chart_cache
            
            cache_data = {
                "interpretation": interpretation,
                "generated_at": datetime.now().isoformat(),
                "chart_type": "astakavarga",
                "user_id": user_id
            }
            
            await chart_cache.set_chart(user_id, "astakavarga_interpreted", cache_data)
            logger.info(f"Cached Astakavarga interpretation for user {user_id}")
            
        except Exception as e:
            logger.warning(f"Failed to cache Astakavarga interpretation for user {user_id}: {str(e)}")
            # Don't raise - caching failure shouldn't break the interpretation flow
