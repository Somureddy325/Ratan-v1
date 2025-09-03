import logging
from typing import Optional

from openai import OpenAI

logger = logging.getLogger(__name__)

class AssistantProvider:
    def __init__(self, assistant_id: str, api_key: str):
        self.assistant_id = assistant_id
        self.api_key = api_key
        self.client = OpenAI(api_key=api_key)

    def create_thread(self) -> Optional[dict]:
        try:
            thread = self.client.beta.threads.create()
            logger.info(f"[AssistantProvider] Created thread {thread.id} for assistant {self.assistant_id}")
            return thread
        except Exception as e:
            logger.exception(f"[AssistantProvider] Failed to create thread: {e}")
            return None

    def send_message_and_run(self, thread_id: str, message: str) -> Optional[dict]:
        try:
            self.client.beta.threads.messages.create(
                thread_id=thread_id,
                role="user",
                content=message
            )
            run = self.client.beta.threads.runs.create(
                thread_id=thread_id,
                assistant_id=self.assistant_id
            )
            logger.info(f"[AssistantProvider] Created run {run.id} on thread {thread_id}")
            return run
        except Exception as e:
            logger.exception(f"[AssistantProvider] Failed to send message or create run: {e}")
            return None

    def get_final_assistant_message(self, thread_id: str, run_id: str, poll_interval: float = 1.0, max_tries: int = 30) -> Optional[str]:
        import time
        try:
            for _ in range(max_tries):
                run = self.client.beta.threads.runs.retrieve(thread_id=thread_id, run_id=run_id)
                if run.status == "completed":
                    break
                time.sleep(poll_interval)

            messages = self.client.beta.threads.messages.list(thread_id=thread_id)
            for msg in reversed(messages.data):
                if msg.role == "assistant":
                    logger.debug(f"[AssistantProvider] Assistant reply found: {msg.content[0].text.value}")
                    return msg.content[0].text.value

            logger.warning("[AssistantProvider] No assistant reply found in messages")
            return None
        except Exception as e:
            logger.exception(f"[AssistantProvider] Error getting final assistant message: {e}")
            return None
