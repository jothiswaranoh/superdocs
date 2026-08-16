import uuid
from sqlalchemy import Column, String, Text, Float, Integer, Boolean, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


def generate_ruleset_id():
    return f"ruleset-{uuid.uuid4().hex[:12]}"


def generate_rule_id():
    return f"rule-{uuid.uuid4().hex[:12]}"


def generate_compl_run_id():
    return f"compl-run-{uuid.uuid4().hex[:12]}"


def generate_finding_id():
    return f"finding-{uuid.uuid4().hex[:12]}"


def generate_source_id():
    return f"find-src-{uuid.uuid4().hex[:12]}"


class ComplianceRuleSet(Base):
    """
    Represents a reusable group of compliance rules (e.g., Equipment Safety Checklist).
    """
    __tablename__ = "compliance_rule_sets"

    id = Column(String, primary_key=True, index=True, default=generate_ruleset_id)
    name = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=True)
    version = Column(Integer, default=1)
    enabled = Column(Boolean, default=True, index=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    rules = relationship("ComplianceRule", backref="rule_set", cascade="all, delete-orphan")


class ComplianceRule(Base):
    """
    Represents a data-driven compliance requirement rule.
    Rule types: presence, exact_requirement, numeric_threshold, allowed_values, date_requirement, cross_document_consistency, evidence_requirement.
    """
    __tablename__ = "compliance_rules"

    id = Column(String, primary_key=True, index=True, default=generate_rule_id)
    rule_set_id = Column(String, ForeignKey("compliance_rule_sets.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=True)
    rule_text = Column(Text, nullable=False)
    category = Column(String, nullable=False, default="General", index=True)
    severity = Column(String, nullable=False, default="high")
    rule_type = Column(String, nullable=False, default="presence")
    version = Column(Integer, default=1)
    enabled = Column(Boolean, default=True, index=True)
    metadata_ = Column("metadata", JSONB, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())


class ComplianceRun(Base):
    """
    Represents an execution run of compliance evaluation over documents.
    Statuses: pending, running, awaiting_review, completed, failed, cancelled
    Supports Phase 6 per-rule checkpointing via workflow_state & completed_rules.
    """
    __tablename__ = "compliance_runs"

    id = Column(String, primary_key=True, index=True, default=generate_compl_run_id)
    research_run_id = Column(String, ForeignKey("research_runs.id", ondelete="SET NULL"), nullable=True, index=True)
    rule_set_id = Column(String, ForeignKey("compliance_rule_sets.id", ondelete="CASCADE"), nullable=False, index=True)
    rule_set_version = Column(Integer, default=1)
    status = Column(String, nullable=False, default="pending", index=True)
    current_rule = Column(String, nullable=True)
    completed_rules = Column(JSONB, nullable=True)
    findings_count = Column(Integer, default=0)

    # Checkpoint & Recovery (Phase 6)
    workflow_state = Column(JSONB, nullable=True)
    last_checkpoint_at = Column(DateTime(timezone=True), nullable=True)
    recovery_count = Column(Integer, default=0)
    error = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    findings = relationship("ComplianceFinding", backref="compliance_run", cascade="all, delete-orphan")


class ComplianceFinding(Base):
    """
    Represents an individual rule evaluation finding with evidence provenance and item-level review state.
    Statuses: pass, fail, insufficient_evidence, conflict, not_applicable
    Review statuses: pending, approved, rejected
    """
    __tablename__ = "compliance_findings"

    id = Column(String, primary_key=True, index=True, default=generate_finding_id)
    compliance_run_id = Column(String, ForeignKey("compliance_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    rule_id = Column(String, ForeignKey("compliance_rules.id", ondelete="CASCADE"), nullable=False, index=True)
    rule_version = Column(Integer, default=1)
    rule_name = Column(String, nullable=False)

    status = Column(String, nullable=False, default="insufficient_evidence", index=True)
    severity = Column(String, nullable=False, default="high")
    summary = Column(Text, nullable=False)
    details = Column(Text, nullable=True)
    confidence = Column(Float, default=1.0)

    review_status = Column(String, nullable=False, default="pending", index=True)
    reviewer = Column(String, nullable=True)
    reviewer_notes = Column(Text, nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    sources = relationship("ComplianceFindingSource", backref="finding", cascade="all, delete-orphan")


class ComplianceFindingSource(Base):
    """
    Exact evidence source provenance linking a compliance finding to document chunks.
    """
    __tablename__ = "compliance_finding_sources"

    id = Column(String, primary_key=True, index=True, default=generate_source_id)
    finding_id = Column(String, ForeignKey("compliance_findings.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(String, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_id = Column(String, nullable=False, index=True)
    document_name = Column(String, nullable=False)
    page_number = Column(Integer, nullable=True)
    section = Column(String, nullable=True)
    source_text = Column(Text, nullable=False)
    relevance = Column(Float, default=1.0)
