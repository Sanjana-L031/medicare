"""
Chat schemas for request/response validation
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class ChatMessageRequest(BaseModel):
    """Schema for sending a chat message"""
    message: str = Field(..., min_length=1, max_length=2000)
    conversation_id: Optional[str] = None
    language: str = Field(default="en", pattern="^(en|hi|ta|te|ml|bn|gu|mr|kn|or|pa|ur)$")


class SourceSchema(BaseModel):
    """Schema for source citation"""
    source: str
    url: Optional[str] = None
    title: str


class ChatMessageResponse(BaseModel):
    """Schema for chat message response"""
    response: str
    conversation_id: str
    message_id: str
    timestamp: str
    sources: Optional[List[SourceSchema]] = None
    safety_warning: Optional[str] = None
    is_emergency: bool = False


class ConversationResponse(BaseModel):
    """Schema for conversation details"""
    id: str
    title: str
    language: str
    message_count: int
    created_at: str
    updated_at: str


class MessageResponse(BaseModel):
    """Schema for message details"""
    id: str
    role: str
    content: str
    timestamp: str
    sources: Optional[List[str]] = None
    safety_warning: Optional[str] = None
    is_emergency: bool = False


class ConversationHistoryResponse(BaseModel):
    """Schema for conversation history with messages"""
    conversation: ConversationResponse
    messages: List[MessageResponse]
