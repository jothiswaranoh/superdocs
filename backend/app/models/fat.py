import uuid
from sqlalchemy import Column, String, Text, Float, Integer, Boolean, DateTime, ForeignKey, Table
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


def generate_fat_proj_id():
    return f"fat-proj-{uuid.uuid4().hex[:12]}"


def generate_req_id():
    return f"req-{uuid.uuid4().hex[:12]}"


def generate_step_id():
    return f"step-{uuid.uuid4().hex[:12]}"


def generate_att_id():
    return f"att-{uuid.uuid4().hex[:12]}"


def generate_dev_id():
    return f"dev-{uuid.uuid4().hex[:12]}"


def generate_sign_id():
    return f"sign-{uuid.uuid4().hex[:12]}"


# Junction table connecting requirements to test steps for dynamic traceability
fat_requirement_test_steps_table = Table(
    "fat_requirement_test_steps",
    Base.metadata,
    Column("requirement_id", String, ForeignKey("fat_requirements.id", ondelete="CASCADE"), primary_key=True),
    Column("test_step_id", String, ForeignKey("fat_test_steps.id", ondelete="CASCADE"), primary_key=True),
)


class FATProject(Base):
    """
    Represents a Factory Acceptance Test (FAT) & Commissioning Protocol project.
    Statuses: draft, generating, awaiting_review, approved, in_execution, completed, exported, failed
    """
    __tablename__ = "fat_projects"

    id = Column(String, primary_key=True, index=True, default=generate_fat_proj_id)
    name = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=True)
    status = Column(String, nullable=False, default="draft", index=True)

    equipment_document_id = Column(String, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    requirements_document_id = Column(String, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    research_run_id = Column(String, ForeignKey("research_runs.id", ondelete="SET NULL"), nullable=True, index=True)
    research_run_ids = Column(JSONB, nullable=True, default=list)

    created_by = Column(String, nullable=True, default="engineer")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    research_run = relationship("ResearchRun", backref="fat_projects")
    requirements = relationship("FATRequirement", backref="project", cascade="all, delete-orphan")
    test_steps = relationship("FATTestStep", backref="project", cascade="all, delete-orphan")
    deviations = relationship("FATDeviation", backref="project", cascade="all, delete-orphan")
    signoffs = relationship("FATSignoff", backref="project", cascade="all, delete-orphan")


class FATRequirement(Base):
    """
    Customer requirement extracted from requirements document with exact source provenance.
    """
    __tablename__ = "fat_requirements"

    id = Column(String, primary_key=True, index=True, default=generate_req_id)
    fat_project_id = Column(String, ForeignKey("fat_projects.id", ondelete="CASCADE"), nullable=False, index=True)
    requirement_code = Column(String, nullable=False, index=True)  # REQ-001
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String, nullable=False, default="General")
    priority = Column(String, nullable=False, default="high")
    status = Column(String, nullable=False, default="uncovered")  # covered, uncovered, needs_review, not_applicable

    source_document_id = Column(String, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    source_chunk_id = Column(String, nullable=True)
    page_number = Column(Integer, nullable=True)
    section = Column(String, nullable=True)
    source_text = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    # Relationship to test steps via junction table
    test_steps = relationship("FATTestStep", secondary=fat_requirement_test_steps_table, backref="requirements")


class FATTestStep(Base):
    """
    Generated numbered FAT test step.
    Result statuses: pending, pass, fail, not_tested, not_applicable
    """
    __tablename__ = "fat_test_steps"

    id = Column(String, primary_key=True, index=True, default=generate_step_id)
    fat_project_id = Column(String, ForeignKey("fat_projects.id", ondelete="CASCADE"), nullable=False, index=True)
    step_number = Column(Integer, nullable=False, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    procedure = Column(Text, nullable=False)
    acceptance_criteria = Column(Text, nullable=False)
    expected_result = Column(Text, nullable=False)
    actual_result = Column(Text, nullable=True)
    result_status = Column(String, nullable=False, default="pending", index=True)
    notes = Column(Text, nullable=True)
    status = Column(String, nullable=False, default="pending")  # pending, needs_review, approved

    source_chunk_ids = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    attachments = relationship("FATTestResultAttachment", backref="test_step", cascade="all, delete-orphan")
    deviations = relationship("FATDeviation", backref="test_step", cascade="all, delete-orphan")


class FATTestResultAttachment(Base):
    """
    Photo / document attachment for test execution.
    """
    __tablename__ = "fat_test_result_attachments"

    id = Column(String, primary_key=True, index=True, default=generate_att_id)
    test_step_id = Column(String, ForeignKey("fat_test_steps.id", ondelete="CASCADE"), nullable=False, index=True)
    file_name = Column(String, nullable=False)
    storage_path = Column(String, nullable=False)
    content_type = Column(String, nullable=False, default="image/png")
    file_size = Column(Integer, default=0)

    created_at = Column(DateTime(timezone=True), server_default=func.now())


class FATDeviation(Base):
    """
    Deviation logged automatically on test failure or manually by engineer.
    Statuses: open, under_review, resolved, accepted, closed
    """
    __tablename__ = "fat_deviations"

    id = Column(String, primary_key=True, index=True, default=generate_dev_id)
    fat_project_id = Column(String, ForeignKey("fat_projects.id", ondelete="CASCADE"), nullable=False, index=True)
    test_step_id = Column(String, ForeignKey("fat_test_steps.id", ondelete="SET NULL"), nullable=True, index=True)
    deviation_number = Column(String, nullable=False, index=True)  # DEV-001
    description = Column(Text, nullable=False)
    severity = Column(String, nullable=False, default="high")  # low, medium, high, critical
    status = Column(String, nullable=False, default="open", index=True)
    owner = Column(String, nullable=True, default="engineer")
    resolution = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())


class FATSignoff(Base):
    """
    Sign-off record for supplier & customer representatives.
    """
    __tablename__ = "fat_signoffs"

    id = Column(String, primary_key=True, index=True, default=generate_sign_id)
    fat_project_id = Column(String, ForeignKey("fat_projects.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String, nullable=False)  # supplier, customer
    representative_name = Column(String, nullable=False)
    signature_data = Column(Text, nullable=True)
    signed_at = Column(DateTime(timezone=True), server_default=func.now())
