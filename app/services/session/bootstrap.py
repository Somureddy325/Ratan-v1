# app/services/session/bootstrap.py

import datetime
import logging
from ..cache.redis_service import chart_cache
from app.services.mini_interpreters.chart_registry import create_interpreter, get_supported_chart_codes
from app.core.errors import NotFoundError
from app.services.main_astro_server.client import get_main_astro_server_client


logger = logging.getLogger(__name__)

async def initialize_session(user_id: str):
    """
    Initialize session by getting only the 6 required interpreter results.
    Only computes what's needed, when needed.
    Stores persistent data for: natal, d9, d10, dashas, astakavarga (NOT transit).
    """
    logger.info(f"Initializing session for user {user_id}")
    
    # Get MainAstroServerClient for all data access
    main_astro_client = get_main_astro_server_client()
    
    # Only handle these 6 interpreters as requested
    required_chart_codes = ["D1", "TRANSIT", "D9", "D10", "DASHAS", "ASTAKAVARGA"]
    
    # Check persistent storage for interpretations (except transit)
    stored_interpretations = {}
    from app.services.supabase.interpreted_charts_service import interpreted_charts_service
    
    # Check database for persistent interpretations (skip transit)
    persistent_chart_types = ["natal", "d9", "d10", "dasha", "astakavarga"]  # Database chart types
    chart_code_mapping = {
        "D1": "natal",
        "D9": "d9", 
        "D10": "d10",
        "DASHAS": "dasha",
        "ASTAKAVARGA": "astakavarga"
    }
    
    for chart_code in required_chart_codes:
        if chart_code == "TRANSIT":
            continue  # Skip transit - always compute fresh
            
        db_chart_type = chart_code_mapping.get(chart_code)
        if db_chart_type:
            try:
                stored_result = await interpreted_charts_service.get_interpretation(
                    user_id=user_id,
                    chart_type=db_chart_type
                )
                if stored_result and stored_result.get('interpretation_data'):
                    interpretation_text = stored_result['interpretation_data'].get('interpretation', '')
                    if interpretation_text:
                        stored_interpretations[chart_code.lower()] = interpretation_text
                        logger.info(f"✅ Found stored {chart_code} interpretation for user {user_id}")
            except Exception as e:
                logger.warning(f"Failed to get stored {chart_code} interpretation: {str(e)}")
    
    # Get user profile for validation
    user_profile = await main_astro_client.get_user_profile(user_id)
    
    # Return immediately with stored interpretations (don't compute all at once)
    logger.info(f"Session initialization complete for user {user_id} - {len(stored_interpretations)} stored interpretations found")
    
    # Final return structure: user profile + stored interpreted strings
    return {
        "user": user_profile,
        "interpretations": stored_interpretations  # Only return what we have stored
    }


# --- Astrology Assistant Conversation Flow ---
async def handle_astrology_conversation(user_id: str, question: str, conversation_id: str = None, conversation_title: str = None, metadata: dict = None) -> dict:
    """
    Handle an astrology conversation using the threaded assistant model.
    - If conversation_id is None, start a new thread with chart context as the first message.
    - If conversation_id is provided, send the question in the existing thread.
    Returns assistant response and conversation/message IDs.
    """
    from app.services.openai.astrology_assistant import start_assistant_thread_with_chart_context, ask_in_thread

    # Get all interpretations from the new structure
    session_data = await initialize_session(user_id)
    interpretations = session_data.get("interpretations", {})
    
    # Extract specific interpretations for compatibility with existing assistant flow
    natal = interpretations.get("d1", "")
    transit = interpretations.get("transit", "")
    dashas = interpretations.get("dashas", "")
    astakavarga = interpretations.get("astakavarga", "")
    
    # Group derived charts for assistant context
    derived = {
        "d2": interpretations.get("d2", ""),
        "d3": interpretations.get("d3", ""),
        "d4": interpretations.get("d4", ""),
        "d7": interpretations.get("d7", ""),
        "d9": interpretations.get("d9", ""),
        "d10": interpretations.get("d10", ""),
        "d12": interpretations.get("d12", ""),
        "d27": interpretations.get("d27", ""),
        "d30": interpretations.get("d30", ""),
        "moon": interpretations.get("moon", ""),
        "bhava": interpretations.get("bhava", "")
    }

    from app.services.supabase.conversations_service import ConversationService
    conv_service = await ConversationService.create()
    if conversation_id is None:
        # --- Race condition mitigation: get-or-create logic ---
        existing_convs = await conv_service.get_user_conversations(user_id)
        conversation = None
        if conversation_title:
            for conv in existing_convs:
                if conv.get("title") == conversation_title:
                    conversation = conv
                    break
                
        if conversation:
            # Found existing conversation, build context for follow-up
            full_interpreted_context = f"""--- D1 NATAL CHART INTERPRETATION ---
{natal}

--- D9 NAVAMSA CHART INTERPRETATION ---
{derived.get('d9', '')}

--- D10 CAREER CHART INTERPRETATION ---
{derived.get('d10', '')}

--- DASHAS CHART INTERPRETATION ---
{dashas}

--- TRANSIT CHART INTERPRETATION ---
{transit}"""
            
            conversation_id_to_use = conversation["id"]
            response_info = await ask_in_thread(
                user_id=user_id,
                conversation_id=conversation_id_to_use,
                question=question,
                full_interpreted_context=full_interpreted_context,  # NEW: Pass context
                metadata=metadata
            )
            return response_info
        else:
            # --- NEW: Consolidate all interpretations into single context (Step 1.2) ---
            full_interpreted_context = f"""--- D1 NATAL CHART INTERPRETATION ---
{natal}

--- D9 NAVAMSA CHART INTERPRETATION ---
{derived.get('d9', '')}

--- D10 CAREER CHART INTERPRETATION ---
{derived.get('d10', '')}

--- D2 WEALTH CHART INTERPRETATION ---
{derived.get('d2', '')}

--- D3 SIBLINGS CHART INTERPRETATION ---
{derived.get('d3', '')}

--- D4 PROPERTY CHART INTERPRETATION ---
{derived.get('d4', '')}

--- D7 CHILDREN CHART INTERPRETATION ---
{derived.get('d7', '')}

--- D12 PARENTS CHART INTERPRETATION ---
{derived.get('d12', '')}

--- D27 STRENGTHS CHART INTERPRETATION ---
{derived.get('d27', '')}

--- D30 MISFORTUNES CHART INTERPRETATION ---
{derived.get('d30', '')}

--- MOON CHART INTERPRETATION ---
{derived.get('moon', '')}

--- BHAVA CHART INTERPRETATION ---
{derived.get('bhava', '')}

--- DASHAS CHART INTERPRETATION ---
{dashas}

--- ASTAKAVARGA CHART INTERPRETATION ---
{astakavarga}

--- TRANSIT CHART INTERPRETATION ---
{transit}"""
            # --- END NEW: Context Consolidation ---
            
            # Start a new thread with chart context and initial question
            thread_info = await start_assistant_thread_with_chart_context(
                user_id=user_id,
                question=question,
                full_interpreted_context=full_interpreted_context,
                conversation_title=conversation_title,
                metadata=metadata
            )
            return {
                "conversation_id": thread_info["conversation_id"],
                "assistant_response": thread_info["assistant_response"],
                "thread_id": thread_info["thread_id"]
            }
    else:
        # --- For follow-up questions, rebuild context to ensure consistency ---
        # Build the same consolidated context as for new conversations
        full_interpreted_context = f"""--- D1 NATAL CHART INTERPRETATION ---
{natal}

--- D9 NAVAMSA CHART INTERPRETATION ---
{derived.get('d9', '')}

--- D10 CAREER CHART INTERPRETATION ---
{derived.get('d10', '')}

--- D2 WEALTH CHART INTERPRETATION ---
{derived.get('d2', '')}

--- D3 SIBLINGS CHART INTERPRETATION ---
{derived.get('d3', '')}

--- D4 PROPERTY CHART INTERPRETATION ---
{derived.get('d4', '')}

--- D7 CHILDREN CHART INTERPRETATION ---
{derived.get('d7', '')}

--- D12 PARENTS CHART INTERPRETATION ---
{derived.get('d12', '')}

--- D27 STRENGTHS CHART INTERPRETATION ---
{derived.get('d27', '')}

--- D30 MISFORTUNES CHART INTERPRETATION ---
{derived.get('d30', '')}

--- MOON CHART INTERPRETATION ---
{derived.get('moon', '')}

--- BHAVA CHART INTERPRETATION ---
{derived.get('bhava', '')}

--- DASHAS CHART INTERPRETATION ---
{dashas}

--- ASTAKAVARGA CHART INTERPRETATION ---
{astakavarga}

--- TRANSIT CHART INTERPRETATION ---
{transit}"""
        
        # --- Thread ownership enforcement ---
        conversation = await conv_service.get_conversation(conversation_id)
        if not conversation:
            import logging
            logging.error(f"Conversation with ID {conversation_id} not found.")
            raise ValueError("Conversation not found.")
        
        # Normalize both user IDs for comparison (strip whitespace, ensure string)
        conversation_user_id = str(conversation.get("user_id", "")).strip()
        current_user_id = str(user_id).strip()
        
        if conversation_user_id != current_user_id:
            import logging
            logging.error(f"Thread ownership violation: user '{current_user_id}' attempted to access conversation {conversation_id} owned by '{conversation_user_id}'.")
            raise PermissionError("Thread does not belong to this user.")
        # Continue conversation in existing thread with full context
        response_info = await ask_in_thread(
            user_id=user_id,
            conversation_id=conversation_id,
            question=question,
            full_interpreted_context=full_interpreted_context,  # NEW: Pass the context
            metadata=metadata
        )
        return response_info