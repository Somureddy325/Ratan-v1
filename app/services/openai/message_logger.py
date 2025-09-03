import logging
from typing import Literal
from app.services.supabase.messages_service import create_message

logger = logging.getLogger(__name__)

class MessageLogger:
    def __init__(self):
        pass  # Add any initialization if needed later

    async def log(self,
                  user_id: str,
                  assistant_id: str,
                  thread_id: str,
                  role: Literal["user", "assistant"],
                  content: str):
        try:
            await create_message({
                "user_id": user_id,
                "assistant_id": assistant_id,
                "thread_id": thread_id,
                "role": role,
                "content": content
            })
            logger.debug(f"[MessageLogger] Logged {role} message for user {user_id} on thread {thread_id}")
        except Exception as e:
            logger.warning(f"[MessageLogger] Failed to log message: {e}")
