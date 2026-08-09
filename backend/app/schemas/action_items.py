from typing import List, Optional
from pydantic import BaseModel, Field


class ActionItem(BaseModel):
    """Schema for an individual extracted task/action item."""
    task: str = Field(..., description="Action item task description")
    owner: Optional[str] = Field(default=None, description="Assigned owner or team member")
    due_date: Optional[str] = Field(default=None, description="Due date or deadline if specified")


class ExtractActionItemsRequest(BaseModel):
    """Optional request payload for target document IDs."""
    doc_ids: Optional[List[str]] = Field(default=None, description="Optional list of document IDs to process")


class ExtractActionItemsDocumentResult(BaseModel):
    """Extraction result for a single document."""
    doc_id: str = Field(..., description="Unique document ID")
    superdocs_id: Optional[str] = Field(default=None, description="SuperDocs Document ID")
    filename: str = Field(..., description="Document filename")
    action_items: List[ActionItem] = Field(default_factory=list, description="Extracted action items")
    decisions: List[str] = Field(default_factory=list, description="Extracted decisions")


class ExtractActionItemsResponse(BaseModel):
    """Response returned by POST /api/action-items."""
    success: bool = True
    message: str = "Action items and decisions extracted and saved to SuperDocs"
    total_processed: int = Field(..., description="Count of documents processed")
    total_failed: int = Field(default=0, description="Count of extraction failures")
    data: List[ExtractActionItemsDocumentResult]
