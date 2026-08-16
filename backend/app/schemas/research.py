from typing import List, Optional, Any, Dict
from datetime import datetime
from pydantic import BaseModel, Field


class Claim(BaseModel):
    text: str = Field(description="The factual claim text made in the answer.")
    source_chunk_ids: List[str] = Field(
        default_factory=list,
        description="Chunk IDs supporting this claim."
    )


class SourceReference(BaseModel):
    chunk_id: str
    document_id: str
    document_name: str
    page_number: Optional[int] = None
    section: Optional[str] = None
    snippet: Optional[str] = None
    similarity: Optional[float] = None


class GroundedAnswer(BaseModel):
    answer: str = Field(description="The generated answer, grounded strictly in the provided evidence.")
    claims: List[Claim] = Field(default_factory=list, description="Extracted factual claims with citations.")
    sources: List[SourceReference] = Field(default_factory=list, description="Verified source references cited.")
    is_sufficient_evidence: bool = Field(
        default=True,
        description="False if the provided evidence was insufficient to answer the question."
    )


class ResearchRunCreateRequest(BaseModel):
    question: str = Field(..., min_length=3, description="The research question to answer.")


class ClaimReview(BaseModel):
    claim_index: int
    status: str = Field(description="approved or rejected")
    comment: Optional[str] = None


class HumanReviewRequest(BaseModel):
    decision: str = Field(description="approved, rejected, or partially_approved")
    claim_reviews: List[ClaimReview] = Field(default_factory=list)
    reviewer_notes: Optional[str] = None


class ResearchRunStepResponse(BaseModel):
    id: str
    run_id: str
    step_name: str
    status: str
    input_summary: Optional[str] = None
    output_summary: Optional[str] = None
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    metadata: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True


class ResearchRunResponse(BaseModel):
    id: str
    question: str
    status: str
    current_step: str
    result: Optional[Dict[str, Any]] = None
    proposed_result: Optional[Dict[str, Any]] = None
    review_status: str = "pending"
    review_decisions: Optional[Dict[str, Any]] = None
    reviewed_at: Optional[datetime] = None
    reviewer_notes: Optional[str] = None
    error: Optional[str] = None

    # Checkpoint & Recovery fields (Phase 6)
    completed_steps: Optional[List[str]] = Field(default_factory=list)
    last_checkpoint_at: Optional[datetime] = None
    recovery_count: int = 0
    workflow_state: Optional[Dict[str, Any]] = None

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    created_at: datetime
    updated_at: datetime
    steps: List[ResearchRunStepResponse] = Field(default_factory=list)

    class Config:
        from_attributes = True


class ResearchRunListResponse(BaseModel):
    items: List[ResearchRunResponse]
    total: int
    page: int
    page_size: int
