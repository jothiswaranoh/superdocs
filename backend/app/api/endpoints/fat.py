import os
import shutil
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Response, Query, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from app.core.database import get_db
from app.services.fat_service import fat_service
from app.services.storage_service import storage_service


class FATProjectCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, description="Name of the FAT Project.")
    description: Optional[str] = Field(default=None)
    equipment_document_id: Optional[str] = Field(default=None)
    requirements_document_id: Optional[str] = Field(default=None)
    research_run_id: Optional[str] = Field(default=None)
    research_run_ids: List[str] = Field(default_factory=list)


class TestResultRecordRequest(BaseModel):
    actual_result: str = Field(..., description="Observed actual result string.")
    result_status: str = Field(..., description="pass, fail, not_tested, not_applicable")
    notes: Optional[str] = Field(default=None)


class ResolveDeviationRequest(BaseModel):
    resolution: str = Field(..., description="Resolution description.")
    status: str = Field(default="resolved")


class SignoffRequest(BaseModel):
    role: str = Field(..., description="supplier or customer")
    representative_name: str = Field(..., min_length=2)
    signature_data: Optional[str] = Field(default=None)


class AttachmentResponse(BaseModel):
    id: str
    test_step_id: str
    file_name: str
    content_type: str
    file_size: int

    class Config:
        from_attributes = True


class TestStepResponse(BaseModel):
    id: str
    fat_project_id: str
    step_number: int
    title: str
    description: Optional[str] = None
    procedure: str
    acceptance_criteria: str
    expected_result: str
    actual_result: Optional[str] = None
    result_status: str
    notes: Optional[str] = None
    status: str
    attachments: List[AttachmentResponse] = Field(default_factory=list)

    class Config:
        from_attributes = True


class RequirementResponse(BaseModel):
    id: str
    fat_project_id: str
    requirement_code: str
    title: str
    description: str
    category: str
    priority: str
    status: str
    source_document_id: Optional[str] = None
    page_number: Optional[int] = None
    section: Optional[str] = None
    source_text: Optional[str] = None

    class Config:
        from_attributes = True


class DeviationResponse(BaseModel):
    id: str
    fat_project_id: str
    test_step_id: Optional[str] = None
    deviation_number: str
    description: str
    severity: str
    status: str
    owner: Optional[str] = None
    resolution: Optional[str] = None

    class Config:
        from_attributes = True


class SignoffResponse(BaseModel):
    id: str
    fat_project_id: str
    role: str
    representative_name: str
    signed_at: Any

    class Config:
        from_attributes = True


class FATProjectResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    status: str
    equipment_document_id: Optional[str] = None
    requirements_document_id: Optional[str] = None
    research_run_id: Optional[str] = None
    research_run_ids: List[str] = Field(default_factory=list)
    created_by: Optional[str] = None
    created_at: Any
    updated_at: Any
    requirements_count: int = 0
    test_steps_count: int = 0
    deviations_count: int = 0

    class Config:
        from_attributes = True


router = APIRouter()


@router.post("/projects", response_model=FATProjectResponse, status_code=201)
def create_fat_project(request: FATProjectCreateRequest, db: Session = Depends(get_db)):
    """POST /api/fat/projects"""
    proj = fat_service.create_project(
        db,
        name=request.name,
        description=request.description,
        equipment_document_id=request.equipment_document_id,
        requirements_document_id=request.requirements_document_id,
        research_run_id=request.research_run_id,
        research_run_ids=request.research_run_ids,
    )
    return FATProjectResponse(
        id=proj.id,
        name=proj.name,
        description=proj.description,
        status=proj.status,
        equipment_document_id=proj.equipment_document_id,
        requirements_document_id=proj.requirements_document_id,
        research_run_id=proj.research_run_id,
        research_run_ids=proj.research_run_ids or [],
        created_by=proj.created_by,
        created_at=proj.created_at,
        updated_at=proj.updated_at,
        requirements_count=0,
        test_steps_count=0,
        deviations_count=0,
    )


@router.get("/projects", response_model=List[FATProjectResponse])
def list_fat_projects(db: Session = Depends(get_db)):
    """GET /api/fat/projects"""
    projects = fat_service.list_projects(db)
    res = []
    for p in projects:
        res.append(FATProjectResponse(
            id=p.id,
            name=p.name,
            description=p.description,
            status=p.status,
            equipment_document_id=p.equipment_document_id,
            requirements_document_id=p.requirements_document_id,
            research_run_id=p.research_run_id,
            research_run_ids=p.research_run_ids or [],
            created_by=p.created_by,
            created_at=p.created_at,
            updated_at=p.updated_at,
            requirements_count=len(p.requirements),
            test_steps_count=len(p.test_steps),
            deviations_count=len(p.deviations),
        ))
    return res


@router.get("/projects/{project_id}", response_model=FATProjectResponse)
def get_fat_project(project_id: str, db: Session = Depends(get_db)):
    """GET /api/fat/projects/{project_id}"""
    p = fat_service.get_project(db, project_id)
    if not p:
        raise HTTPException(status_code=404, detail=f"FAT Project '{project_id}' not found.")
    return FATProjectResponse(
        id=p.id,
        name=p.name,
        description=p.description,
        status=p.status,
        equipment_document_id=p.equipment_document_id,
        requirements_document_id=p.requirements_document_id,
        research_run_id=p.research_run_id,
        research_run_ids=p.research_run_ids or [],
        created_by=p.created_by,
        created_at=p.created_at,
        updated_at=p.updated_at,
        requirements_count=len(p.requirements),
        test_steps_count=len(p.test_steps),
        deviations_count=len(p.deviations),
    )


@router.post("/projects/{project_id}/generate", response_model=FATProjectResponse)
def generate_fat_protocol(
    project_id: str,
    research_run_id: Optional[str] = Query(None, description="Optional Research Session ID to set or override"),
    research_run_ids: Optional[List[str]] = Query(None, description="Optional Research Session IDs to set or override"),
    db: Session = Depends(get_db)
):
    """POST /api/fat/projects/{project_id}/generate"""
    try:
        p = fat_service.generate_protocol(db, project_id, research_run_id=research_run_id, research_run_ids=research_run_ids)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as err:
        raise HTTPException(status_code=500, detail=f"FAT Protocol generation error: {err}")

    if not p:
        raise HTTPException(status_code=404, detail=f"FAT Project '{project_id}' not found.")
    return FATProjectResponse(
        id=p.id,
        name=p.name,
        description=p.description,
        status=p.status,
        equipment_document_id=p.equipment_document_id,
        requirements_document_id=p.requirements_document_id,
        research_run_id=p.research_run_id,
        research_run_ids=p.research_run_ids or [],
        created_by=p.created_by,
        created_at=p.created_at,
        updated_at=p.updated_at,
        requirements_count=len(p.requirements),
        test_steps_count=len(p.test_steps),
        deviations_count=len(p.deviations),
    )


@router.post("/projects/{project_id}/approve", response_model=FATProjectResponse)
def approve_fat_protocol(project_id: str, db: Session = Depends(get_db)):
    """POST /api/fat/projects/{project_id}/approve"""
    p = fat_service.approve_protocol(db, project_id)
    if not p:
        raise HTTPException(status_code=404, detail=f"FAT Project '{project_id}' not found.")
    return FATProjectResponse(
        id=p.id,
        name=p.name,
        description=p.description,
        status=p.status,
        equipment_document_id=p.equipment_document_id,
        requirements_document_id=p.requirements_document_id,
        created_by=p.created_by,
        created_at=p.created_at,
        updated_at=p.updated_at,
        requirements_count=len(p.requirements),
        test_steps_count=len(p.test_steps),
        deviations_count=len(p.deviations),
    )


@router.get("/projects/{project_id}/requirements", response_model=List[RequirementResponse])
def get_fat_requirements(project_id: str, db: Session = Depends(get_db)):
    """GET /api/fat/projects/{project_id}/requirements"""
    p = fat_service.get_project(db, project_id)
    if not p:
        raise HTTPException(status_code=404, detail=f"FAT Project '{project_id}' not found.")
    return [RequirementResponse.model_validate(r) for r in p.requirements]


@router.get("/projects/{project_id}/test-steps", response_model=List[TestStepResponse])
def get_fat_test_steps(project_id: str, db: Session = Depends(get_db)):
    """GET /api/fat/projects/{project_id}/test-steps"""
    p = fat_service.get_project(db, project_id)
    if not p:
        raise HTTPException(status_code=404, detail=f"FAT Project '{project_id}' not found.")
    return [TestStepResponse.model_validate(ts) for ts in p.test_steps]


@router.post("/steps/{step_id}/result", response_model=TestStepResponse)
def record_test_result(step_id: str, request: TestResultRecordRequest, db: Session = Depends(get_db)):
    """POST /api/fat/steps/{step_id}/result (Auto-creates DEV-001 on FAIL)"""
    ts = fat_service.record_test_result(
        db, step_id=step_id, actual_result=request.actual_result, result_status=request.result_status, notes=request.notes
    )
    if not ts:
        raise HTTPException(status_code=404, detail=f"FAT Test Step '{step_id}' not found.")
    return TestStepResponse.model_validate(ts)


@router.post("/steps/{step_id}/attachments", response_model=AttachmentResponse, status_code=201)
def upload_test_attachment(step_id: str, file: UploadFile = File(...), db: Session = Depends(get_db)):
    """POST /api/fat/steps/{step_id}/attachments"""
    temp_dir = storage_service.upload_dir / "attachments"
    temp_dir.mkdir(parents=True, exist_ok=True)

    dest_path = temp_dir / f"{uuid.uuid4().hex[:12]}_{file.filename}"
    with open(dest_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    att = fat_service.add_attachment(
        db,
        step_id=step_id,
        file_name=file.filename,
        storage_path=str(dest_path),
        content_type=file.content_type or "image/png",
        file_size=os.path.getsize(dest_path),
    )
    return AttachmentResponse.model_validate(att)


@router.get("/projects/{project_id}/deviations", response_model=List[DeviationResponse])
def get_fat_deviations(project_id: str, db: Session = Depends(get_db)):
    """GET /api/fat/projects/{project_id}/deviations"""
    p = fat_service.get_project(db, project_id)
    if not p:
        raise HTTPException(status_code=404, detail=f"FAT Project '{project_id}' not found.")
    return [DeviationResponse.model_validate(d) for d in p.deviations]


@router.post("/deviations/{deviation_id}/resolve", response_model=DeviationResponse)
def resolve_deviation(deviation_id: str, request: ResolveDeviationRequest, db: Session = Depends(get_db)):
    """POST /api/fat/deviations/{deviation_id}/resolve"""
    dev = fat_service.resolve_deviation(db, deviation_id=deviation_id, resolution=request.resolution, status=request.status)
    if not dev:
        raise HTTPException(status_code=404, detail=f"Deviation '{deviation_id}' not found.")
    return DeviationResponse.model_validate(dev)


@router.post("/projects/{project_id}/signoff", response_model=SignoffResponse)
def add_signoff(project_id: str, request: SignoffRequest, db: Session = Depends(get_db)):
    """POST /api/fat/projects/{project_id}/signoff"""
    s = fat_service.add_signoff(
        db,
        project_id=project_id,
        role=request.role,
        representative_name=request.representative_name,
        signature_data=request.signature_data,
    )
    return SignoffResponse.model_validate(s)


@router.get("/projects/{project_id}/export")
def export_fat_pdf(project_id: str, db: Session = Depends(get_db)):
    """GET /api/fat/projects/{project_id}/export"""
    try:
        pdf_bytes = fat_service.export_protocol_pdf(db, project_id)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=FAT_Protocol_{project_id}.pdf"},
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
