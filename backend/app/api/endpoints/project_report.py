from fastapi import APIRouter, HTTPException, status, Depends
from loguru import logger
from app.schemas.project_report import ProjectReportResponse, ProjectReport
from app.schemas.auth import UserProfile
from app.services.project_analysis_service import project_analysis_service
from app.services.document_analysis_service import document_analysis_service
from app.services.report_service import report_service
from app.api.middleware.auth_middleware import get_current_user

router = APIRouter()


@router.post("/project-report", response_model=ProjectReportResponse, tags=["Project Report"])
async def generate_project_report(current_user: UserProfile = Depends(get_current_user)):
    """
    POST /api/project-report
    Generates Markdown project report and automatically records it into the Reports Library.
    """
    report = await project_analysis_service.generate_project_report(user=current_user)
    
    # Auto-save generated report to Reports Library
    report_service.save_report(
        title=report.title,
        report_type="Project Report",
        markdown_content=report.markdown_content,
        user=current_user,
        document_count=len(report.cross_document_action_items) or 1,
        report_id=report.superdocs_report_id
    )

    return ProjectReportResponse(
        success=True,
        message="Professional project report generated and saved to Reports Library",
        data=report
    )


@router.get("/project-report", response_model=ProjectReportResponse, tags=["Project Report"])
async def get_project_report(current_user: UserProfile = Depends(get_current_user)):
    """
    GET /api/project-report
    Retrieves current user's project report.
    """
    report = await project_analysis_service.get_project_report(user=current_user)
    return ProjectReportResponse(
        success=True,
        message="Project report retrieved successfully",
        data=report
    )


@router.post("/project-report/save-superdocs", tags=["Project Report"])
async def save_report_to_superdocs(
    report: ProjectReport,
    current_user: UserProfile = Depends(get_current_user)
):
    """
    POST /api/project-report/save-superdocs
    Explicitly saves/updates project report in SuperDocs store and Reports Library.
    """
    success = project_analysis_service.save_project_report_to_superdocs(report)
    report_service.save_report(
        title=report.title,
        report_type="Project Report",
        markdown_content=report.markdown_content,
        user=current_user,
        document_count=len(report.cross_document_action_items) or 1,
        report_id=report.superdocs_report_id
    )
    return {
        "success": success,
        "message": f"Project report '{report.superdocs_report_id or 'sd-report'}' saved to SuperDocs source of truth and Reports Library."
    }


@router.post("/documents/{doc_id}/summarize", tags=["Document Analysis"])
async def summarize_single_document(
    doc_id: str,
    current_user: UserProfile = Depends(get_current_user)
):
    """
    POST /api/documents/{doc_id}/summarize
    Generates AI summary strictly for a single specified document with ownership check.
    """
    try:
        summary_text = await document_analysis_service.summarize_document(doc_id)
        return {
            "success": True,
            "doc_id": doc_id,
            "summary": summary_text
        }
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Single document summarization failed for '{doc_id}': {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/documents/{doc_id}/action-items", tags=["Document Analysis"])
async def extract_single_document_action_items(
    doc_id: str,
    current_user: UserProfile = Depends(get_current_user)
):
    """
    POST /api/documents/{doc_id}/action-items
    Extracts action items and decisions strictly for a single specified document with ownership check.
    """
    try:
        action_items, decisions = await document_analysis_service.extract_action_items(doc_id)
        return {
            "success": True,
            "doc_id": doc_id,
            "action_items": [item.model_dump() for item in action_items],
            "decisions": decisions
        }
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Single document action item extraction failed for '{doc_id}': {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
