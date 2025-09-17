from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Literal
from datetime import datetime
from uuid import uuid4


class Message(BaseModel):
    """Chat message model"""
    id: str = Field(default_factory=lambda: str(uuid4()))
    role: Literal["user", "assistant", "system"]
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)
    mode: Literal["ask", "rag", "agent"]
    metadata: Optional[Dict[str, Any]] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class ChatRequest(BaseModel):
    """Chat request model"""
    message: str
    conversation_id: Optional[str] = None
    mode: Literal["ask", "rag", "agent"]
    context: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    """Chat response model"""
    message: Message
    conversation_id: str
    sources: Optional[List[Dict[str, Any]]] = None
    tools_used: Optional[List[str]] = None
    processing_time: float
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class ConversationHistory(BaseModel):
    """Conversation history model"""
    conversation_id: str
    messages: List[Message]
    mode: Literal["ask", "rag", "agent"]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class ConversationSummary(BaseModel):
    """Conversation summary model"""
    conversation_id: str
    mode: Literal["ask", "rag", "agent"]
    message_count: int
    last_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }