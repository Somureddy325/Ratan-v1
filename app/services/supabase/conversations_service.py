"""
ConversationService: Handles CRUD operations for conversations table.
"""
import logging
from ...core.errors import NotFoundError
from ..supabase.client import get_pg_client

logger = logging.getLogger(__name__)

class ConversationService:
    def __init__(self, db):
        self.db = db

    @classmethod
    async def create(cls):
        db = await get_pg_client()
        return cls(db)

    async def create_conversation(self, user_id: str, title: str, thread_id: str = None, assistant_id: str = None) -> dict:
        if thread_id is None:
            logger.error(f"Attempted to create conversation for user {user_id} with missing thread_id.")
            raise ValueError("thread_id must be provided when creating a conversation.")
        # Check for existing conversation with same user_id and thread_id
        query_check = """
            SELECT * FROM conversations WHERE user_id = $1 AND thread_id = $2
        """
        existing = await self.db.fetchrow(query_check, user_id, thread_id)
        if existing:
            logger.info(f"Duplicate conversation prevented for user {user_id} and thread_id {thread_id}.")
            return dict(existing)
        # Insert new conversation with assistant_id
        query_insert = """
            INSERT INTO conversations (user_id, title, thread_id, assistant_id)
            VALUES ($1, $2, $3, $4)
            RETURNING *
        """
        record = await self.db.fetchrow(query_insert, user_id, title, thread_id, assistant_id)
        return dict(record) if record else None

    async def get_conversation(self, conversation_id: str) -> dict:
        query = """
            SELECT * FROM conversations WHERE id = $1
        """
        record = await self.db.fetchrow(query, conversation_id)
        if not record:
            logger.info(f"Conversation with ID {conversation_id} not found")
            return None
        return dict(record)

    async def get_user_conversations(self, user_id: str) -> list:
        query = """
            SELECT * FROM conversations WHERE user_id = $1 ORDER BY created_at DESC
        """
        records = await self.db.fetch(query, user_id)
        return [dict(r) for r in records]

    async def update_conversation(self, conversation_id: str, **fields) -> dict:
        set_clause = ", ".join([f"{k} = ${i+2}" for i, k in enumerate(fields.keys())])
        values = [conversation_id] + list(fields.values())
        query = f"""
            UPDATE conversations SET {set_clause}, updated_at = NOW()
            WHERE id = $1 RETURNING *
        """
        record = await self.db.fetchrow(query, *values)
        return dict(record) if record else None

    async def get_conversations_by_thread_id(self, thread_id: str) -> list:
        """
        Get conversations by thread_id.
        
        Args:
            thread_id: OpenAI thread ID
            
        Returns:
            List of conversations (should be 1, but list for safety)
        """
        query = """
            SELECT * FROM conversations WHERE thread_id = $1 ORDER BY created_at DESC
        """
        records = await self.db.fetch(query, thread_id)
        return [dict(r) for r in records]

    async def delete_conversation(self, conversation_id: str) -> bool:
        query = """
            DELETE FROM conversations WHERE id = $1
        """
        result = await self.db.execute(query, conversation_id)
        return result == "DELETE 1"


# Factory function for dependency injection
def get_conversation_service():
    """
    Factory function to create ConversationService instance.
    Used by FastAPI dependency injection system.
    """
    return ConversationService
