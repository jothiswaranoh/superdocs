import uuid
from sqlalchemy import Column, String, Text, Integer, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from app.core.database import Base


def generate_run_id():
    return f"run-{uuid.uuid4().hex[:12]}"


def generate_step_id():
    return f"step-{uuid.uuid4().hex[:12]}"


class ResearchRun(Base):
    """
    Represents a persistent AI Research Analyst run.
    Statuses: pending, running, completed, failed, cancelled
    """
    __tablename__ = "research_runs"

    id = Column(String, primary_key=True, index=True, default=generate_run_id)
    question = Column(Text, nullable=False)
    status = Column(String, nullable=False, default="pending", index=True)
    current_step = Column(String, nullable=False, default="pending")
    result = Column(JSONB, nullable=True)
    proposed_result = Column(JSONB, nullable=True)
    review_status = Column(String, nullable=False, default="pending", index=True)
    review_decisions = Column(JSONB, nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    reviewer_notes = Column(Text, nullable=True)
    error = Column(Text, nullable=True)

    # Checkpoint and recovery fields (Phase 6)
    workflow_state = Column(JSONB, nullable=True)
    completed_steps = Column(JSONB, nullable=True)
    last_checkpoint_at = Column(DateTime(timezone=True), nullable=True)
    recovery_count = Column(Integer, default=0)
    locked_at = Column(DateTime(timezone=True), nullable=True)

    # Token usage metrics
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())


class ResearchRunStep(Base):
    """
    Represents an individual step/event within a ResearchRun.
    Step names: retrieve_evidence, analyze_evidence, generate_answer, validate_answer
    Statuses: pending, running, completed, failed, skipped
    """
    __tablename__ = "research_run_steps"

    id = Column(String, primary_key=True, index=True, default=generate_step_id)
    run_id = Column(String, ForeignKey("research_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    step_name = Column(String, nullable=False, index=True)
    status = Column(String, nullable=False, default="pending")
    input_summary = Column(Text, nullable=True)
    output_summary = Column(Text, nullable=True)
    error = Column(Text, nullable=True)

    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    metadata_ = Column("metadata", JSONB, nullable=True)
