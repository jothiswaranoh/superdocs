from typing import List, Optional
from pydantic import BaseModel, Field
from app.schemas.action_items import ActionItem


class DocumentItem(BaseModel):
    """Schema for document representation in library."""
    id: str = Field(..., description="Document unique identifier")
    title: str = Field(..., description="Document title or file name")
    file_type: str = Field(..., description="Extension or format e.g. PDF, Markdown, DOCX")
    size_bytes: int = Field(..., description="File size in bytes")
    uploaded_at: str = Field(..., description="ISO upload timestamp")
    tags: List[str] = Field(default_factory=list, description="Categorization tags")
    status: str = Field(default="indexed", description="Indexing status: indexed, processing, error")
    summary: Optional[str] = Field(default=None, description="AI generated summary excerpt")
    author: Optional[str] = Field(default="System", description="Uploader or author")
    category: Optional[str] = Field(default="Uncategorized", description="AI categorized bucket")
    confidence: Optional[float] = Field(default=0.0, description="Classification confidence score between 0.0 and 1.0")
    superdocs_id: Optional[str] = Field(default=None, description="Returned SuperDocs Document ID e.g. sd-101")
    reason: Optional[str] = Field(default=None, description="AI explanation for assigned category")
    sync_status: str = Field(default="synced", description="SuperDocs sync status: synced, failed, pending")
    action_items: List[ActionItem] = Field(default_factory=list, description="Extracted action items")
    decisions: List[str] = Field(default_factory=list, description="Extracted decisions")

    # User Isolation Metadata
    user_id: Optional[str] = Field(default="usr-admin-001", description="Owner user ID")
    uploaded_by: Optional[str] = Field(default="admin@superdocs.app", description="Owner email or full name")
    
    # Processing Metadata
    page_count: Optional[int] = Field(default=None, description="Number of pages detected")
    chunk_count: Optional[int] = Field(default=None, description="Number of chunks generated")
    processing_error: Optional[str] = Field(default=None, description="Error message if processing failed")


class DocumentListResponse(BaseModel):
    """Response returned by GET /api/documents."""
    success: bool = True
    total_count: int = Field(..., description="Total documents count")
    data: List[DocumentItem]
