from typing import List, Optional
from pydantic import BaseModel, Field


class AnalyzeDocumentItem(BaseModel):
    """Result schema for a single analyzed document saved to SuperDocs."""
    doc_id: str = Field(..., description="Unique document ID")
    superdocs_id: Optional[str] = Field(default=None, description="SuperDocs assigned document ID")
    filename: str = Field(..., description="Document file name")
    category: str = Field(..., description="Assigned category: Meetings, Architecture, Business, Engineering, Product, Research, Finance, Testing, Documentation, Other")
    confidence: float = Field(..., description="Classification confidence score from 0.0 to 1.0")
    reason: Optional[str] = Field(default=None, description="AI explanation for category assignment")
    sync_status: str = Field(default="synced", description="SuperDocs sync status: synced or failed")
    summary_snippet: Optional[str] = Field(default=None, description="Extracted text snippet")


class AnalyzeResponse(BaseModel):
    """Response returned by POST /api/analyze."""
    success: bool = True
    message: str = "Document categorization completed and saved to SuperDocs"
    total_analyzed: int = Field(..., description="Count of documents analyzed")
    total_synced: int = Field(default=0, description="Count of documents successfully saved to SuperDocs")
    total_failed: int = Field(default=0, description="Count of documents that failed to sync")
    data: List[AnalyzeDocumentItem]
