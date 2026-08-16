from typing import List, Optional
from pydantic import BaseModel, Field


class DocumentChunkResponse(BaseModel):
    """Response schema for a single chunk."""
    id: str
    chunk_index: int
    content: str
    page_number: Optional[int] = None
    section: Optional[str] = None


class DocumentChunkListResponse(BaseModel):
    """Response for GET /api/documents/{document_id}/chunks."""
    items: List[DocumentChunkResponse]
    page: int
    page_size: int
    total: int


class SearchResultItem(BaseModel):
    """A single semantic search result with full provenance."""
    document_id: str = Field(..., description="ID of the source document")
    document_name: str = Field(..., description="Original filename of the source document")
    chunk_id: str = Field(..., description="ID of the matching chunk")
    content: str = Field(..., description="Text content of the matching chunk")
    page_number: Optional[int] = Field(None, description="Page number — null if not available")
    section: Optional[str] = Field(None, description="Section heading — null if not available")
    similarity: Optional[float] = Field(
        None,
        description="Cosine similarity score (0–1). Higher = more relevant.",
        ge=0.0,
        le=1.0,
    )


class SearchResponse(BaseModel):
    """Response for GET /api/search — ordered by descending similarity."""
    items: List[SearchResultItem]
    total: int = Field(0, description="Total number of results returned")
    query: Optional[str] = Field(None, description="The search query that was executed")
