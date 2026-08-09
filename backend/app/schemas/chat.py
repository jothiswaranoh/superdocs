import uuid
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class ChatMessageSchema(BaseModel):
    """Schema for individual user or assistant chat messages."""
    id: str = Field(default_factory=lambda: f"msg-{uuid.uuid4().hex[:8]}", description="Message ID")
    role: str = Field(..., description="Message role: 'user' or 'assistant'")
    content: str = Field(..., description="Message text content")
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat() + "Z", description="ISO timestamp")


class ChatRequest(BaseModel):
    """Request schema for POST /api/chat."""
    message: str = Field(..., description="User question or prompt")
    session_id: Optional[str] = Field(default=None, description="Optional SuperDocs session ID")


class ChatResponse(BaseModel):
    """Response schema returned by POST /api/chat."""
    success: bool = True
    session_id: str = Field(..., description="Active SuperDocs session ID")
    message: ChatMessageSchema = Field(..., description="Assistant response message")
