"""
DocumentProcessor — Phase 1 + Phase 2 + Phase 3

Orchestrates: parse → chunk → embed → store.

Phase 3 additions:
- After chunking, generate embeddings for all chunks via EmbeddingService.
- Embeddings are stored on DocumentChunk.embedding.
- Document only reaches status="ready" if embedding succeeded.
- On embedding failure: status="failed", processing_error is set.
- Idempotency: embed_existing_chunks() skips chunks that already have embeddings.
- embed_existing_chunks(): for backfilling embeddings on already-chunked documents.
"""
from pathlib import Path
from typing import List
from sqlalchemy.orm import Session
from loguru import logger

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.document_parser import document_parser
from app.services.chunker import chunker
from app.services.embedding_service import embedding_service


class DocumentProcessor:

    def process(self, db: Session, document_id: str) -> dict:
        """
        Full pipeline: parse → chunk → embed → persist.
        Status transitions: uploaded → processing → ready | failed
        """
        doc = db.query(Document).filter(Document.id == document_id).first()
        if not doc:
            raise ValueError(f"Document {document_id} not found.")

        file_path = Path(doc.storage_path)
        if not file_path.exists():
            doc.status = "failed"
            doc.processing_error = "File missing on disk."
            db.commit()
            raise FileNotFoundError(
                f"Physical file for document {document_id} does not exist."
            )

        doc.status = "processing"
        doc.processing_error = None
        db.commit()

        try:
            # ── 1. Parse ─────────────────────────────────────────────────────
            ext = (
                doc.original_filename.split(".")[-1]
                if "." in doc.original_filename
                else "txt"
            )
            blocks = document_parser.parse(file_path, ext)

            pages = {b.get("page_number") for b in blocks if b.get("page_number") is not None}
            page_count = max(pages) if pages else 0

            # ── 2. Chunk ──────────────────────────────────────────────────────
            chunks_data = chunker.chunk(blocks)

            # ── 3. Idempotent save: delete old chunks, insert fresh ones ──────
            db.query(DocumentChunk).filter(
                DocumentChunk.document_id == document_id
            ).delete()

            db_chunks: List[DocumentChunk] = []
            for c_data in chunks_data:
                db_chunk = DocumentChunk(
                    document_id=document_id,
                    chunk_index=c_data["chunk_index"],
                    content=c_data["content"],
                    page_number=c_data["page_number"],
                    section=c_data["section"],
                )
                db_chunks.append(db_chunk)

            if db_chunks:
                db.bulk_save_objects(db_chunks)
            db.commit()

            # ── 4. Generate embeddings ────────────────────────────────────────
            # Re-query to get the persisted IDs so we can update by PK.
            persisted_chunks = (
                db.query(DocumentChunk)
                .filter(DocumentChunk.document_id == document_id)
                .order_by(DocumentChunk.chunk_index)
                .all()
            )

            texts = [c.content for c in persisted_chunks]
            logger.info(
                f"Generating embeddings for {len(texts)} chunks "
                f"(document {document_id})"
            )
            embeddings = embedding_service.generate_embeddings(texts)

            for chunk, emb in zip(persisted_chunks, embeddings):
                if emb:
                    chunk.embedding = emb

            db.commit()

            # ── 5. Mark ready ─────────────────────────────────────────────────
            doc.status = "ready"
            doc.page_count = page_count
            doc.chunk_count = len(db_chunks)
            db.commit()

            logger.info(
                f"Document {document_id} processed successfully: "
                f"{page_count} pages, {len(db_chunks)} chunks, embeddings stored."
            )
            return {
                "document_id": document_id,
                "status": "ready",
                "page_count": page_count,
                "chunk_count": len(db_chunks),
            }

        except Exception as e:
            logger.error(f"Processing failed for document {document_id}: {e}")
            db.rollback()
            doc = db.query(Document).filter(Document.id == document_id).first()
            if doc:
                doc.status = "failed"
                doc.processing_error = str(e)
                db.commit()
            return {
                "document_id": document_id,
                "status": "failed",
                "error": str(e),
            }

    def embed_existing_chunks(self, db: Session, document_id: str) -> dict:
        """
        Backfill embeddings for a document whose chunks already exist
        but have no embedding yet.

        Idempotent: skips chunks that already have an embedding.
        Does NOT re-create or delete chunks.
        """
        doc = db.query(Document).filter(Document.id == document_id).first()
        if not doc:
            raise ValueError(f"Document {document_id} not found.")

        # Only process chunks that are missing embeddings
        chunks_without_emb = (
            db.query(DocumentChunk)
            .filter(
                DocumentChunk.document_id == document_id,
                DocumentChunk.embedding.is_(None),
            )
            .order_by(DocumentChunk.chunk_index)
            .all()
        )

        if not chunks_without_emb:
            logger.info(
                f"All chunks for document {document_id} already have embeddings. "
                "Nothing to do."
            )
            return {
                "document_id": document_id,
                "embedded": 0,
                "skipped": True,
            }

        try:
            texts = [c.content for c in chunks_without_emb]
            logger.info(
                f"Backfilling embeddings for {len(texts)} chunks "
                f"(document {document_id})"
            )
            embeddings = embedding_service.generate_embeddings(texts)

            for chunk, emb in zip(chunks_without_emb, embeddings):
                if emb:
                    chunk.embedding = emb

            db.commit()

            logger.info(
                f"Embedded {len(chunks_without_emb)} chunks for document {document_id}."
            )
            return {
                "document_id": document_id,
                "embedded": len(chunks_without_emb),
                "skipped": False,
            }

        except Exception as e:
            logger.error(f"Embedding backfill failed for {document_id}: {e}")
            db.rollback()
            raise RuntimeError(f"Embedding backfill failed: {e}") from e


document_processor = DocumentProcessor()
