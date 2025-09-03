import logging
import asyncio
from typing import Dict, Any
from .connection_manager import get_connection_manager
from app.services.session.bootstrap import handle_astrology_conversation
import uuid
import time

logger = logging.getLogger(__name__)

def convert_uuids(obj):
    if isinstance(obj, dict):
        return {k: convert_uuids(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_uuids(i) for i in obj]
    elif isinstance(obj, uuid.UUID):
        return str(obj)
    else:
        return obj

class MessageHandler:
    """
    Handler for WebSocket messages for astrology assistant (single-message, not streaming)
    PHASE 1 ENHANCEMENT: Added concurrent task processing to prevent blocking
    """
    def __init__(self, connection_manager=None):
        # Use passed connection manager or create new one (for backward compatibility)
        self.connection_manager = connection_manager or get_connection_manager()
        # PHASE 1 ADDITION: Track active tasks per user to enable concurrency
        self.active_tasks: Dict[str, asyncio.Task] = {}

    async def handle_message(self, user_id: str, message_data: Dict[str, Any]) -> None:
        """
        PHASE 1 CRITICAL FIX: Use asyncio.create_task for concurrent processing instead of blocking await
        """
        try:
            # PHASE 1 FIX: Cancel any existing task for this user (new message overwrites old)
            if user_id in self.active_tasks:
                existing_task = self.active_tasks[user_id]
                if not existing_task.done():
                    logger.info(f"[PHASE1] Cancelling previous processing task for user {user_id}")
                    existing_task.cancel()
                    try:
                        await existing_task
                    except asyncio.CancelledError:
                        pass  # Expected when cancelling
            
            # PHASE 1 CRITICAL FIX: Create concurrent task instead of blocking await
            task_name = f"process_user_{user_id}_{int(time.time())}"
            logger.info(f"[PHASE1] Creating concurrent task: {task_name}")
            
            # Create task for concurrent processing - THIS IS THE KEY FIX
            task = asyncio.create_task(
                self._process_user_message_async(user_id, message_data),
                name=task_name
            )
            
            # Store task reference for potential cancellation
            self.active_tasks[user_id] = task
            
            # PHASE 1 CRITICAL: DO NOT AWAIT HERE - Let it run concurrently!
            # This allows multiple users to be processed simultaneously
            logger.info(f"[PHASE1] Task {task_name} started - processing concurrently with other users")
            
        except Exception as e:
            logger.error(f"[PHASE1] Error creating concurrent task for user {user_id}: {str(e)}")
            await self.connection_manager.send_message(
                user_id,
                "error",
                {"message": f"Failed to start processing: {str(e)}"}
            )

    async def _process_user_message_async(self, user_id: str, message_data: Dict[str, Any]) -> None:
        """
        PHASE 1 NEW METHOD: Async processing that doesn't block other users
        """
        try:
            from app.services.session.bootstrap import initialize_session
            from app.services.openai.astrology_assistant import start_assistant_thread_with_chart_context

            logger.info(f"[PHASE1-ASYNC] Processing message for user {user_id}: {message_data}")
            question = message_data.get("question")
            if question is None:
                question = message_data.get("message")
                logger.info(f"[PHASE1-ASYNC] Fallback: extracted question from 'message': {question}")
            thread_id = message_data.get("thread_id")
            conversation_id = message_data.get("conversation_id")
            logger.info(f"[PHASE1-ASYNC] User {user_id} - Question: {question}, Thread: {thread_id}, Conv: {conversation_id}")
            
            if question is None:
                logger.error(f"[PHASE1-ASYNC] No question found for user {user_id}")
                await self.connection_manager.send_message(
                    user_id,
                    "error",
                    {"message": "No user question or message found in request."}
                )
                return
            question = str(question)  # Guarantee string type

            # OPTIMIZATION: Handle simple test messages without expensive computation
            if question.lower() in ["ping", "test", "hello", "hi"]:
                logger.info(f"[PHASE1-ASYNC] Test message '{question}' from user {user_id}")
                await self.connection_manager.send_message(
                    user_id,
                    "message",
                    {"reply": f"I'm here to help you with any astrological guidance you might need! What would you like to know about your chart, planetary influences, or life's journey? 🌟 Let's dive into the cosmic insights together!"}
                )
                return

            # Check if this is the first question in a new thread (requires chart context)
            is_new_thread = thread_id is None
            
            if is_new_thread:
                logger.info(f"[PHASE1-ASYNC] New thread for user {user_id} - initializing chart context")
                # Get chart context for user - Only for NEW threads
                session_data = await initialize_session(user_id)
                
                # SAFE: Check if session_data is None before calling .get()
                if session_data is None:
                    logger.error(f"[WebSocket] initialize_session returned None for user_id={user_id}")
                    await self.connection_manager.send_message(
                        user_id,
                        "error",
                        {"message": "Failed to initialize user session. Please try again."}
                    )
                    return
                
                # --- CHART CONTEXT BUILDING (ONLY FOR NEW THREADS) ---
                stored_interpretations = session_data.get("interpretations", {})
                
                # Required chart types for the 6 interpreters
                required_charts = {
                    "d1": "natal",      # D1 -> natal interpreter
                    "transit": None,    # Always compute fresh (not stored)
                    "d9": "d9",         # D9 -> d9 interpreter  
                    "d10": "d10",       # D10 -> d10 interpreter
                    "dashas": "dasha",  # DASHAS -> dasha interpreter
                    "astakavarga": "astakavarga"  # ASTAKAVARGA -> astakavarga interpreter
                }
                
                # Compute missing interpretations on-demand (ONLY FOR NEW THREADS)
                from app.services.mini_interpreters.chart_registry import create_interpreter
                
                final_interpretations = {}
                
                for chart_key, interpreter_type in required_charts.items():
                    if chart_key in stored_interpretations:
                        # Use stored interpretation
                        final_interpretations[chart_key] = stored_interpretations[chart_key]
                        logger.info(f"✅ Using stored {chart_key} interpretation for user {user_id}")
                    else:
                        # Compute missing interpretation (ONLY FOR NEW THREADS)
                        try:
                            logger.info(f"🔄 Computing missing {chart_key} interpretation for NEW THREAD user {user_id}")
                            
                            if chart_key == "transit":
                                # Transit: always compute fresh, don't store
                                interpreter = create_interpreter("TRANSIT")
                                if interpreter:
                                    interpretation = await interpreter.interpret(user_id=user_id, chart_type="TRANSIT")
                                    final_interpretations[chart_key] = interpretation
                                else:
                                    final_interpretations[chart_key] = "Transit interpretation not available"
                            else:
                                # Persistent charts: compute and store
                                chart_code_map = {"d1": "D1", "d9": "D9", "d10": "D10", "dashas": "DASHAS", "astakavarga": "ASTAKAVARGA"}
                                chart_code = chart_code_map.get(chart_key)
                                
                                if chart_code:
                                    interpreter = create_interpreter(chart_code)
                                    if interpreter:
                                        interpretation = await interpreter.interpret(user_id=user_id, chart_type=chart_code)
                                        final_interpretations[chart_key] = interpretation
                                    else:
                                        final_interpretations[chart_key] = f"{chart_key} interpretation not available"
                                else:
                                    final_interpretations[chart_key] = f"Unknown chart type: {chart_key}"
                                    
                        except Exception as e:
                            logger.error(f"❌ Failed to compute {chart_key} interpretation: {str(e)}")
                            final_interpretations[chart_key] = f"Error computing {chart_key} interpretation: {str(e)}"

                # Build consolidated context from the 6 interpretations
                context_parts = []
                for chart_key, interpretation_text in final_interpretations.items():
                    if interpretation_text and isinstance(interpretation_text, str):
                        context_parts.append(f"--- {chart_key.upper()} CHART INTERPRETATION ---\n{interpretation_text}")

                full_interpreted_context_string = "\n\n".join(context_parts)
                if not full_interpreted_context_string:
                    logger.warning(f"[WebSocket] Empty consolidated context for user {user_id}")
                    full_interpreted_context_string = "No astrological chart interpretations available."

                logger.info(f"[WebSocket] Consolidated interpretation context length for assistant: {len(full_interpreted_context_string)} chars.")
                # --- END CHART CONTEXT BUILDING ---
            else:
                logger.info(f"[WebSocket] Existing thread {thread_id} for user {user_id} - skipping chart context generation")
                # For existing threads, no chart context needed (already in OpenAI thread)
                full_interpreted_context_string = None
            # --- END OPTIMIZED CONTEXT HANDLING ---

            # PHASE 1 CRITICAL FIX: This await is now in a separate async task, so it doesn't block other users
            logger.info(f"[PHASE1-ASYNC] Calling OpenAI assistant for user {user_id}")
            response_info = await start_assistant_thread_with_chart_context(
                user_id=user_id,
                question=question,
                full_interpreted_context=full_interpreted_context_string,
                thread_id=thread_id,
                conversation_id=conversation_id
            )
            logger.info(f"[PHASE1-ASYNC] Assistant response received for user {user_id}: {response_info}")
            
            if response_info is None:
                logger.error(f"[PHASE1-ASYNC] OpenAI assistant returned None for user {user_id}")
                await self.connection_manager.send_message(
                    user_id,
                    "error",
                    {"message": "Failed to get assistant response. Please try again."}
                )
                return
            
            # Extract response data
            reply = response_info.get('assistant_response')
            thread_id_resp = response_info.get('thread_id')
            conversation_id_resp = response_info.get('conversation_id')
            logger.info(f"[PHASE1-ASYNC] Sending response to user {user_id}: reply_length={len(str(reply)) if reply else 0}")
            
            if not reply or str(reply).strip() == "":
                logger.warning(f"[PHASE1-ASYNC] Empty assistant response for user {user_id}")
                
            await self.connection_manager.send_message(
                user_id,
                "assistant_response",
                {
                    "reply": reply,
                    "thread_id": thread_id_resp,
                    "conversation_id": str(conversation_id_resp) if conversation_id_resp is not None else None,
                    "assistant_id": response_info.get("assistant_id"),
                    "processing_mode": "phase1_async_concurrent"  # Debug info
                }
            )
            
            logger.info(f"[PHASE1-ASYNC] Successfully completed processing for user {user_id}")
            
        except asyncio.CancelledError:
            logger.info(f"[PHASE1-ASYNC] Task cancelled for user {user_id}")
            # Don't send error message for cancelled tasks
            
        except Exception as e:
            logger.error(f"[PHASE1-ASYNC] Error processing user {user_id}: {str(e)}")
            await self.connection_manager.send_message(
                user_id,
                "error",
                {"message": str(e)}
            )
        finally:
            # Clean up task reference
            if user_id in self.active_tasks:
                del self.active_tasks[user_id]

# Factory pattern - returns new instance each time (Phase 3: Remove singleton for scalability)
def get_message_handler(connection_manager=None) -> MessageHandler:
    """
    Factory function that returns a new MessageHandler instance.
    
    Phase 3 Change: Removed global singleton pattern to eliminate shared state
    and enable Redis-backed connection scaling for 10k concurrent users.
    Each WebSocket connection gets its own handler instance.
    
    Args:
        connection_manager: Optional ConnectionManager instance to use (fixes connection mismatch)
    
    Returns:
        MessageHandler: New instance for each call
    """
    return MessageHandler(connection_manager)
