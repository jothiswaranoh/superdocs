from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from sqlalchemy import Index
from pgvector.sqlalchemy import Vector
from app.core.database import Base
from app.core.config import settings
import uuid


def generate_chunk_id():
    return f"chk-{uuid.uuid4().hex[:12]}"


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(String, primary_key=True, index=True, default=generate_chunk_id)
    document_id = Column(String, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    page_number = Column(Integer, nullable=True)
    section = Column(String, nullable=True)
    start_offset = Column(Integer, nullable=True)
    end_offset = Column(Integer, nullable=True)
    metadata_ = Column("metadata", JSONB, nullable=True)

    # Phase 3: pgvector embedding column.
    # Dimension is driven by EMBEDDING_DIMENSION config so it stays consistent with the model.
    embedding = Column(Vector(settings.EMBEDDING_DIMENSION), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    __table_args__ = (
        Index('ix_document_chunks_doc_id_idx', 'document_id', 'chunk_index'),
    )
