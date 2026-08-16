import threading
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from app.core.database import get_db
from app.services.compliance_service import compliance_service


class RuleSetCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, description="Name of the compliance rule set.")
    description: Optional[str] = Field(default=None)


class RuleCreateRequest(BaseModel):
    name: str = Field(..., min_length=2)
    rule_text: str = Field(..., min_length=5)
    category: str = Field(default="General")
    severity: str = Field(default="high")
    rule_type: str = Field(default="presence")
    description: Optional[str] = Field(default=None)


class RuleUpdateRequest(BaseModel):
    name: Optional[str] = None
    rule_text: Optional[str] = None
    category: Optional[str] = None
    severity: Optional[str] = None
    enabled: Optional[bool] = None


class ComplianceRunCreateRequest(BaseModel):
    rule_set_id: str = Field(..., description="ID of the target compliance rule set.")
    research_run_id: Optional[str] = Field(default=None)


class FindingReviewRequest(BaseModel):
    notes: Optional[str] = Field(default=None)
    reviewer: Optional[str] = Field(default="user")


class FindingSourceResponse(BaseModel):
    id: str
    document_id: str
    chunk_id: str
    document_name: str
    page_number: Optional[int] = None
    section: Optional[str] = None
    source_text: str
    relevance: float

    class Config:
        from_attributes = True


class FindingResponse(BaseModel):
    id: str
    compliance_run_id: str
    rule_id: str
    rule_version: int
    rule_name: str
    status: str
    severity: str
    summary: str
    details: Optional[str] = None
    confidence: float
    review_status: str
    reviewer: Optional[str] = None
    reviewer_notes: Optional[str] = None
    reviewed_at: Optional[Any] = None
    sources: List[FindingSourceResponse] = Field(default_factory=list)

    class Config:
        from_attributes = True


class RuleResponse(BaseModel):
    id: str
    rule_set_id: str
    name: str
    description: Optional[str] = None
    rule_text: str
    category: str
    severity: str
    rule_type: str
    version: int
    enabled: bool

    class Config:
        from_attributes = True


class RuleSetResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    version: int
    enabled: bool
    rules: List[RuleResponse] = Field(default_factory=list)

    class Config:
        from_attributes = True


class ComplianceRunResponse(BaseModel):
    id: str
    rule_set_id: str
    rule_set_version: int
    status: str
    current_rule: Optional[str] = None
    completed_rules: Optional[List[str]] = Field(default_factory=list)
    findings_count: int = 0
    recovery_count: int = 0
    error: Optional[str] = None
    created_at: Any
    completed_at: Optional[Any] = None

    class Config:
        from_attributes = True


router = APIRouter()


# ── Rule Set Endpoints ──────────────────────────────────────────────
@router.get("/rule-sets", response_model=List[RuleSetResponse])
def list_rule_sets(db: Session = Depends(get_db)):
    """GET /api/compliance/rule-sets"""
    rule_sets = compliance_service.list_rule_sets(db)
    return [RuleSetResponse.model_validate(rs) for rs in rule_sets]


@router.post("/rule-sets", response_model=RuleSetResponse, status_code=201)
def create_rule_set(request: RuleSetCreateRequest, db: Session = Depends(get_db)):
    """POST /api/compliance/rule-sets"""
    rs = compliance_service.create_rule_set(db, name=request.name, description=request.description)
    return RuleSetResponse.model_validate(rs)


@router.get("/rule-sets/{rule_set_id}", response_model=RuleSetResponse)
def get_rule_set(rule_set_id: str, db: Session = Depends(get_db)):
    """GET /api/compliance/rule-sets/{rule_set_id}"""
    rs = compliance_service.get_rule_set(db, rule_set_id)
    if not rs:
        raise HTTPException(status_code=404, detail=f"Rule set '{rule_set_id}' not found.")
    return RuleSetResponse.model_validate(rs)


@router.post("/rule-sets/{rule_set_id}/rules", response_model=RuleResponse, status_code=201)
def add_rule_to_set(rule_set_id: str, request: RuleCreateRequest, db: Session = Depends(get_db)):
    """POST /api/compliance/rule-sets/{rule_set_id}/rules"""
    rule = compliance_service.add_rule(
        db,
        rule_set_id=rule_set_id,
        name=request.name,
        rule_text=request.rule_text,
        category=request.category,
        severity=request.severity,
        rule_type=request.rule_type,
        description=request.description,
    )
    if not rule:
        raise HTTPException(status_code=404, detail=f"Rule set '{rule_set_id}' not found.")
    return RuleResponse.model_validate(rule)


@router.patch("/rules/{rule_id}", response_model=RuleResponse)
def update_rule(rule_id: str, request: RuleUpdateRequest, db: Session = Depends(get_db)):
    """PATCH /api/compliance/rules/{rule_id} (Increments rule version)"""
    rule = compliance_service.update_rule(
        db,
        rule_id=rule_id,
        name=request.name,
        rule_text=request.rule_text,
        category=request.category,
        severity=request.severity,
        enabled=request.enabled,
    )
    if not rule:
        raise HTTPException(status_code=404, detail=f"Rule '{rule_id}' not found.")
    return RuleResponse.model_validate(rule)


@router.delete("/rules/{rule_id}", status_code=204)
def delete_rule(rule_id: str, db: Session = Depends(get_db)):
    """DELETE /api/compliance/rules/{rule_id}"""
    success = compliance_service.delete_rule(db, rule_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Rule '{rule_id}' not found.")
    return None


# ── Compliance Run Endpoints ─────────────────────────────────────────
@router.post("/runs", response_model=ComplianceRunResponse, status_code=201)
def start_compliance_run(request: ComplianceRunCreateRequest, db: Session = Depends(get_db)):
    """POST /api/compliance/runs"""
    run = compliance_service.create_compliance_run(
        db, rule_set_id=request.rule_set_id, research_run_id=request.research_run_id
    )
    if not run:
        raise HTTPException(status_code=404, detail=f"Rule set '{request.rule_set_id}' not found.")

    # Start evaluation in background thread
    thread = threading.Thread(target=compliance_service.run_compliance_evaluation, args=(run.id, False))
    thread.daemon = True
    thread.start()

    return ComplianceRunResponse.model_validate(run)


@router.get("/runs/{run_id}", response_model=ComplianceRunResponse)
def get_compliance_run(run_id: str, db: Session = Depends(get_db)):
    """GET /api/compliance/runs/{run_id}"""
    run = compliance_service.get_run(db, run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Compliance run '{run_id}' not found.")
    return ComplianceRunResponse.model_validate(run)


@router.get("/runs/{run_id}/findings", response_model=List[FindingResponse])
def get_compliance_findings(run_id: str, db: Session = Depends(get_db)):
    """GET /api/compliance/runs/{run_id}/findings"""
    findings = compliance_service.get_findings(db, run_id)
    return [FindingResponse.model_validate(f) for f in findings]


@router.post("/findings/{finding_id}/approve", response_model=FindingResponse)
def approve_finding(finding_id: str, request: FindingReviewRequest, db: Session = Depends(get_db)):
    """POST /api/compliance/findings/{finding_id}/approve"""
    finding = compliance_service.approve_finding(db, finding_id, reviewer=request.reviewer, notes=request.notes)
    if not finding:
        raise HTTPException(status_code=404, detail=f"Finding '{finding_id}' not found.")
    return FindingResponse.model_validate(finding)


@router.post("/findings/{finding_id}/reject", response_model=FindingResponse)
def reject_finding(finding_id: str, request: FindingReviewRequest, db: Session = Depends(get_db)):
    """POST /api/compliance/findings/{finding_id}/reject"""
    finding = compliance_service.reject_finding(db, finding_id, reviewer=request.reviewer, notes=request.notes)
    if not finding:
        raise HTTPException(status_code=404, detail=f"Finding '{finding_id}' not found.")
    return FindingResponse.model_validate(finding)


@router.post("/runs/{run_id}/commit", response_model=ComplianceRunResponse)
def commit_compliance_run(run_id: str, db: Session = Depends(get_db)):
    """POST /api/compliance/runs/{run_id}/commit"""
    try:
        run = compliance_service.commit_compliance_run(db, run_id)
        if not run:
            raise HTTPException(status_code=404, detail=f"Compliance run '{run_id}' not found.")
        return ComplianceRunResponse.model_validate(run)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
