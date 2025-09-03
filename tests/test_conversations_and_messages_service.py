"""
Test suite for ConversationService and MessageService.
- Inserts mock data (conversations, messages) and retrieves them.
- Assumes empty DB tables for isolated testing.
"""
import asyncio
import pytest
import uuid
from app.services.supabase.conversations_service import ConversationService
from app.services.supabase.messages_service import MessageService

@pytest.mark.asyncio
async def test_conversation_and_message_crud():
    conversation_service = await ConversationService.create()
    message_service = await MessageService.create()

    # Use static user_id for all inserts and queries
    user_id = "4bb66ab8-a7c2-4859-b4b2-ce088fe54105"
    
    title = "Test Conversation"
    thread_id = str(uuid.uuid4())
    conversation = await conversation_service.create_conversation(user_id=user_id, title=title, thread_id=thread_id)
    assert conversation is not None
    conversation_id = conversation["id"]

    # Fetch conversation by id
    fetched = await conversation_service.get_conversation(conversation_id)
    assert fetched is not None
    assert fetched["title"] == title
    assert str(fetched["user_id"]) == user_id

    # Create mock messages
    msg1 = await message_service.create_message(user_id=user_id, conversation_id=conversation_id, role="user", content="Hello, assistant!", metadata={"test": 1})
    msg2 = await message_service.create_message(user_id=user_id, conversation_id=conversation_id, role="assistant", content="Hello, user!", metadata={"test": 2})
    assert msg1 is not None and msg2 is not None

    # Fetch messages for conversation
    messages = await message_service.get_conversation_messages(conversation_id)
    assert len(messages) == 2
    assert messages[0]["content"] == "Hello, assistant!"
    assert messages[1]["role"] == "assistant"

    # Delete message
    deleted = await message_service.delete_message(msg1["id"])
    assert deleted is True
    messages_after_delete = await message_service.get_conversation_messages(conversation_id)
    assert len(messages_after_delete) == 1

    # Delete conversation
    deleted_conv = await conversation_service.delete_conversation(conversation_id)
    assert deleted_conv is True
    fetched_after_delete = await conversation_service.get_conversation(conversation_id)
    assert fetched_after_delete is None

    # Explicitly close DB connections to avoid event loop errors
    await message_service.db.close()
    await conversation_service.db.close()


@pytest.mark.asyncio
async def test_store_and_retrieve_messages():
    conversation_service = await ConversationService.create()
    message_service = await MessageService.create()
    user_id = "4bb66ab8-a7c2-4859-b4b2-ce088fe54105"
    title = "Store Messages Scenario"
    thread_id = str(uuid.uuid4())
    conversation = await conversation_service.create_conversation(user_id=user_id, title=title, thread_id=thread_id)
    assert conversation is not None
    conversation_id = conversation["id"]

    # Store both user and assistant messages
    user_msg = await message_service.create_message(user_id, conversation_id, "user", "What is my sun sign?", {"scenario": "store"})
    assistant_msg = await message_service.create_message(user_id, conversation_id, "assistant", "Your sun sign is Aries.", {"scenario": "store"})
    assert user_msg is not None and assistant_msg is not None

    # Retrieve and verify
    messages = await message_service.get_conversation_messages(conversation_id)
    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "What is my sun sign?"
    assert messages[1]["role"] == "assistant"
    assert messages[1]["content"] == "Your sun sign is Aries."

    # Cleanup (commented out to persist messages for inspection)
    # await message_service.delete_message(user_msg["id"])
    # await message_service.delete_message(assistant_msg["id"])
    # await conversation_service.delete_conversation(conversation_id)

    # Explicitly close DB connections to avoid event loop errors
    await message_service.db.close()
    await conversation_service.db.close()
