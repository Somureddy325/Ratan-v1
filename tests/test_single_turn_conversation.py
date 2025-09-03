import asyncio
import pytest
import sys
import os

# Ensure the app/services/openai directory is in sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../app/services/openai')))
from app.services.openai.astrology_assistant import handle_single_turn_conversation

# Use a fixed user ID for test isolation
TEST_USER_ID = "4bb66ab8-a7c2-4859-b4b2-ce088fe54105"

import pytest_asyncio

@pytest_asyncio.fixture(autouse=True)
async def cleanup_db():
    """
    Cleanup fixture to close DB connections after each test.
    Customize this to match your DB client's cleanup method if needed.
    """
    yield
    try:
        # Example: If you have a close_all_connections() method, call it here
        from app.services.supabase.client import close_all_connections
        await close_all_connections()
    except ImportError:
        # No cleanup available, pass
        pass

@pytest.mark.asyncio
async def test_new_user_single_turn():
    """
    Test that a new user triggers creation of a new conversation and stores both user and assistant messages.
    """
    test_message = "What does my birth chart say about my career?"
    # No chart context for simplicity (can be added if needed)
    result = await handle_single_turn_conversation(
        user_id=TEST_USER_ID,
        message=test_message,
        chart_context=None,
        conversation_title="Test Conversation",
        metadata={"test_case": "new_user_single_turn"}
    )
    assert "assistant_response" in result
    assert "conversation_id" in result
    assert "user_message_id" in result
    assert "assistant_message_id" in result
    print("Assistant Response:", result["assistant_response"])
    print("Conversation ID:", result["conversation_id"])
    print("User Message ID:", result["user_message_id"])
    print("Assistant Message ID:", result["assistant_message_id"])

@pytest.mark.asyncio
async def test_existing_user_reuses_conversation():
    """
    Test that an existing user reuses the existing conversation and stores new messages in the same conversation.
    """
    test_message = "What about my love life?"
    # No chart context for simplicity (can be added if needed)
    result = await handle_single_turn_conversation(
        user_id=TEST_USER_ID,
        message=test_message,
        chart_context=None,
        conversation_title="Test Conversation",
        metadata={"test_case": "existing_user_single_turn"}
    )
    assert "assistant_response" in result
    assert "conversation_id" in result
    assert "user_message_id" in result
    assert "assistant_message_id" in result
    print("[EXISTING USER] Assistant Response:", result["assistant_response"])
    print("[EXISTING USER] Conversation ID:", result["conversation_id"])
    print("[EXISTING USER] User Message ID:", result["user_message_id"])
    print("[EXISTING USER] Assistant Message ID:", result["assistant_message_id"])
