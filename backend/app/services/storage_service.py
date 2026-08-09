import os
import shutil
from pathlib import Path
from typing import List, Optional, Dict, Any
from fastapi import UploadFile
from loguru import logger

from app.core.config import settings
from app.schemas.documents import DocumentItem
from app.services.superdocs_service import superdocs_service
from app.utils.helpers import current_iso_timestamp, generate_uuid


class StorageService:
    """Service to manage physical document storage on disk and delegate metadata to SuperDocs."""

    def __init__(self):
        self.upload_dir = Path(settings.UPLOAD_DIRECTORY)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        
        # Seed initial knowledge base documents into SuperDocs source of truth
        initial_docs = [
            DocumentItem(
                id="doc-101",
                title="SuperDocs AI Architecture Whitepaper.pdf",
                file_type="PDF",
                size_bytes=2458000,
                uploaded_at="2026-07-25T14:30:00Z",
                tags=["Architecture", "AI Specs", "Core"],
                status="indexed",
                summary="Comprehensive overview of SuperDocs AI pipeline, vector indexing, and MCP tool distribution.",
                author="Dr. Alex Rivera",
                category="Architecture",
                confidence=0.98,
                reason="Document specifies core system architecture and MCP pipeline design.",
                superdocs_id="sd-101",
                sync_status="synced"
            ),
            DocumentItem(
                id="doc-102",
                title="Quarterly Technical Research Report Q2.docx",
                file_type="DOCX",
                size_bytes=1240000,
                uploaded_at="2026-07-24T09:15:00Z",
                tags=["Research", "Quarterly", "Report"],
                status="indexed",
                summary="Synthetic analysis of developer productivity, model latency, and retrieval accuracy benchmarks.",
                author="Engineering Team",
                category="Research",
                confidence=0.95,
                reason="Document contains empirical research benchmarks and performance study.",
                superdocs_id="sd-102",
                sync_status="synced"
            ),
            DocumentItem(
                id="doc-103",
                title="FastAPI & React Integration Guide.md",
                file_type="Markdown",
                size_bytes=48500,
                uploaded_at="2026-07-26T00:10:00Z",
                tags=["Guide", "Frontend", "Backend"],
                status="indexed",
                summary="Step-by-step developer tutorial for connecting React 19 SPA with FastAPI asynchronous backend.",
                author="DevRel Team",
                category="Engineering",
                confidence=0.96,
                reason="Document provides technical implementation guide for FastAPI and React integration.",
                superdocs_id="sd-103",
                sync_status="synced"
            ),
        ]

        for doc in initial_docs:
            superdocs_service.register_initial_document(doc)

        self._sync_existing_files()
        logger.info("StorageService initialized and synced with SuperDocs source of truth.")

    def _sync_existing_files(self):
        """Scans the uploads directory and registers files into SuperDocs."""
        if not self.upload_dir.exists():
            return
        
        for file_path in self.upload_dir.iterdir():
            if file_path.is_file() and not file_path.name.startswith("."):
                file_id = f"doc-{file_path.stem}"
                if not superdocs_service.get_document(file_id):
                    ext = file_path.suffix.lstrip(".").upper() or "FILE"
                    summary = self._extract_summary(file_path)
                    
                    doc_item = DocumentItem(
                        id=file_id,
                        title=file_path.name.split("_", 1)[-1] if "_" in file_path.name else file_path.name,
                        file_type=ext,
                        size_bytes=file_path.stat().st_size,
                        uploaded_at=current_iso_timestamp(),
                        tags=["Uploaded", ext],
                        status="indexed",
                        summary=summary,
                        author="User",
                        category="Uncategorized",
                        confidence=0.0,
                        reason="Uploaded document pending AI analysis.",
                        superdocs_id=f"sd-{file_path.stem}",
                        sync_status="synced"
                    )
                    superdocs_service.register_initial_document(doc_item)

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

    async def save_file(self, file: UploadFile, job_id: str) -> DocumentItem:
        """Saves physical upload file to disk and registers with SuperDocs."""
        original_name = file.filename or "file.bin"
        safe_filename = f"{job_id}_{original_name}"
        destination = self.upload_dir / safe_filename

        with destination.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        file_size = destination.stat().st_size
        ext = Path(original_name).suffix.lstrip(".").upper() or "FILE"
        summary = self._extract_summary(destination)
        
        doc_id = f"doc-{job_id}"
        superdocs_id = f"sd-{job_id}"
        
        doc_item = DocumentItem(
            id=doc_id,
            title=original_name,
            file_type=ext,
            size_bytes=file_size,
            uploaded_at=current_iso_timestamp(),
            tags=["Uploaded", ext],
            status="indexed",
            summary=summary,
            author="Uploaded User",
            category="Uncategorized",
            confidence=0.0,
            reason="Uploaded document pending AI categorization.",
            superdocs_id=superdocs_id,
            sync_status="synced"
        )
        
        superdocs_service.register_initial_document(doc_item)
        logger.info(f"File saved to disk '{destination}' and registered in SuperDocs with ID: {superdocs_id}")
        return doc_item

    def get_all_documents(self) -> List[DocumentItem]:
        """Returns all documents from SuperDocs source of truth."""
        return superdocs_service.get_all_documents()

    def get_document(self, doc_id: str) -> Optional[DocumentItem]:
        """Returns document by ID from SuperDocs."""
        return superdocs_service.get_document(doc_id)

    def get_file_path_for_document(self, doc_id: str) -> Optional[Path]:
        """Finds matching physical file on disk for a given doc_id."""
        job_prefix = doc_id.replace("doc-", "")
        for path in self.upload_dir.iterdir():
            if path.is_file() and (path.name.startswith(job_prefix) or doc_id in path.name):
                return path
        return None

    def delete_document(self, doc_id: str) -> bool:
        """Deletes physical file from disk and removes entry from SuperDocs."""
        file_path = self.get_file_path_for_document(doc_id)
        if file_path and file_path.exists():
            try:
                file_path.unlink()
                logger.info(f"Deleted physical file: {file_path}")
            except Exception as e:
                logger.error(f"Failed to delete physical file {file_path}: {e}")
        return superdocs_service.delete_document(doc_id)


storage_service = StorageService()
