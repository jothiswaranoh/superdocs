from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from app.core.database import get_db
from app.services.conflict_detection_service import conflict_detection_service


class ResolveConflictRequest(BaseModel):
    accepted_fact_id: str = Field(..., description="The ID of the fact accepted as authoritative.")
    notes: Optional[str] = Field(default=None, description="Optional resolution rationale or notes.")
    reviewer: Optional[str] = Field(default="user", description="Reviewer identifier.")


class UnresolveConflictRequest(BaseModel):
    notes: Optional[str] = Field(default=None, description="Optional notes for marking unresolved.")
    reviewer: Optional[str] = Field(default="user", description="Reviewer identifier.")


class FactResponse(BaseModel):
    id: str
    document_id: str
    chunk_id: str
    document_name: str
    subject: str
    attribute: str
    value: str
    normalized_value: Optional[float] = None
    unit: Optional[str] = None
    fact_type: str
    confidence: float
    source_text: Optional[str] = None
    page_number: Optional[int] = None
    section: Optional[str] = None

    class Config:
        from_attributes = True


class ConflictResponse(BaseModel):
    id: str
    subject: str
    attribute: str
    status: str
    severity: str
    description: Optional[str] = None
    accepted_fact_id: Optional[str] = None
    reviewer: Optional[str] = None
    reviewer_notes: Optional[str] = None
    resolved_at: Optional[Any] = None
    created_at: Any
    updated_at: Any
    conflicting_facts: List[FactResponse] = Field(default_factory=list)

    class Config:
        from_attributes = True


router = APIRouter()


@router.get("", response_model=List[ConflictResponse])
def list_conflicts(
    status: Optional[str] = Query(None, description="Filter by status: open, under_review, resolved, unresolved"),
    severity: Optional[str] = Query(None, description="Filter by severity: low, medium, high"),
    document_id: Optional[str] = Query(None, description="Filter by document_id"),
    db: Session = Depends(get_db),
):
    """
    GET /api/conflicts
    Run conflict detection scan and return list of detected document conflicts.
    """
    # Trigger conflict scan over extracted facts
    conflict_detection_service.detect_conflicts(db)
    conflicts = conflict_detection_service.list_conflicts(
        db, status=status, severity=severity, document_id=document_id
    )
    return [ConflictResponse.model_validate(c) for c in conflicts]


@router.get("/{conflict_id}", response_model=ConflictResponse)
def get_conflict(
    conflict_id: str,
    db: Session = Depends(get_db),
):
    """
    GET /api/conflicts/{conflict_id}
    Get detailed conflict information including conflicting facts and document source snippets.
    """
    conflict = conflict_detection_service.get_conflict(db, conflict_id)
    if not conflict:
        raise HTTPException(status_code=404, detail=f"Conflict '{conflict_id}' not found.")
    return ConflictResponse.model_validate(conflict)


@router.post("/{conflict_id}/resolve", response_model=ConflictResponse)
def resolve_conflict(
    conflict_id: str,
    request: ResolveConflictRequest,
    db: Session = Depends(get_db),
):
    """
    POST /api/conflicts/{conflict_id}/resolve
    Explicitly resolve a conflict by accepting one authoritative fact ID.
    """
    try:
        conflict = conflict_detection_service.resolve_conflict(
            db,
            conflict_id=conflict_id,
            accepted_fact_id=request.accepted_fact_id,
            reviewer=request.reviewer,
            notes=request.notes,
        )
        if not conflict:
            raise HTTPException(status_code=404, detail=f"Conflict '{conflict_id}' not found.")
        return ConflictResponse.model_validate(conflict)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))


@router.post("/{conflict_id}/unresolve", response_model=ConflictResponse)
def unresolve_conflict(
    conflict_id: str,
    request: UnresolveConflictRequest,
    db: Session = Depends(get_db),
):
    """
    POST /api/conflicts/{conflict_id}/unresolve
    Explicitly mark a conflict as unresolved when authoritative determination is impossible.
    """
    conflict = conflict_detection_service.unresolve_conflict(
        db,
        conflict_id=conflict_id,
        reviewer=request.reviewer,
        notes=request.notes,
    )
    if not conflict:
        raise HTTPException(status_code=404, detail=f"Conflict '{conflict_id}' not found.")
    return ConflictResponse.model_validate(conflict)
