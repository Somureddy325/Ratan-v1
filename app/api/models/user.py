from pydantic import BaseModel, EmailStr, Field
from typing import Optional, Dict, Any, List
from datetime import datetime


class UserBase(BaseModel):
    """
    Base model for user data
    """
    name: str = Field(..., description="User's full name")
    email: EmailStr = Field(..., description="User's email address")
    birth_date: str = Field(..., description="User's birth date in YYYY-MM-DD format")
    birth_time: Optional[str] = Field(None, description="User's birth time in HH:MM format")
    birth_place: str = Field(..., description="User's birth place")
    language: str = Field("en", description="User's preferred language")
    preferences: Optional[Dict[str, Any]] = Field(default_factory=dict, description="User preferences")


class UserCreate(UserBase):
    """
    Model for creating a new user
    """
    pass


class UserUpdate(BaseModel):
    """
    Model for updating an existing user
    """
    name: Optional[str] = Field(None, description="User's full name")
    email: Optional[EmailStr] = Field(None, description="User's email address")
    birth_date: Optional[str] = Field(None, description="User's birth date in YYYY-MM-DD format")
    birth_time: Optional[str] = Field(None, description="User's birth time in HH:MM format")
    birth_place: Optional[str] = Field(None, description="User's birth place")
    language: Optional[str] = Field(None, description="User's preferred language")
    preferences: Optional[Dict[str, Any]] = Field(None, description="User preferences")


class UserResponse(UserBase):
    """
    Model for user response data
    """
    id: str = Field(..., description="User ID")
    created_at: datetime = Field(..., description="User creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="User last update timestamp")
    
    model_config = {
        "from_attributes": True  # Updated from orm_mode in Pydantic v2
    }
