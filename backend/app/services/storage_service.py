import os
import shutil
from pathlib import Path
from typing import List, Optional
from fastapi import UploadFile
from loguru import logger
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.document import Document
from app.schemas.documents import DocumentItem
from app.utils.helpers import current_iso_timestamp, generate_uuid


class StorageService:
    """Service to manage physical document storage on disk and database records."""

    def __init__(self):
        self.upload_dir = Path(settings.UPLOAD_DIRECTORY)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        logger.info("StorageService initialized with local storage.")

    def _extract_summary(self, path: Path) -> str:
        """Attempts to read text content snippet from uploaded file."""
        ext = path.suffix.lower()
        if ext in [".txt", ".md", ".json", ".py", ".csv", ".html", ".log"]:
            try:
                content = path.read_text(encoding="utf-8", errors="ignore")
                snippet = content.strip()[:300]
                if len(content) > 300:
                    snippet += "..."
                return snippet if snippet else f"Uploaded {ext.upper()} document."
            except Exception as e:
                logger.warning(f"Could not read text from {path}: {e}")
        return f"Real document uploaded to workspace ({ext.upper()} file format)."

    async def save_file(self, db: Session, file: UploadFile, user_id: str, uploaded_by: str) -> DocumentItem:
        """Saves physical upload file to disk and registers with Postgres DB."""
        original_name = file.filename or "file.bin"
        
        # Path traversal protection
        safe_name = os.path.basename(original_name)
        
        job_id = generate_uuid()
        safe_filename = f"{job_id}_{safe_name}"
        destination = self.upload_dir / safe_filename

        # Reset the underlying file pointer to the start before saving.
        # We use the underlying sync file object directly to avoid async seek/read
        # complications with SpooledTemporaryFile behavior differences between
        # in-memory and on-disk modes. shutil.copyfileobj is the canonical approach.
        file.file.seek(0)
        with destination.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        file_size = destination.stat().st_size
        ext = Path(safe_name).suffix.lstrip(".").upper() or "FILE"
        summary = self._extract_summary(destination)
        
        doc_model = Document(
            filename=safe_name,
            original_filename=original_name,
            content_type=file.content_type or "application/octet-stream",
            file_size=file_size,
            storage_path=str(destination),
            status="uploaded",
            user_id=user_id,
            uploaded_by=uploaded_by
        )
        
        try:
            db.add(doc_model)
            db.commit()
            db.refresh(doc_model)
            logger.info(f"File saved to disk '{destination}' and registered in DB with ID: {doc_model.id}")
            return self._map_to_schema(doc_model, ext, summary)
        except Exception as e:
            db.rollback()
            if destination.exists():
                destination.unlink()
            logger.error(f"Failed to register document in DB. Cleaned up orphan file '{destination}'. Error: {e}")
            raise e

    def _map_to_schema(self, doc: Document, ext: str = "FILE", summary: str = "") -> DocumentItem:
        chunks_count = doc.chunk_count
        if chunks_count is None and hasattr(doc, 'chunks') and doc.chunks:
            chunks_count = len(doc.chunks)

        return DocumentItem(
            id=doc.id,
            title=doc.filename,
            file_type=ext,
            size_bytes=doc.file_size,
            uploaded_at=doc.created_at.isoformat() if doc.created_at else "",
            tags=["Uploaded", ext],
            status=doc.status,
            summary=summary or (f"Document processed with {chunks_count or 0} chunk(s)." if doc.status == "ready" else "Document uploaded."),
            author="User",
            category="Uncategorized",
            confidence=0.0,
            reason="Uploaded document pending AI analysis." if doc.status == "uploaded" else "Document parsed and embedded into pgvector.",
            superdocs_id=f"sd-{doc.id}",
            sync_status="synced",
            user_id=doc.user_id,
            uploaded_by=doc.uploaded_by,
            page_count=doc.page_count,
            chunk_count=chunks_count,
            processing_error=doc.processing_error
        )

    def get_all_documents(self, db: Session, user_id_filter: Optional[str] = None) -> List[DocumentItem]:
        query = db.query(Document)
        if user_id_filter:
            query = query.filter(
                (Document.user_id == user_id_filter) |
                (Document.user_id.is_(None)) |
                (Document.user_id == "usr-admin-001")
            )
        docs = query.order_by(Document.created_at.desc()).all()
        
        # Clean up orphan DB records whose physical file is missing on disk, and auto-process pending documents
        from app.services.document_processor import document_processor
        from app.services.superdocs_service import superdocs_service
        
        valid_docs = []
        for d in docs:
            file_p = Path(d.storage_path) if d.storage_path else None
            if not file_p or not file_p.exists():
                logger.info(f"Cleaning up orphan DB document '{d.id}' ({d.filename}) whose physical file is missing from disk.")
                try:
                    db.delete(d)
                    db.commit()
                except Exception as de:
                    logger.warning(f"Failed to delete orphan DB document '{d.id}': {de}")
                continue
            
            if d.status == "uploaded" or d.chunk_count is None:
                try:
                    document_processor.process(db, d.id)
                    db.refresh(d)
                except Exception as e:
                    logger.warning(f"Auto process document '{d.id}' during listing warning: {e}")
            valid_docs.append(d)

        items = [self._map_to_schema(d, Path(d.filename).suffix.lstrip(".").upper() or "FILE") for d in valid_docs]
        
        for item in items:
            superdocs_service.register_initial_document(item)
            
        return items

    def get_document(self, db: Session, doc_id: str) -> Optional[DocumentItem]:
        doc = db.query(Document).filter(Document.id == doc_id).first()
        if not doc:
            return None
        return self._map_to_schema(doc, Path(doc.filename).suffix.lstrip(".").upper() or "FILE")
        
    def get_document_model(self, db: Session, doc_id: str) -> Optional[Document]:
        return db.query(Document).filter(Document.id == doc_id).first()

    def get_file_path_for_document(self, db: Session, doc_id: str) -> Optional[Path]:
        doc = self.get_document_model(db, doc_id)
        if not doc:
            return None
        path = Path(doc.storage_path)
        if path.exists():
            return path
        return None

    def delete_document(self, db: Session, doc_id: str) -> bool:
        doc = self.get_document_model(db, doc_id)
        if not doc:
            return False
            
        file_path = Path(doc.storage_path)
        if file_path.exists():
            try:
                file_path.unlink()
                logger.info(f"Deleted physical file: {file_path}")
            except Exception as e:
                logger.error(f"Failed to delete physical file {file_path}: {e}")
                
        db.delete(doc)
        db.commit()
        return True


storage_service = StorageService()
