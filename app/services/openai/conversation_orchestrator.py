import logging
from typing import Optional

from app.services.openai.assistant_registery import get_assistant_registry
from app.services.openai.user_session_router import get_user_session_router
from app.services.openai.assistant_provider import AssistantProvider

logger = logging.getLogger(__name__)

class ConversationOrchestrator:
    def __init__(self):
        self.registry = get_assistant_registry()
        self.router = get_user_session_router()

    async def handle_user_message(self, user_id: str, message: str) -> Optional[str]:
        session = self.router.get_session(user_id)

        if session:
            assistant_id, thread_id = session
            api_key = self.registry.get_assistant_metadata(assistant_id).api_key
        else:
            assignment = self.router.assign_user(user_id)
            if not assignment:
                return "All assistants are currently busy. Please try again later."
            assistant_id, api_key = assignment
            thread_id = None

        assistant = AssistantProvider(assistant_id, api_key)

        if not thread_id:
            thread = assistant.create_thread()
            if not thread:
                return "Unable to create session. Try again."
            thread_id = thread.id
            self.router.bind_thread(user_id, thread_id)

        run = assistant.send_message_and_run(thread_id, message)
        if not run:
            return "Message failed. Please try again."

        reply = assistant.get_final_assistant_message(thread_id, run.id)
        return reply
