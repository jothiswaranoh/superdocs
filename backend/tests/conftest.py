"""
Test configuration for superdocs-ai-assistant backend.

Uses an in-memory SQLite database for fast isolated tests.
The document_chunks table uses PostgreSQL-only JSONB; it's excluded
from the SQLite schema since upload/document tests don't require it.
"""
import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.database import Base, get_db
from app.api.middleware.auth_middleware import get_current_user
from app.schemas.auth import UserProfile
from app.core.config import settings
from app.models.document import Document  # registers Document in metadata
from app.models.research_run import ResearchRun, ResearchRunStep

# ──────────────────────────────────────────────────────────────
# In-memory SQLite engine — only create tables that are SQLite-
# compatible.
# ──────────────────────────────────────────────────────────────
# Use PostgreSQL database for test suite (or fallback to postgresql container)
SQLALCHEMY_DATABASE_URL = settings.DATABASE_URL

engine = create_engine(SQLALCHEMY_DATABASE_URL)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Use Base.metadata to create schema if needed
Base.metadata.create_all(bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


def override_get_current_user():
    return UserProfile(
        id="test-user-1",
        email="test@superdocs.app",
        role="user",
        full_name="Test User",
        status="active",
        created_at="2026-01-01T00:00:00Z",
    )


app.dependency_overrides[get_db] = override_get_db
app.dependency_overrides[get_current_user] = override_get_current_user


@pytest.fixture(scope="session", autouse=True)
def setup_upload_dir():
    """Create a temp upload dir for tests and clean up after the session."""
    settings.UPLOAD_DIRECTORY = "/tmp/superdocs_test_uploads"
    os.makedirs(settings.UPLOAD_DIRECTORY, exist_ok=True)
    # Also re-point the already-instantiated storage_service to the test dir
    from app.services.storage_service import storage_service
    from pathlib import Path
    storage_service.upload_dir = Path(settings.UPLOAD_DIRECTORY)
    yield
    import shutil
    shutil.rmtree(settings.UPLOAD_DIRECTORY, ignore_errors=True)


@pytest.fixture(scope="function", autouse=True)
def clean_db():
    """Wipe test data between test functions for clean test isolation."""
    db = TestingSessionLocal()
    try:
        from app.models.fat import FATSignoff, FATDeviation, FATTestResultAttachment, FATRequirement, FATTestStep, FATProject
        from app.models.compliance import ComplianceFindingSource, ComplianceFinding, ComplianceRun
        from app.models.fact import DocumentConflict, DocumentFact
        from app.models.research_run import ResearchRunStep, ResearchRun
        from app.models.document_chunk import DocumentChunk
        from app.models.document import Document

        db.query(FATSignoff).delete()
        db.query(FATDeviation).delete()
        db.query(FATTestResultAttachment).delete()
        db.query(FATTestStep).delete()
        db.query(FATRequirement).delete()
        db.query(FATProject).delete()
        db.query(ComplianceFindingSource).delete()
        db.query(ComplianceFinding).delete()
        db.query(ComplianceRun).delete()
        db.query(DocumentConflict).delete()
        db.query(DocumentFact).delete()
        db.query(ResearchRunStep).delete()
        db.query(ResearchRun).delete()
        db.query(DocumentChunk).delete()
        db.query(Document).delete()
        db.commit()
    except Exception as e:
        db.rollback()
    finally:
        db.close()

    import shutil
    from pathlib import Path
    upload_dir = Path(settings.UPLOAD_DIRECTORY)
    if upload_dir.exists():
        shutil.rmtree(upload_dir, ignore_errors=True)
    upload_dir.mkdir(parents=True, exist_ok=True)
    yield


@pytest.fixture
def client():
    return TestClient(app)
