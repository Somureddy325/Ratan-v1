from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any
import logging

from app.services.supabase.threads_service import ThreadService
from app.services.supabase.messages_service import MessageService

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/{user_id}")
async def get_user_threads(user_id: str) -> List[Dict[str, Any]]:
    """
    Get all threads for a user from threads table.
    
    Args:
        user_id: The user ID to fetch threads for
        
    Returns:
        List of thread objects with thread_id, assistant_id, title, etc.
    """
    try:
        thread_service = await ThreadService.create()
        threads = await thread_service.get_user_threads(user_id)
        return threads
    except Exception as e:
        logger.error(f"Error fetching threads for user {user_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch threads")
    finally:
        if 'thread_service' in locals():
            await thread_service.db.close()

@router.get("/{thread_id}/messages")
async def get_thread_messages(thread_id: str) -> List[Dict[str, Any]]:
    """
    Get all messages for a specific thread_id.
    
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
