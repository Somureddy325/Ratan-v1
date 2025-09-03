"""
Thread Service for managing OpenAI threads in the database.
This service handles the registration and management of OpenAI thread IDs.
"""

import logging
from typing import Dict, List, Optional, Any
from app.services.supabase.client import get_pg_client

logger = logging.getLogger(__name__)

class ThreadService:
    """Service for managing OpenAI threads in the database"""
    
    def __init__(self, db):
        self.db = db

    @classmethod
    async def create(cls) -> "ThreadService":
        """Create a new ThreadService instance with database connection"""
        db = await get_pg_client()
        return cls(db)

    async def create_thread(
        self,
        thread_id: str,
        user_id: str,
        assistant_id: str = None,
        title: str = "Chat"
    ) -> Dict[str, Any]:
        """
        Register a new OpenAI thread in the database.
        
        Args:
            thread_id: OpenAI thread ID (e.g., thread_abc123)
            user_id: User who owns this thread
            assistant_id: OpenAI assistant ID associated with this thread
            title: Thread title for display
            
        Returns:
            Dict containing the created thread record
        """
        try:
            query = """
                INSERT INTO threads (thread_id, user_id, assistant_id, title, created_at, updated_at)
                VALUES ($1, $2, $3, $4, NOW(), NOW())
                RETURNING *;
            """
            
            record = await self.db.fetchrow(
                query,
                thread_id,
                user_id,
                assistant_id,
                title
            )
            
            result = dict(record)
            logger.info(f"✅ Created thread record: {thread_id} for user {user_id}")
            return result
            
        except Exception as e:
            logger.error(f"❌ Failed to create thread {thread_id}: {str(e)}")
            raise

    async def get_thread_by_id(self, thread_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a thread by its OpenAI thread ID.
        
        Args:
            thread_id: OpenAI thread ID
            
        Returns:
            Thread record or None if not found
        """
        try:
            query = "SELECT * FROM threads WHERE thread_id = $1;"
            record = await self.db.fetchrow(query, thread_id)
            
            return dict(record) if record else None
            
        except Exception as e:
            logger.error(f"❌ Failed to get thread {thread_id}: {str(e)}")
            return None

    async def get_user_threads(self, user_id: str) -> List[Dict[str, Any]]:
        """
        Get all threads for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            List of thread records
        """
        try:
            query = """
                SELECT * FROM threads 
                WHERE user_id = $1 
                ORDER BY updated_at DESC;
            """
            
            records = await self.db.fetch(query, user_id)
            return [dict(r) for r in records]
            
        except Exception as e:
            logger.error(f"❌ Failed to get threads for user {user_id}: {str(e)}")
            return []

    async def update_thread_title(self, thread_id: str, title: str) -> bool:
        """
        Update a thread's title.
        
        Args:
            thread_id: OpenAI thread ID
            title: New title
            
        Returns:
            True if updated successfully
        """
        try:
            query = """
                UPDATE threads 
                SET title = $1, updated_at = NOW()
                WHERE thread_id = $2;
            """
            
            await self.db.execute(query, title, thread_id)
            logger.info(f"✅ Updated thread {thread_id} title to: {title}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to update thread {thread_id} title: {str(e)}")
            return False

    async def thread_exists(self, thread_id: str) -> bool:
        """
        Check if a thread exists in the database.
        
        Args:
            thread_id: OpenAI thread ID
            
        Returns:
            True if thread exists
        """
        try:
            query = "SELECT COUNT(*) as count FROM threads WHERE thread_id = $1;"
            result = await self.db.fetchrow(query, thread_id)
            return result['count'] > 0
            
        except Exception as e:
            logger.error(f"❌ Failed to check thread existence {thread_id}: {str(e)}")
            return False

    async def delete_thread(self, thread_id: str) -> bool:
        """
        Delete a thread record.
        
        Args:
            thread_id: OpenAI thread ID
            
        Returns:
            True if deleted successfully
        """
        try:
            query = "DELETE FROM threads WHERE thread_id = $1;"
            await self.db.execute(query, thread_id)
            logger.info(f"✅ Deleted thread: {thread_id}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to delete thread {thread_id}: {str(e)}")
            return False
