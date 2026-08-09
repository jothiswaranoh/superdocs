from fastapi import APIRouter, UploadFile, File, HTTPException, status, Depends
from loguru import logger
from app.schemas.upload import UploadResponse, UploadJobData
from app.schemas.auth import UserProfile
from app.services.storage_service import storage_service
from app.api.middleware.auth_middleware import get_current_user
from app.utils.helpers import generate_uuid, current_iso_timestamp

router = APIRouter()


@router.post("/upload", response_model=UploadResponse, tags=["Upload"])
async def upload_document(
    file: UploadFile = File(...),
    current_user: UserProfile = Depends(get_current_user)
):
    """
    POST /api/upload
    Upload a document file bound to the authenticated user's ownership (user_id & uploaded_by).
    """
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename cannot be empty."
        )

    job_id = f"job-{generate_uuid()[:8]}"
    logger.info(f"Received upload for user '{current_user.email}': '{file.filename}'. Job ID: {job_id}")

    try:
        # Save file to storage directory and register ownership metadata
        doc_item = await storage_service.save_file(file, job_id)
        doc_item.user_id = current_user.id
        doc_item.uploaded_by = current_user.email

        job_data = UploadJobData(
            job_id=job_id,
            filename=doc_item.title,
            file_size_bytes=doc_item.size_bytes,
            content_type=file.content_type or "application/octet-stream",
            status="indexed",
            uploaded_at=doc_item.uploaded_at
        )

        return UploadResponse(
            success=True,
            message=f"File '{file.filename}' successfully uploaded and bound to owner '{current_user.email}'.",
            data=job_data
        )
    except Exception as e:
        logger.error(f"Error processing file upload '{file.filename}': {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save file: {str(e)}"
        )
