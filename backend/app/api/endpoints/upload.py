from fastapi import APIRouter, UploadFile, File, HTTPException, status, Depends
from loguru import logger
from sqlalchemy.orm import Session
from app.schemas.upload import UploadResponse, UploadJobData
from app.schemas.auth import UserProfile
from app.services.storage_service import storage_service
from app.api.middleware.auth_middleware import get_current_user
from app.utils.helpers import generate_uuid, current_iso_timestamp
from app.core.database import get_db
from app.core.config import settings
router = APIRouter()


@router.post("/upload", response_model=UploadResponse, tags=["Upload"])
async def upload_document(
    file: UploadFile = File(...),
    current_user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    POST /api/upload
    Upload a document file bound to the authenticated user's ownership (user_id & uploaded_by).
    """
    if not file.filename:
        logger.warning("Upload failed: Filename is empty.")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename cannot be empty."
        )

    ext = file.filename.split('.')[-1].lower() if '.' in file.filename else ''
    allowed_exts = ['pdf', 'docx', 'txt', 'md', 'json', 'csv', 'py', 'html', 'log']
    if ext not in allowed_exts:
        logger.warning(f"Upload failed: Unsupported file type '{ext}' for file '{file.filename}'.")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext}'. Allowed types: {', '.join(allowed_exts)}."
        )

    # Check file size safely
    file_size_bytes = getattr(file, 'size', None)
    if file_size_bytes is None:
        file.file.seek(0, 2)
        file_size_bytes = file.file.tell()
        file.file.seek(0)
    
    file_size_mb = file_size_bytes / (1024 * 1024)
  
    if file_size_mb > settings.MAX_UPLOAD_SIZE_MB:
        logger.warning(f"Upload failed: File '{file.filename}' exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB}MB.")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB}MB."
        )

    logger.info(f"Received upload for user '{current_user.email}': '{file.filename}' (Size: {file_size_mb:.2f}MB)")

    try:
        # Save file to storage directory and register ownership metadata in DB
        doc_item = await storage_service.save_file(
            db, 
            file, 
            user_id=current_user.id, 
            uploaded_by=current_user.email
        )

        # Process text extraction, chunking, and pgvector embeddings immediately
        try:
            from app.services.document_processor import document_processor
            proc_res = document_processor.process(db, doc_item.id)
            doc_item.status = proc_res.get("status", doc_item.status)
            doc_item.page_count = proc_res.get("page_count", doc_item.page_count)
            doc_item.chunk_count = proc_res.get("chunk_count", doc_item.chunk_count)
            doc_item.reason = "Document parsed and embedded into pgvector."
            superdocs_service.register_initial_document(doc_item)
        except Exception as pe:
            logger.warning(f"Auto document processing warning for '{doc_item.id}': {pe}")

        job_data = UploadJobData(
            job_id=doc_item.id,
            filename=doc_item.title,
            file_size_bytes=doc_item.size_bytes,
            content_type=file.content_type or "application/octet-stream",
            status=doc_item.status,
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
