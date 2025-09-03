"""
Dasha Periods Interpreter using Mini LLM
- Supported chart code: "DASHAS"
- Source: Calculated from natal chart (Vimshottari Dasha)
- Expected structure: { current_dasha: {...}, upcoming_dashas: [...], dasha_timeline: [...] }

The Dasha system reveals current and upcoming planetary periods, providing
crucial timing predictions for life events and opportunities in Vedic astrology.
"""
import logging
from typing import Dict, Any, Optional
from datetime import datetime
from .base import BaseMiniInterpreter
from .prompt_builder import build_dasha_prompt, build_system_prompt
from .llm_client import call_gpt4o_mini
from .utils import validate_chart_structure, generate_cache_key
from app.services.supabase.interpreted_charts_service import interpreted_charts_service

logger = logging.getLogger(__name__)

class DashaMiniInterpreter(BaseMiniInterpreter):
    """
    Dasha periods interpreter using GPT-4o mini.
    
    The Dasha system reveals:
    - Current planetary period influences (Mahadasha, Antardasha)
    - Upcoming opportunities and challenges
    - Optimal timing for major life decisions
    - Life event predictions and timing
    
    Note: Dasha interpretations are time-sensitive and NOT cached for interpretations.
    """
    
    async def interpret(self, user_id: str, assistant_id: Optional[str] = None, chart_type: str = "DASHAS") -> str:
        """
        Generate comprehensive Dasha periods interpretation using GPT-4o mini.
        
        The interpretation covers:
        - Current period analysis (Mahadasha and Antardasha effects)
        - Upcoming transitions and new periods
        - Timing predictions for key opportunities
        - Life event forecasting and challenges
        
        Args:
            user_id: The user identifier
            assistant_id: Optional assistant identifier
            chart_type: Chart type identifier (defaults to "DASHAS")
        
        Returns:
            String interpretation of current and upcoming Dasha periods.
            Returns a graceful message if data is unavailable.
            
        Note:
            Dasha interpretations are time-sensitive and not cached.
        """
        try:
            logger.info(f"Starting Dasha interpretation for user {user_id}")
            
            # Step 1: Check InterpretedChartsService first but with time-based expiry for time-sensitive Dasha data
            logger.info(f"Checking InterpretedChartsService for recent dasha interpretation (user: {user_id})")
            try:
                stored_interpretation = await interpreted_charts_service.get_interpretation(
                    user_id=user_id, 
                    chart_type="dasha"
                )
                if stored_interpretation and stored_interpretation.get('interpretation_data'):
                    # Check if interpretation is recent (within 7 days for Dasha due to time-sensitive nature)
                    from datetime import datetime, timedelta
                    created_at = stored_interpretation.get('created_at')
                    if created_at:
                        created_date = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                        if datetime.now() - created_date < timedelta(days=7):
                            interpretation_text = stored_interpretation['interpretation_data'].get('interpretation', '')
                            if interpretation_text:
                                logger.info(f"Found recent dasha interpretation in InterpretedChartsService for user {user_id}")
                                return interpretation_text
                        else:
                            logger.info(f"Found old dasha interpretation, regenerating due to time-sensitive nature")
            except Exception as e:
                logger.warning(f"InterpretedChartsService lookup failed: {str(e)}")
            
            # Note: Dasha interpretations are time-sensitive - Redis cache is skipped
            # Always generate fresh interpretation for current timing
            
            # Step 2: Get current Dasha data (with transformation and filtering)
            dasha_data = await self._get_current_dasha_data(user_id)
            
            # Step 2: Handle empty data gracefully
            if not dasha_data:
                logger.warning(f"No Dasha data available for user {user_id}")
                return self._get_no_data_response()
            
            # Step 3: Validate transformed Dasha structure
            if not self._validate_dasha_structure(dasha_data):
                logger.warning(f"Invalid Dasha data structure for user {user_id}")
                return self._get_invalid_data_response()
            
            # Step 4: Build Dasha-specific prompt with filtered data
            prompt = build_dasha_prompt(dasha_data)
            system_prompt = build_system_prompt()
            
            # Step 5: Get assistant assignment for this user (optional)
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
            
            # Step 6: Call GPT-4o mini with token tracking
            logger.info(f"Calling GPT-4o mini for Dasha interpretation (user: {user_id})")
            interpretation = await call_gpt4o_mini(
                prompt=prompt,
                system_prompt=system_prompt,
                user_id=user_id,
                assistant_id=assigned_assistant_id,  # Use local variable instead of mutated parameter
                chart_type=chart_type
            )
            
            # Store in InterpretedChartsService (even though time-sensitive, for historical record)
            try:
                await self._store_dasha_interpretation(user_id, interpretation, dasha_data)
            except Exception as e:
                logger.warning(f"Failed to store dasha interpretation: {str(e)}")
                # Don't fail the whole process if storage fails
            
            logger.info(f"Generated Dasha interpretation for user {user_id} (length: {len(interpretation)})")
            return interpretation
            
        except Exception as e:
            logger.error(f"Error generating Dasha interpretation for user {user_id}: {str(e)}")
            # Return graceful error message instead of raising
            return f"I apologize, but I'm currently unable to generate your Dasha period interpretation. This could be due to missing birth data or a temporary system issue. Please ensure your birth details are complete and try again later."
    
    async def _store_dasha_interpretation(self, user_id: str, interpretation: str, dasha_data: dict):
        """Store Dasha interpretation in InterpretedChartsService."""
        try:
            interpretation_payload = {
                "dasha_chart": dasha_data or {},
                "interpretation": interpretation,
                "generated_at": datetime.now().isoformat(),
                "interpreter_version": "dasha_2024_v1"
            }
            
            await interpreted_charts_service.store_interpretation(
                user_id=user_id,
                chart_type="dasha",
                interpretation_data=interpretation_payload,
                summary=f"Dasha Periods Analysis ({len(interpretation)} chars)",
                token_count=len(interpretation),
                llm_model="gpt-4o-mini",
                interpreter_version="1.0"
            )
            logger.info(f"Stored dasha interpretation in InterpretedChartsService for user {user_id}")
        except Exception as e:
            logger.error(f"Error storing dasha interpretation: {str(e)}")
            # Don't raise - let interpretation succeed even if storage fails
    
    def _get_no_data_response(self) -> str:
        """
        Return a graceful response when no Dasha data is available.
        
        Returns:
            Informative message about missing Dasha data
        """
        return """I apologize, but I don't currently have access to your Dasha period data. 

Dasha periods are crucial for timing predictions in Vedic astrology, revealing current planetary influences and upcoming opportunities. To generate this interpretation, I need:

1. **Complete birth details**: Date, time, and location of birth
2. **Accurate birth time**: Even a few minutes can significantly affect Dasha calculations
3. **Valid birth location**: City/coordinates for precise astronomical calculations

Please ensure your birth information is complete and accurate, then try requesting your Dasha interpretation again. If you continue to experience issues, please contact support."""

    def _get_invalid_data_response(self) -> str:
        """
        Return a graceful response when Dasha data structure is invalid.
        
        Returns:
            Informative message about data quality issues
        """
        return """I apologize, but there appears to be an issue with your Dasha period data structure. 

This could be due to:
- Incomplete planetary period calculations
- Missing essential timing data
- System synchronization issues

The Dasha system requires precise planetary positions and timing calculations for accurate interpretation. Please try again in a few moments, or contact support if the issue persists."""

    def _validate_dasha_structure(self, dasha_data: Dict[str, Any]) -> bool:
        """
        Validate transformed Dasha-specific data structure.
        
        Expected structure after transformation:
        {
            "current_dasha": {
                "mahadasha": {"planet": "Saturn", "start": "...", "end": "..."},
                "antardasha": {"planet": "Mercury", "start": "...", "end": "..."},
                "pratyantardasha": {"planet": "Jupiter", "start": "...", "end": "..."}
            },
            "dasha_timeline": [
                {"period": "Mahadasha", "planet": "...", "start": "...", "end": "...", "level": 1},
                ...
            ],
            "birth_info": {...}
        }
        
        Args:
            dasha_data: Transformed Dasha data to validate
            
        Returns:
            True if dasha structure is valid for interpretation
        """
        try:
            # Check if dasha_data is valid
            if not dasha_data or not isinstance(dasha_data, dict):
                logger.warning("Dasha data is None or not a dictionary")
                return False
            
            # Check for current_dasha information (required)
            current_dasha = dasha_data.get("current_dasha", {})
            if not current_dasha or not isinstance(current_dasha, dict):
                logger.warning("Missing current_dasha information")
                return False
            
            # Check for at least Mahadasha information in current_dasha
            mahadasha = current_dasha.get("mahadasha", {})
            if not mahadasha or not mahadasha.get("planet"):
                logger.warning("Missing Mahadasha information in current_dasha")
                return False
            
            # Validate Mahadasha has required fields
            required_maha_fields = ["planet", "start", "end"]
            missing_maha_fields = [field for field in required_maha_fields if not mahadasha.get(field)]
            if missing_maha_fields:
                logger.warning(f"Missing Mahadasha fields: {missing_maha_fields}")
                return False
            
            # Check for dasha_timeline (required for timing predictions)
            dasha_timeline = dasha_data.get("dasha_timeline", [])
            if not dasha_timeline or not isinstance(dasha_timeline, list):
                logger.warning("Missing or invalid dasha_timeline structure")
                return False
            
            # Validate timeline has at least some entries
            if len(dasha_timeline) < 1:
                logger.warning("Dasha timeline is empty")
                return False
            
            # Check for basic timeline entry structure
            first_entry = dasha_timeline[0]
            if not isinstance(first_entry, dict) or not first_entry.get("planet"):
                logger.warning("Invalid dasha timeline entry structure")
                return False
            
            # Validate timeline entries have required fields
            required_timeline_fields = ["period", "planet", "start", "end", "level"]
            for i, entry in enumerate(dasha_timeline[:3]):  # Check first 3 entries
                missing_fields = [field for field in required_timeline_fields if not entry.get(field)]
                if missing_fields:
                    logger.warning(f"Timeline entry {i} missing fields: {missing_fields}")
                    return False
            
            # Validate new granular levels if present in timeline
            valid_levels = [1, 2, 3, 4, 5]  # Maha, Antara, Pratya, Sookshma, Pran
            valid_periods = ['Mahadasha', 'Antardasha', 'Pratyantardasha', 'Sookshma', 'Pran']
            
            for i, entry in enumerate(dasha_timeline[:5]):  # Check first 5 entries for granular validation
                level = entry.get('level')
                period = entry.get('period')
                
                if level not in valid_levels:
                    logger.warning(f"Timeline entry {i} has invalid level: {level}")
                    return False
                
                if period not in valid_periods:
                    logger.warning(f"Timeline entry {i} has invalid period: {period}")
                    return False
                
                # Validate level-specific parent planet fields
                if level >= 2 and not entry.get('mahadasha_planet'):
                    logger.warning(f"Timeline entry {i} level {level} missing mahadasha_planet")
                    return False
                
                if level >= 3 and not entry.get('antardasha_planet'):
                    logger.warning(f"Timeline entry {i} level {level} missing antardasha_planet")
                    return False
                
                if level >= 4 and not entry.get('pratyantardasha_planet'):
                    logger.warning(f"Timeline entry {i} level {level} missing pratyantardasha_planet")
                    return False
                
                if level == 5 and not entry.get('sookshma_planet'):
                    logger.warning(f"Timeline entry {i} level {level} missing sookshma_planet")
                    return False
            
            # Check for birth_info (optional but recommended)
            birth_info = dasha_data.get("birth_info", {})
            if birth_info:
                logger.info(f"Birth info included: nakshatra={birth_info.get('nakshatra_at_birth')}")
            
            # Log validation success with details
            antardasha = current_dasha.get("antardasha", {})
            pratyantardasha = current_dasha.get("pratyantardasha", {})
            sookshma_dasha = current_dasha.get("sookshma_dasha", {})
            pran_dasha = current_dasha.get("pran_dasha", {})
            
            logger.info(f"Dasha structure validation passed - Current: {mahadasha.get('planet')} Mahadasha")
            if antardasha.get("planet"):
                logger.info(f"  Antardasha: {antardasha.get('planet')}")
            if pratyantardasha.get("planet"):
                logger.info(f"  Pratyantardasha: {pratyantardasha.get('planet')}")
            if sookshma_dasha.get("planet"):
                logger.info(f"  Sookshma Dasha: {sookshma_dasha.get('planet')}")
            if pran_dasha.get("planet"):
                logger.info(f"  Pran Dasha: {pran_dasha.get('planet')}")
            logger.info(f"  Timeline entries: {len(dasha_timeline)}")
            
            # Validate granular timeline entries
            level_counts = {}
            for entry in dasha_timeline:
                level = entry.get('level', 0)
                period = entry.get('period', 'Unknown')
                level_counts[f"Level {level} ({period})"] = level_counts.get(f"Level {level} ({period})", 0) + 1
            
            logger.info(f"  Timeline breakdown: {dict(level_counts)}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error validating Dasha structure: {str(e)}")
            return False

    async def _get_current_dasha_data(self, user_id: str) -> Dict[str, Any]:
        """
        Get current Dasha data directly from AstroEngine (no caching for time-sensitive data).
        Returns empty dict if data cannot be obtained (graceful degradation).
        
        Args:
            user_id: The user identifier
        
        Returns:
            Dictionary containing current Dasha data or empty dict if unavailable
        """
        try:
            # Note: Dasha data is NOT cached due to time-sensitive nature
            logger.info(f"Generating current Dasha data for user {user_id}")
            
            # Step 1: Get birth data from user profile
            birth_data = await self._get_birth_data_from_user_profile(user_id)
            self._validate_birth_data(birth_data)
            
            # Step 2: Generate Dasha data using AstroEngine
            from app.services.astro_engine.client import AstroEngineClient
            astro_client = AstroEngineClient()
            raw_dasha_data = await astro_client.generate_dashas(birth_data)
            
            # Step 3: Transform raw data to expected format with +-6 months filtering
            transformed_data = self._transform_astro_engine_dasha_format(raw_dasha_data)
            
            # Step 4: Validate transformed data structure
            if not self._validate_dasha_structure(transformed_data):
                logger.error("Generated Dasha data has invalid structure after transformation")
                return {}
            
            logger.info(f"Generated current Dasha data for user {user_id}")
            return transformed_data
            
        except Exception as e:
            logger.warning(f"Failed to generate Dasha data for user {user_id}: {str(e)}")
            return {}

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
        Get cached Dasha interpretation - always returns None as Dasha interpretations are not cached.
        
        Args:
            user_id: The user identifier
            cache_key: Cache key for the interpretation (unused)
        
        Returns:
            Always returns None as Dasha interpretations are time-sensitive and not cached
        """
        logger.info(f"Dasha interpretations are not cached due to time-sensitive nature (user: {user_id})")
        return None

    async def _cache_dasha_interpretation(self, user_id: str, cache_key: str, interpretation: str, dasha_data: Dict[str, Any]) -> None:
        """
        Cache Dasha interpretation - this is a stub as Dasha interpretations are not cached.
        
        Args:
            user_id: The user identifier
            cache_key: Cache key for the interpretation (unused)
            interpretation: The interpretation (not cached)
            dasha_data: The dasha data (not cached)
        """
        logger.info(f"Dasha interpretations are not cached due to time-sensitive nature (user: {user_id})")
        # Intentionally do nothing - Dasha interpretations are not cached

    def _transform_astro_engine_dasha_format(self, raw_dasha_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Transform AstroEngine's complex Dasha response format to the interpreter's expected structure.
        
        Filters the massive Dasha data (400k+ lines) to only include current and upcoming periods
        within +-6 months from current date for efficient LLM processing.
        
        Args:
            raw_dasha_data: Raw response from AstroEngine with mahadashas, moon_longitude, etc.
            
        Returns:
            Transformed dictionary with current_dasha and dasha_timeline for +-6 months
        """
        try:
            from datetime import datetime, timedelta
            from dateutil.parser import parse
            
            logger.info("Transforming AstroEngine Dasha response format for LLM compatibility")
            
            # Get current date for hybrid filtering
            current_date = datetime.now()
            
            # Hybrid approach: ±2 months high precision, +10 months extended context
            high_precision_start = current_date - timedelta(days=60)   # 2 months back
            high_precision_end = current_date + timedelta(days=60)     # 2 months forward
            extended_context_end = current_date + timedelta(days=365)  # 12 months total
            
            logger.info(f"Hybrid filtering - High precision: {high_precision_start.strftime('%Y-%m-%d')} to {high_precision_end.strftime('%Y-%m-%d')}")
            logger.info(f"Extended context: {high_precision_end.strftime('%Y-%m-%d')} to {extended_context_end.strftime('%Y-%m-%d')}")
            
            # Extract mahadashas from raw data
            mahadashas = raw_dasha_data.get('mahadashas', [])
            if not mahadashas:
                logger.warning("No mahadashas found in raw Dasha data")
                return {}
            
            # Find current Mahadasha
            current_mahadasha = None
            for maha in mahadashas:
                maha_start = parse(maha['start_date'])
                maha_end = parse(maha['end_date'])
                if maha_start <= current_date <= maha_end:
                    current_mahadasha = maha
                    break
            
            if not current_mahadasha:
                logger.warning("No active Mahadasha found for current date")
                return {}
            
            logger.info(f"Found current Mahadasha: {current_mahadasha['planet']} ({current_mahadasha['start_date']} - {current_mahadasha['end_date']})")
            
            # Find current Antardasha within current Mahadasha
            current_antardasha = None
            antardashas = current_mahadasha.get('antardashas', [])
            
            for antara in antardashas:
                antara_start = parse(antara['start_date'])
                antara_end = parse(antara['end_date'])
                if antara_start <= current_date <= antara_end:
                    current_antardasha = antara
                    break
            
            if not current_antardasha:
                logger.warning("No active Antardasha found for current date")
                # Use first antardasha as fallback
                current_antardasha = antardashas[0] if antardashas else {}
            
            # Find current Pratyantardasha within current Antardasha
            current_pratyantardasha = None
            pratyantardashas = current_antardasha.get('pratyantardashas', [])
            
            for pratya in pratyantardashas:
                pratya_start = parse(pratya['start_date'])
                pratya_end = parse(pratya['end_date'])
                if pratya_start <= current_date <= pratya_end:
                    current_pratyantardasha = pratya
                    break
            
            if not current_pratyantardasha:
                # Use first pratyantardasha as fallback
                current_pratyantardasha = pratyantardashas[0] if pratyantardashas else {}
            
            # Find current Sookshma Dasha within current Pratyantardasha
            current_sookshma_dasha = None
            sookshma_dashas = current_pratyantardasha.get('sookshma_dashas', [])
            
            for sookshma in sookshma_dashas:
                sookshma_start = parse(sookshma['start_date'])
                sookshma_end = parse(sookshma['end_date'])
                if sookshma_start <= current_date <= sookshma_end:
                    current_sookshma_dasha = sookshma
                    break
            
            if not current_sookshma_dasha:
                # Use first sookshma dasha as fallback
                current_sookshma_dasha = sookshma_dashas[0] if sookshma_dashas else {}
            
            # Find current Pran Dasha within current Sookshma Dasha
            current_pran_dasha = None
            pran_dashas = current_sookshma_dasha.get('pran_dashas', [])
            
            for pran in pran_dashas:
                pran_start = parse(pran['start_date'])
                pran_end = parse(pran['end_date'])
                if pran_start <= current_date <= pran_end:
                    current_pran_dasha = pran
                    break
            
            if not current_pran_dasha:
                # Use first pran dasha as fallback
                current_pran_dasha = pran_dashas[0] if pran_dashas else {}
            
            # Build current_dasha structure
            current_dasha = {
                'mahadasha': {
                    'planet': current_mahadasha['planet'],
                    'start': current_mahadasha['start_date'],
                    'end': current_mahadasha['end_date'],
                    'duration_years': current_mahadasha.get('duration_years', 0)
                }
            }
            
            if current_antardasha:
                current_dasha['antardasha'] = {
                    'planet': current_antardasha['planet'],
                    'start': current_antardasha['start_date'],
                    'end': current_antardasha['end_date'],
                    'duration_years': current_antardasha.get('duration_years', 0)
                }
            
            if current_pratyantardasha:
                current_dasha['pratyantardasha'] = {
                    'planet': current_pratyantardasha['planet'],
                    'start': current_pratyantardasha['start_date'],
                    'end': current_pratyantardasha['end_date'],
                    'duration_days': current_pratyantardasha.get('duration_days', 0)
                }
            
            if current_sookshma_dasha:
                current_dasha['sookshma_dasha'] = {
                    'planet': current_sookshma_dasha['planet'],
                    'start': current_sookshma_dasha['start_date'],
                    'end': current_sookshma_dasha['end_date'],
                    'duration_days': current_sookshma_dasha.get('duration_days', 0)
                }
            
            if current_pran_dasha:
                current_dasha['pran_dasha'] = {
                    'planet': current_pran_dasha['planet'],
                    'start': current_pran_dasha['start_date'],
                    'end': current_pran_dasha['end_date'],
                    'duration_hours': current_pran_dasha.get('duration_hours', 0)
                }
            
            # Build dasha_timeline for +-6 months
            dasha_timeline = []
            
            # Process all Mahadashas for timeline
            for maha in mahadashas:
                maha_start = parse(maha['start_date'])
                maha_end = parse(maha['end_date'])
                
                # Check if Mahadasha overlaps with our extended context window
                if maha_end >= high_precision_start and maha_start <= extended_context_end:
                    
                    # Add Mahadasha to timeline if it starts or ends within window
                    if high_precision_start <= maha_start <= extended_context_end or high_precision_start <= maha_end <= extended_context_end:
                        dasha_timeline.append({
                            'period': 'Mahadasha',
                            'planet': maha['planet'],
                            'start': maha['start_date'],
                            'end': maha['end_date'],
                            'duration_years': maha.get('duration_years', 0),
                            'level': 1
                        })
                    
                    # Process Antardashas within relevant Mahadashas
                    for antara in maha.get('antardashas', []):
                        antara_start = parse(antara['start_date'])
                        antara_end = parse(antara['end_date'])
                        
                        # Add Antardasha if within extended window
                        if high_precision_start <= antara_start <= extended_context_end or high_precision_start <= antara_end <= extended_context_end:
                            dasha_timeline.append({
                                'period': 'Antardasha',
                                'planet': antara['planet'],
                                'start': antara['start_date'],
                                'end': antara['end_date'],
                                'duration_years': antara.get('duration_years', 0),
                                'level': 2,
                                'mahadasha_planet': maha['planet']
                            })
                        
                        # Process Pratyantardashas for current/near periods
                        if antara_start <= current_date <= antara_end or (antara_start >= current_date and antara_start <= extended_context_end):
                            for pratya in antara.get('pratyantardashas', []):
                                pratya_start = parse(pratya['start_date'])
                                pratya_end = parse(pratya['end_date'])
                                
                                # Add Pratyantardasha if within extended window
                                if high_precision_start <= pratya_start <= extended_context_end or high_precision_start <= pratya_end <= extended_context_end:
                                    dasha_timeline.append({
                                        'period': 'Pratyantardasha',
                                        'planet': pratya['planet'],
                                        'start': pratya['start_date'],
                                        'end': pratya['end_date'],
                                        'duration_days': pratya.get('duration_days', 0),
                                        'level': 3,
                                        'mahadasha_planet': maha['planet'],
                                        'antardasha_planet': antara['planet']
                                    })
                                
                                # Process Sookshma Dashas ONLY for high precision window (±2 months)
                                if pratya_start <= current_date <= pratya_end or (pratya_start >= current_date and pratya_start <= high_precision_end):
                                    for sookshma in pratya.get('sookshma_dashas', []):
                                        sookshma_start = parse(sookshma['start_date'])
                                        sookshma_end = parse(sookshma['end_date'])
                                        
                                        # Add Sookshma Dasha ONLY if within high precision window (±2 months)
                                        if high_precision_start <= sookshma_start <= high_precision_end or high_precision_start <= sookshma_end <= high_precision_end:
                                            dasha_timeline.append({
                                                'period': 'Sookshma',
                                                'planet': sookshma['planet'],
                                                'start': sookshma['start_date'],
                                                'end': sookshma['end_date'],
                                                'duration_days': sookshma.get('duration_days', 0),
                                                'level': 4,
                                                'mahadasha_planet': maha['planet'],
                                                'antardasha_planet': antara['planet'],
                                                'pratyantardasha_planet': pratya['planet']
                                            })
                                        
                                        # Process Pran Dashas for current periods only (to avoid token explosion)
                                        if sookshma_start <= current_date <= sookshma_end:
                                            for pran in sookshma.get('pran_dashas', []):
                                                pran_start = parse(pran['start_date'])
                                                pran_end = parse(pran['end_date'])
                                                
                                                # Add Pran Dasha only if within 1-month window (more restrictive)
                                                one_month_ago = current_date - timedelta(days=30)
                                                one_month_ahead = current_date + timedelta(days=30)
                                                
                                                if one_month_ago <= pran_start <= one_month_ahead or one_month_ago <= pran_end <= one_month_ahead:
                                                    dasha_timeline.append({
                                                        'period': 'Pran',
                                                        'planet': pran['planet'],
                                                        'start': pran['start_date'],
                                                        'end': pran['end_date'],
                                                        'duration_hours': pran.get('duration_hours', 0),
                                                        'level': 5,
                                                        'mahadasha_planet': maha['planet'],
                                                        'antardasha_planet': antara['planet'],
                                                        'pratyantardasha_planet': pratya['planet'],
                                                        'sookshma_planet': sookshma['planet']
                                                    })
            
            # Sort timeline by start date
            dasha_timeline.sort(key=lambda x: parse(x['start']))
            
            # Add birth nakshatra and moon position for context
            birth_info = {
                'nakshatra_at_birth': raw_dasha_data.get('nakshatra_at_birth'),
                'moon_longitude': raw_dasha_data.get('moon_longitude'),
                'user_name': raw_dasha_data.get('user_name')
            }
            
            transformed_data = {
                'current_dasha': current_dasha,
                'dasha_timeline': dasha_timeline,
                'birth_info': birth_info
            }
            
            logger.info(f"Successfully transformed Dasha data with hybrid approach: Current {current_dasha['mahadasha']['planet']} Mahadasha, {len(dasha_timeline)} timeline entries (Sookshma for ±2 months, Pratyantardasha for extended context)")
            
            return transformed_data
            
        except Exception as e:
            logger.error(f"Error transforming Dasha data: {str(e)}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
            return {}
