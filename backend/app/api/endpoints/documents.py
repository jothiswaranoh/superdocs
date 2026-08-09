from typing import List, Optional
from fastapi import APIRouter, HTTPException, status, Path, Depends, Query
from fastapi.responses import FileResponse
from loguru import logger
from app.schemas.documents import DocumentListResponse, DocumentItem
from app.schemas.auth import UserProfile
from app.services.superdocs_service import superdocs_service
from app.services.storage_service import storage_service
from app.api.middleware.auth_middleware import get_current_user

router = APIRouter()


@router.get("/documents", response_model=DocumentListResponse, tags=["Documents"])
async def get_documents(
    user_id: Optional[str] = Query(None, description="Admin filter: target user_id"),
    current_user: UserProfile = Depends(get_current_user)
):
    """
    GET /api/documents
    List categorized research documents from SuperDocs with multi-user isolation:
    - Normal user: returns ONLY their own documents.
    - Admin user: returns all documents (or filtered by user_id query parameter).
    """
    docs = superdocs_service.get_all_documents(user=current_user, user_id_filter=user_id)
    logger.info(f"Retrieving isolated document library for '{current_user.email}' ({len(docs)} documents)")
    return DocumentListResponse(
        success=True,
        total_count=len(docs),
        data=docs
    )


@router.get("/documents/{doc_id}/download", tags=["Documents"])
async def download_document(
    doc_id: str = Path(..., description="Unique document ID"),
    current_user: UserProfile = Depends(get_current_user)
):
    """
    GET /api/documents/{doc_id}/download
    Download physical document file with user isolation check.
    """
    doc = superdocs_service.get_document(doc_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{doc_id}' not found in SuperDocs."
        )

    # Ownership check
    if current_user.role != "admin" and getattr(doc, "user_id", None) != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: You can only download your own documents."
        )

    file_path = storage_service.get_file_path_for_document(doc_id)
    if not file_path or not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Physical file for '{doc.title}' does not exist on disk."
        )

    logger.info(f"Serving download for physical file '{file_path}' (User: {current_user.email})")
    return FileResponse(
        path=file_path,
        filename=doc.title,
        media_type="application/octet-stream"
    )


@router.delete("/documents/{doc_id}", tags=["Documents"])
async def delete_document(
    doc_id: str = Path(..., description="Unique document ID to delete"),
    current_user: UserProfile = Depends(get_current_user)
):
    """
    DELETE /api/documents/{doc_id}
    Remove document with user ownership authorization.
    """
    doc = superdocs_service.get_document(doc_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{doc_id}' not found in SuperDocs."
        )

    # Ownership check
    if current_user.role != "admin" and getattr(doc, "user_id", None) != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: You can only delete your own documents."
        )

    success = storage_service.delete_document(doc_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{doc_id}' not found or could not be deleted."
        )
    return {"success": True, "message": f"Document '{doc_id}' deleted from SuperDocs."}
