from typing import List, Optional
from fastapi import APIRouter, HTTPException, status, Path, Depends, Query
from loguru import logger
from app.schemas.reports import ReportListResponse, ReportItem, ReportSaveRequest
from app.schemas.auth import UserProfile
from app.services.report_service import report_service
from app.api.middleware.auth_middleware import get_current_user

router = APIRouter()


@router.get("/reports", response_model=ReportListResponse, tags=["Reports Library"])
async def get_reports(
    type: Optional[str] = Query(None, description="Report type filter"),
    user_id: Optional[str] = Query(None, description="Admin user_id filter"),
    current_user: UserProfile = Depends(get_current_user)
):
    """
    GET /api/reports
    Returns user-isolated Reports Library items.
    - Normal user: returns ONLY their own reports.
    - Admin user: returns all reports (or filtered by user_id).
    """
    reports = report_service.get_reports_for_user(
        user=current_user,
        report_type_filter=type,
        user_id_filter=user_id
    )
    logger.info(f"Retrieving Reports Library for '{current_user.email}' ({len(reports)} reports)")
    return ReportListResponse(
        success=True,
        total_count=len(reports),
        data=reports
    )


@router.post("/reports", response_model=ReportItem, tags=["Reports Library"])
async def save_report(
    payload: ReportSaveRequest,
    current_user: UserProfile = Depends(get_current_user)
):
    """
    POST /api/reports
    Save a new report into the Reports Library.
    """
    if not payload.title or not payload.markdown_content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Report title and markdown_content are required."
        )

    report_item = report_service.save_report(
        title=payload.title,
        report_type=payload.report_type,
        markdown_content=payload.markdown_content,
        user=current_user,
        document_count=payload.document_count
    )
    return report_item


@router.get("/reports/{report_id}", response_model=ReportItem, tags=["Reports Library"])
async def get_report_detail(
    report_id: str = Path(..., description="Unique report ID"),
    current_user: UserProfile = Depends(get_current_user)
):
    """
    GET /api/reports/{report_id}
    Retrieves full report detail with Markdown content.
    """
    rep = report_service.get_report(report_id)
    if not rep:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Report '{report_id}' not found in Reports Library."
        )

    if current_user.role != "admin" and rep.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: You can only view your own reports."
        )

    return rep


@router.delete("/reports/{report_id}", tags=["Reports Library"])
async def delete_report(
    report_id: str = Path(..., description="Unique report ID to delete"),
    current_user: UserProfile = Depends(get_current_user)
):
    """
    DELETE /api/reports/{report_id}
    Removes report from Reports Library with ownership authorization check.
    """
    try:
        success = report_service.delete_report(report_id, current_user)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Report '{report_id}' not found."
            )
        return {"success": True, "message": f"Report '{report_id}' deleted from Reports Library."}
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
