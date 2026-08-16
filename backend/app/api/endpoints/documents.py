import os
from typing import List, Optional
from fastapi import APIRouter, HTTPException, status, Path, Depends, Query
from fastapi.responses import FileResponse, Response
from loguru import logger
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.schemas.documents import DocumentListResponse, DocumentItem
from app.schemas.auth import UserProfile
from app.services.storage_service import storage_service
from app.api.middleware.auth_middleware import get_current_user
from app.core.database import get_db

from app.services.document_processor import document_processor
from app.schemas.document_chunk import DocumentChunkListResponse, DocumentChunkResponse
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.core.config import settings

router = APIRouter()


@router.get("/documents/stream-file", tags=["Documents"])
async def stream_document_file(
    doc_id: Optional[str] = Query(None, description="Document ID"),
    filename: Optional[str] = Query(None, description="Filename (e.g., 01_equipment_spec_v1.pdf)"),
    db: Session = Depends(get_db)
):
    """
    GET /api/documents/stream-file
    Serves physical PDF and text files inline for the in-app PDF Viewer.
    Supports robust multi-directory path resolution and chunk fallback.
    """
    from pathlib import Path

    target_file: Optional[Path] = None
    file_title = filename or "Document.pdf"
    clean_name = os.path.basename(filename) if filename else ""

    def find_file_in_dirs(search_filename: str) -> Optional[Path]:
        if not search_filename:
            return None
        c_name = os.path.basename(search_filename)
        search_dirs = [
            Path(settings.UPLOAD_DIRECTORY),
            Path("backend/uploads"),
            Path("uploads"),
            Path("import_docs"),
            Path("backend/import_docs"),
            Path("."),
            Path("backend"),
        ]
        for s_dir in search_dirs:
            if s_dir.exists():
                direct = s_dir / c_name
                if direct.exists() and direct.is_file():
                    return direct
                matches = list(s_dir.glob(f"*{c_name}"))
                if matches:
                    return matches[0]
        return None

    # 1. Try DB lookup by doc_id
    if doc_id:
        doc = db.query(Document).filter(Document.id == doc_id).first()
        if doc:
            file_title = doc.filename or doc.original_filename or file_title
            if doc.storage_path:
                sp = Path(doc.storage_path)
                if sp.exists() and sp.is_file():
                    target_file = sp
                else:
                    sp_backend = Path("backend") / doc.storage_path
                    if sp_backend.exists() and sp_backend.is_file():
                        target_file = sp_backend
            if not target_file:
                target_file = find_file_in_dirs(doc.filename) or find_file_in_dirs(doc.original_filename)

    # 2. Try lookup by filename
    if not target_file and clean_name:
        target_file = find_file_in_dirs(clean_name)
        if not target_file:
            doc = db.query(Document).filter(
                (Document.filename == clean_name) | (Document.original_filename == clean_name)
            ).first()
            if doc and doc.storage_path:
                sp = Path(doc.storage_path)
                if sp.exists() and sp.is_file():
                    target_file = sp
                else:
                    sp_backend = Path("backend") / doc.storage_path
                    if sp_backend.exists() and sp_backend.is_file():
                        target_file = sp_backend

    # 3. Serve physical file if found
    if target_file and target_file.exists():
        ext = target_file.suffix.lower()
        if ext == ".pdf":
            media_type = "application/pdf"
        elif ext in [".txt", ".md", ".json", ".log", ".csv", ".py", ".html"]:
            media_type = "text/plain; charset=utf-8"
        else:
            media_type = "application/octet-stream"

        return FileResponse(
            path=target_file,
            media_type=media_type,
            headers={"Content-Disposition": f"inline; filename=\"{file_title}\""}
        )

    # 4. Fallback: Check if document chunks exist in DB and return plain text
    if doc_id or clean_name:
        query_doc_id = doc_id
        if not query_doc_id and clean_name:
            doc_rec = db.query(Document).filter(
                (Document.filename == clean_name) | (Document.original_filename == clean_name)
            ).first()
            if doc_rec:
                query_doc_id = doc_rec.id

        if query_doc_id:
            chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == query_doc_id).order_by(DocumentChunk.chunk_index.asc()).all()
            if chunks:
                combined_text = f"# Document Content: {file_title}\n\n" + "\n\n".join(
                    [f"--- Page {c.page_number or 1} (Section: {c.section or 'General'}) ---\n{c.content}" for c in chunks]
                )
                return Response(
                    content=combined_text,
                    media_type="text/plain; charset=utf-8",
                    headers={"Content-Disposition": f"inline; filename=\"{file_title}\""}
                )

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Physical file or chunks for '{filename or doc_id}' not found on disk."
    )


@router.get("/documents/extracted-text", tags=["Documents"])
async def get_extracted_text(
    doc_id: Optional[str] = Query(None, description="Document ID"),
    filename: Optional[str] = Query(None, description="Filename"),
    db: Session = Depends(get_db),
    current_user: UserProfile = Depends(get_current_user)
):
    """
    GET /api/documents/extracted-text
    Extracts and returns clean human-readable text from PDF, DOCX, TXT files or DB chunks for exact document.
    """
    from pathlib import Path
    from app.services.text_extractor import text_extractor

    clean_name = os.path.basename(filename) if filename else ""

    # 1. Resolve document model
    doc = None
    if doc_id:
        doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc and clean_name:
        doc = db.query(Document).filter(
            (Document.filename == clean_name) | (Document.original_filename == clean_name)
        ).first()

    # 2. Try physical file text extraction
    target_file = None
    if doc and doc.storage_path:
        sp = Path(doc.storage_path)
        if sp.exists() and sp.is_file():
            target_file = sp
        else:
            sp_backend = Path("backend") / doc.storage_path
            if sp_backend.exists() and sp_backend.is_file():
                target_file = sp_backend

    if not target_file and clean_name:
        for s_dir in [Path(settings.UPLOAD_DIRECTORY), Path("backend/uploads"), Path("uploads"), Path("import_docs"), Path("backend/import_docs"), Path(".")]:
            if s_dir.exists():
                direct = s_dir / clean_name
                if direct.exists() and direct.is_file():
                    target_file = direct
                    break
                matches = list(s_dir.glob(f"*{clean_name}"))
                if matches:
                    target_file = matches[0]
                    break

    if target_file and target_file.exists():
        try:
            extracted_text = text_extractor.extract_text(target_file)
            if extracted_text and len(extracted_text.strip()) > 0:
                return Response(content=extracted_text, media_type="text/plain; charset=utf-8")
        except Exception as e:
            logger.warning(f"Error extracting text from {target_file}: {e}")

    # 3. Fallback to DB Chunks
    query_id = doc.id if doc else doc_id
    if query_id:
        chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == query_id).order_by(DocumentChunk.chunk_index.asc()).all()
        if chunks:
            combined = "\n\n".join([f"--- Page {c.page_number or 1} (Section: {c.section or 'General'}) ---\n{c.content}" for c in chunks])
            return Response(content=combined, media_type="text/plain; charset=utf-8")

    if doc and doc.summary:
        return Response(content=f"# {doc.title}\n\n{doc.summary}", media_type="text/plain; charset=utf-8")

    return Response(content="No extracted text available for this document.", media_type="text/plain; charset=utf-8")


@router.get("/documents", response_model=DocumentListResponse, tags=["Documents"])
async def get_documents(
    page: int = Query(1, description="Page number", ge=1),
    page_size: int = Query(20, description="Items per page", ge=1, le=100),
    user_id: Optional[str] = Query(None, description="Admin filter: target user_id"),
    current_user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    GET /api/documents
    List categorized research documents from SuperDocs with multi-user isolation.
    Now backed by PostgreSQL.
    """
    filter_user_id = current_user.id if current_user.role != "admin" else user_id
    docs = storage_service.get_all_documents(db, user_id_filter=filter_user_id)
    
    start_idx = (page - 1) * page_size
    end_idx = start_idx + page_size
    paginated_docs = docs[start_idx:end_idx]
    
    logger.info(f"Retrieving isolated document library for '{current_user.email}' ({len(paginated_docs)} returned, {len(docs)} total)")
    return DocumentListResponse(
        success=True,
        total_count=len(docs),
        data=paginated_docs
    )

@router.get("/documents/{doc_id}", response_model=DocumentItem, tags=["Documents"])
async def get_document(
    doc_id: str = Path(..., description="Unique document ID"),
    current_user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    GET /api/documents/{doc_id}
    Get metadata for a single document.
    """
    doc = storage_service.get_document(db, doc_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{doc_id}' not found."
        )

    if current_user.role != "admin" and doc.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: You can only view your own documents."
        )

    return doc


@router.get("/documents/{doc_id}/download", tags=["Documents"])
async def download_document(
    doc_id: str = Path(..., description="Unique document ID"),
    current_user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    GET /api/documents/{doc_id}/download
    Download physical document file with user isolation check.
    """
    doc = storage_service.get_document(db, doc_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{doc_id}' not found."
        )

    # Ownership check
    if current_user.role != "admin" and doc.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: You can only download your own documents."
        )

    file_path = storage_service.get_file_path_for_document(db, doc_id)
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


@router.post("/documents/{doc_id}/process", tags=["Documents"])
async def process_document(
    doc_id: str = Path(..., description="Unique document ID"),
    current_user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    POST /api/documents/{doc_id}/process
    Extract text, chunk it, and save chunks to DB.
    """
    doc = storage_service.get_document(db, doc_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{doc_id}' not found."
        )

    # Ownership check
    if current_user.role != "admin" and doc.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: You can only process your own documents."
        )

    try:
        result = document_processor.process(db, doc_id)
        if result["status"] == "failed":
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Processing failed: {result['error']}"
            )
        return result
    except FileNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error processing document {doc_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process document: {str(e)}"
        )

@router.get("/documents/{doc_id}/chunks", response_model=DocumentChunkListResponse, tags=["Documents"])
async def get_document_chunks(
    doc_id: str = Path(..., description="Unique document ID"),
    page: int = Query(1, description="Page number", ge=1),
    page_size: int = Query(20, description="Items per page", ge=1, le=100),
    current_user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    GET /api/documents/{doc_id}/chunks
    Get parsed chunks for a document.
    """
    doc = storage_service.get_document(db, doc_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{doc_id}' not found."
        )

    if current_user.role != "admin" and doc.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: You can only view your own documents."
        )

    total_chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc_id).count()
    
    start_idx = (page - 1) * page_size
    chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc_id)\
        .order_by(DocumentChunk.chunk_index.asc())\
        .offset(start_idx).limit(page_size).all()

    items = [
        DocumentChunkResponse(
            id=c.id,
            chunk_index=c.chunk_index,
            content=c.content,
            page_number=c.page_number,
            section=c.section
        ) for c in chunks
    ]

    return DocumentChunkListResponse(
        items=items,
        page=page,
        page_size=page_size,
        total=total_chunks
    )

@router.delete("/documents/{doc_id}", tags=["Documents"])
async def delete_document(
    doc_id: str = Path(..., description="Unique document ID to delete"),
    current_user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    DELETE /api/documents/{doc_id}
    Remove document with user ownership authorization.
    """
    doc = storage_service.get_document(db, doc_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{doc_id}' not found."
        )

    # Ownership check
    if current_user.role != "admin" and doc.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: You can only delete your own documents."
        )

    success = storage_service.delete_document(db, doc_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete document '{doc_id}'."
        )
    return {"success": True, "message": f"Document '{doc_id}' deleted."}


class CreateChunkRequest(BaseModel):
    content: str
    section: Optional[str] = "Custom Evidence"
    page_number: Optional[int] = 1


@router.post("/documents/{doc_id}/chunks", response_model=DocumentChunkResponse, tags=["Documents"])
async def create_custom_chunk(
    doc_id: str = Path(..., description="Target document ID"),
    req: CreateChunkRequest = ...,
    current_user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    POST /api/documents/{doc_id}/chunks
    Manually add a custom text chunk to a document, generate its pgvector embedding, and save to DB.
    """
    from sqlalchemy.sql import func
    from app.models.document import Document
    from app.services.embedding_service import embedding_service

    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document '{doc_id}' not found.")

    if current_user.role != "admin" and doc.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access forbidden: You can only add chunks to your own document.")

    existing_max_idx = db.query(func.max(DocumentChunk.chunk_index)).filter(DocumentChunk.document_id == doc_id).scalar() or 0
    next_idx = existing_max_idx + 1

    embeddings = embedding_service.generate_embeddings([req.content])
    emb = embeddings[0] if embeddings else None

    new_chunk = DocumentChunk(
        document_id=doc_id,
        chunk_index=next_idx,
        content=req.content,
        page_number=req.page_number or 1,
        section=req.section or "Custom Evidence",
        embedding=emb
    )
    db.add(new_chunk)

    doc.status = "ready"
    doc.chunk_count = (doc.chunk_count or 0) + 1
    db.commit()
    db.refresh(new_chunk)

    logger.info(f"Custom chunk '{new_chunk.id}' added to document '{doc_id}' with pgvector embedding.")
    return DocumentChunkResponse(
        id=new_chunk.id,
        chunk_index=new_chunk.chunk_index,
        content=new_chunk.content,
        page_number=new_chunk.page_number,
        section=new_chunk.section
    )
