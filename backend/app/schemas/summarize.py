from typing import List, Optional
from pydantic import BaseModel, Field


class SummarizeRequest(BaseModel):
    """Optional request payload to specify target document IDs for selective summarization."""
    doc_ids: Optional[List[str]] = Field(default=None, description="List of document IDs to summarize. If omitted, summarizes all documents.")


class SummarizeDocumentItem(BaseModel):
    """Result schema for a single summarized document."""
    doc_id: str = Field(..., description="Unique document ID")
    superdocs_id: Optional[str] = Field(default=None, description="SuperDocs Document ID")
    filename: str = Field(..., description="Document filename")
    summary: str = Field(..., description="Generated 3 to 8 sentence AI summary")
    category: Optional[str] = Field(default="Uncategorized", description="Document category")
    confidence: Optional[float] = Field(default=0.0, description="Classification confidence score")


class SummarizeResponse(BaseModel):
    """Response model returned by POST /api/summarize."""
    success: bool = True
    message: str = "Document summarization complete and saved to SuperDocs"
    total_summarized: int = Field(..., description="Count of documents summarized")
    total_failed: int = Field(default=0, description="Count of document summarization failures")
    data: List[SummarizeDocumentItem]
