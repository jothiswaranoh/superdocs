from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class ActionItemSchema(BaseModel):
    task: str
    owner: Optional[str] = None
    due_date: Optional[str] = None


class DocumentItem(BaseModel):
    """Schema representing an indexed document in SuperDocs repository."""
    id: str = Field(..., description="Unique document ID (e.g. doc-101)")
    superdocs_id: Optional[str] = Field(default=None, description="SuperDocs source document ID (e.g. sd-101)")
    title: str = Field(..., description="Document file name or title")
    file_type: str = Field(..., description="File extension (PDF, DOCX, XLSX, MD, TXT, CSV)")
    size_bytes: int = Field(default=0, description="File size in bytes")
    uploaded_at: str = Field(..., description="ISO upload timestamp")
    tags: List[str] = Field(default_factory=list, description="Document tags")
    status: str = Field(default="indexed", description="Indexing status: indexed, processing, error")
    summary: Optional[str] = Field(default=None, description="AI summary snippet")
    author: Optional[str] = Field(default=None, description="Author or owner")
    category: Optional[str] = Field(default="Uncategorized", description="AI category")
    confidence: Optional[float] = Field(default=0.0, description="Category confidence score (0.0 to 1.0)")
    reason: Optional[str] = Field(default=None, description="AI categorization rationale")
    sync_status: Optional[str] = Field(default="synced", description="Sync status with SuperDocs: synced, failed")
    action_items: List[ActionItemSchema] = Field(default_factory=list, description="Extracted action items")
    decisions: List[str] = Field(default_factory=list, description="Extracted decisions")
    
    # User Isolation Metadata
    user_id: Optional[str] = Field(default="usr-admin-001", description="Owner user ID")
    uploaded_by: Optional[str] = Field(default="admin@superdocs.app", description="Owner email or full name")


class DocumentListResponse(BaseModel):
    """Response wrapper for list of documents."""
    success: bool = True
    total_count: int = 0
    data: List[DocumentItem] = Field(default_factory=list)
