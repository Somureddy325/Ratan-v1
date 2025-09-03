"""
MessageService: Handles CRUD operations for messages table.
"""
import logging
from ...core.errors import NotFoundError
from ..supabase.client import get_pg_client

logger = logging.getLogger(__name__)

class MessageService:
    def __init__(self, db):
        self.db = db

    @classmethod
    async def create(cls):
        db = await get_pg_client()
        return cls(db)

    async def create_message(self, user_id: str, thread_id: str, role: str, content: str, metadata: dict = None) -> dict:
        import json
        if metadata is not None and not isinstance(metadata, str):
            metadata = json.dumps(metadata)
        query = """
            INSERT INTO messages (user_id, thread_id, role, content, metadata)
            VALUES ($1, $2, $3, $4, $5)
            RETURNING *
        """
        record = await self.db.fetchrow(query, user_id, thread_id, role, content, metadata)
        return dict(record) if record else None

    async def get_message(self, message_id: str) -> dict:
        query = """
            SELECT * FROM messages WHERE id = $1
        """
        record = await self.db.fetchrow(query, message_id)
        if not record:
            logger.info(f"Message with ID {message_id} not found")
            return None
        return dict(record)

    async def get_conversation_messages(self, conversation_id: str) -> list:
        query = """
            SELECT * FROM messages WHERE thread_id = $1 ORDER BY created_at ASC
        """
        records = await self.db.fetch(query, conversation_id)
        return [dict(r) for r in records]

    async def get_messages_by_thread_id(self, thread_id: str) -> list:
        """Get messages directly by thread_id (the natural way based on schema)"""
        query = """
            SELECT * FROM messages WHERE thread_id = $1 ORDER BY created_at ASC
        """
        records = await self.db.fetch(query, thread_id)
        return [dict(r) for r in records]

    async def delete_message(self, message_id: str) -> bool:
        query = """
            DELETE FROM messages WHERE id = $1
        """
        result = await self.db.execute(query, message_id)
        return result == "DELETE 1"
