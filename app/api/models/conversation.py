from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List, Literal
from datetime import datetime


class ConversationBase(BaseModel):
    """
    Base model for conversation data
    """
    user_id: str = Field(..., description="ID of the user this conversation belongs to")
    title: str = Field(..., description="Title of the conversation")


class ConversationCreate(ConversationBase):
    """
    Model for creating a new conversation
    """
    pass


class ConversationUpdate(BaseModel):
    """
    Model for updating an existing conversation
    """
    title: Optional[str] = Field(None, description="Updated title of the conversation")
    thread_id: Optional[str] = Field(None, description="Updated OpenAI thread ID")


class ConversationResponse(ConversationBase):
    """
    Model for conversation response data
    """
    id: str = Field(..., description="Unique conversation ID")
    created_at: datetime = Field(..., description="Conversation creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Conversation last update timestamp")
    thread_id: Optional[str] = Field(None, description="OpenAI assistant thread ID")
    message_count: Optional[int] = Field(None, description="Number of messages in the conversation")
    last_message_at: Optional[datetime] = Field(None, description="Timestamp of the last message")
    
    model_config = {
        "from_attributes": True  # Updated from orm_mode in Pydantic v2
    }


class MessageBase(BaseModel):
    """
    Base model for message data
    """
    user_id: str = Field(..., description="ID of the user who sent or received the message")
    conversation_id: str = Field(..., description="ID of the conversation this message belongs to")
    role: Literal["user", "assistant", "system"] = Field(..., description="Role of the message sender")
    content: str = Field(..., description="Content of the message")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional metadata for the message")


class MessageCreate(BaseModel):
    """
    Model for creating a new message
    """
    user_id: str = Field(..., description="ID of the user sending the message")
    content: str = Field(..., description="Content of the message")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional metadata for the message")


class MessageResponse(MessageBase):
    """
    Model for message response data
    """
    id: str = Field(..., description="Unique message ID")
    created_at: datetime = Field(..., description="Message creation timestamp")
    
    model_config = {
        "from_attributes": True  # Updated from orm_mode in Pydantic v2
    }


class WebSocketMessage(BaseModel):
    """
    Model for WebSocket message data
    """
    type: Literal["message", "status", "error", "connection", "history", "chunk"] = Field(..., description="Type of WebSocket message")
    data: Dict[str, Any] = Field(..., description="Message data payload")
