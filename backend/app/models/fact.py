import uuid
from sqlalchemy import Column, String, Text, Float, Integer, DateTime, ForeignKey, Table
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


def generate_fact_id():
    return f"fact-{uuid.uuid4().hex[:12]}"


def generate_conflict_id():
    return f"conflict-{uuid.uuid4().hex[:12]}"


# Junction table connecting conflicts to conflicting facts
conflict_facts_table = Table(
    "conflict_facts",
    Base.metadata,
    Column("conflict_id", String, ForeignKey("document_conflicts.id", ondelete="CASCADE"), primary_key=True),
    Column("fact_id", String, ForeignKey("document_facts.id", ondelete="CASCADE"), primary_key=True),
)


class DocumentFact(Base):
    """
    Represents an individual structured fact extracted from a document chunk.
    Preserves exact provenance (document_id, chunk_id, page_number, section, source_text).
    """
    __tablename__ = "document_facts"

    id = Column(String, primary_key=True, index=True, default=generate_fact_id)
    document_id = Column(String, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_id = Column(String, nullable=False, index=True)
    document_name = Column(String, nullable=False)
    
    subject = Column(String, nullable=False, index=True)
    attribute = Column(String, nullable=False, index=True)
    value = Column(Text, nullable=False)
    normalized_value = Column(Float, nullable=True)
    unit = Column(String, nullable=True)
    fact_type = Column(String, nullable=False, default="general", index=True)
    confidence = Column(Float, default=1.0)
    
    source_text = Column(Text, nullable=True)
    page_number = Column(Integer, nullable=True)
    section = Column(String, nullable=True)
    metadata_ = Column("metadata", JSONB, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())


class DocumentConflict(Base):
    """
    Represents a detected contradiction or conflict across documents describing the same (subject, attribute).
    Statuses: open, under_review, resolved, unresolved
    Severities: low, medium, high
    """
    __tablename__ = "document_conflicts"

    id = Column(String, primary_key=True, index=True, default=generate_conflict_id)
    subject = Column(String, nullable=False, index=True)
    attribute = Column(String, nullable=False, index=True)
    status = Column(String, nullable=False, default="open", index=True)
    severity = Column(String, nullable=False, default="high")
    description = Column(Text, nullable=True)
    
    accepted_fact_id = Column(String, ForeignKey("document_facts.id", ondelete="SET NULL"), nullable=True)
    reviewer = Column(String, nullable=True)
    reviewer_notes = Column(Text, nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    # Relationship to conflicting facts via junction table
    conflicting_facts = relationship("DocumentFact", secondary=conflict_facts_table, backref="conflicts")
