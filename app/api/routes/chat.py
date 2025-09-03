from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any
import logging

from app.services.supabase.conversations_service import ConversationService
from app.services.supabase.messages_service import MessageService

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/conversations/{user_id}")
async def get_user_conversations(user_id: str) -> List[Dict[str, Any]]:
    """
    Fetch all conversations for a given user.
    
    Args:
        user_id: The user ID to fetch conversations for
        
    Returns:
        List of conversation objects
    """
    try:
        conversation_service = await ConversationService.create()
        conversations = await conversation_service.get_user_conversations(user_id)
        return conversations
    except Exception as e:
        logger.error(f"Error fetching conversations for user {user_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch conversations")
    finally:
        if 'conversation_service' in locals():
            await conversation_service.db.close()

@router.get("/messages/{conversation_id}")
async def get_conversation_messages(conversation_id: str) -> List[Dict[str, Any]]:
    """
    Fetch all messages for a given conversation.
    
    Args:
        conversation_id: The conversation ID (maps to thread_id in messages table)
        
    Returns:
        List of message objects with role, content, created_at, etc.
    """
    try:
        # First get the conversation to find the thread_id
        conversation_service = await ConversationService.create()
        conversation = await conversation_service.get_conversation(conversation_id)
        
        if not conversation:
            raise HTTPException(status_code=404, detail=f"Conversation {conversation_id} not found")
        
        thread_id = conversation['thread_id']
        
        # Get messages using thread_id (the actual database schema)
        message_service = await MessageService.create()
        messages = await message_service.get_messages_by_thread_id(thread_id)
        return messages
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching messages for conversation {conversation_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch messages")
    finally:
        if 'conversation_service' in locals():
            await conversation_service.db.close()
        if 'message_service' in locals():
            await message_service.db.close()

@router.get("/messages/by-thread/{thread_id}")
async def get_messages_by_thread_id(thread_id: str) -> List[Dict[str, Any]]:
    """
    Fetch all messages for a given thread_id directly.
    
    This is now the PREFERRED endpoint since the database stores messages by thread_id.
    
    Args:
        thread_id: The OpenAI thread ID to fetch messages for
        
    Returns:
        List of message objects for this thread
    """
    try:
        message_service = await MessageService.create()
        messages = await message_service.get_messages_by_thread_id(thread_id)
        return messages
        
    except Exception as e:
        logger.error(f"Error fetching messages for thread {thread_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch messages")
    finally:
        if 'message_service' in locals():
            await message_service.db.close()
