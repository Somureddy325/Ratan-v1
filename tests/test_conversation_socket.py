import asyncio
import pytest

from app.services.openai.astrology_assistant import ask_in_thread
from app.services.supabase.conversations_service import ConversationService

@pytest.mark.asyncio
async def test_conversation_message_flow():
    user_id = "3468da25-b6c9-402f-869e-4c96b71076cf"
    test_message = "What does my chart say about my career?"

    # Create a conversation service instance
    conv_service = await ConversationService.create()

    # Create a new conversation for the user (simulate thread creation)
    thread_id = "test-thread-001"
    conversation = await conv_service.create_conversation(user_id=user_id, title="Test Conversation", thread_id=thread_id)
    assert conversation is not None
    assert str(conversation["user_id"]) == user_id
    assert str(conversation["thread_id"]) == thread_id

    # Send a message as if from a socket (simulate assistant reply)
    response = await ask_in_thread(
        user_id=user_id,
        conversation_id=str(conversation["id"]),
        question=test_message,
        metadata=None
    )
    print("Assistant reply:", response)
    assert "assistant_response" in response
    assert str(response["conversation_id"]) == str(conversation["id"])
    print("Conversation ID:", response["conversation_id"])
    print("Thread ID:", conversation["thread_id"])

if __name__ == "__main__":
    asyncio.run(test_conversation_message_flow())
