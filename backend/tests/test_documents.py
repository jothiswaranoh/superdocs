"""
Regression tests for document upload flow.

Key regression: Content-Type header without boundary broke multipart parsing.
When axios sends FormData, it must auto-generate the Content-Type boundary.
Manually setting 'Content-Type: multipart/form-data' without the boundary
causes python-multipart to fail to parse the body, resulting in 0-byte files
or 400 errors.

The backend fix: storage_service uses file.file.seek(0) + shutil.copyfileobj
on the underlying sync file object, which is the canonical reliable approach.
"""
import os
import shutil
from pathlib import Path
import pytest
from app.core.config import settings


# ────────────────────────────────────────────────────
# Helper: Upload a file and return (response, doc_id)
# ────────────────────────────────────────────────────

def _upload(client, tmp_path, filename, content, content_type="text/plain"):
    file_path = tmp_path / filename
    if isinstance(content, str):
        file_path.write_text(content, encoding="utf-8")
    else:
        file_path.write_bytes(content)
    with open(file_path, "rb") as f:
        resp = client.post(
            "/api/upload",
            files={"file": (filename, f, content_type)},
        )
    return resp


def _get_physical_path(doc_id: str) -> Path:
    """Return the physical path of the uploaded file from the test upload dir."""
    upload_dir = Path(settings.UPLOAD_DIRECTORY)
    matches = list(upload_dir.glob(f"*_{doc_id.replace('doc-', '')}*"))
    # Find file whose name contains the uuid portion of doc_id
    # More reliable: scan all files and match by listing documents
    return upload_dir  # Used separately below


# ────────────────────────────────────────────────────
# Basic health
# ────────────────────────────────────────────────────

def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200


# ────────────────────────────────────────────────────
# Core regression: file bytes are written correctly
# ────────────────────────────────────────────────────

def test_upload_pdf_file_content_written_correctly(client, tmp_path):
    """
    REGRESSION TEST: Verify that uploaded file content is fully written to disk.

    Root cause: storage_service previously used async seek+read which could
    yield 0-byte files. Fix: use file.file.seek(0) + shutil.copyfileobj.
    """
    expected_content = b"fake pdf binary content for regression test"

    resp = _upload(client, tmp_path, "test.pdf", expected_content, "application/pdf")

    assert resp.status_code == 200, f"Upload failed: {resp.text}"
    data = resp.json()
    assert data["success"] is True
    assert data["data"]["filename"] == "test.pdf"
    assert data["data"]["status"] in ("uploaded", "ready", "processing", "failed")
    assert data["data"]["file_size_bytes"] == len(expected_content), (
        f"REGRESSION: file_size_bytes={data['data']['file_size_bytes']} "
        f"but expected {len(expected_content)}. File was not written correctly."
    )

    # Find the saved file on disk
    upload_dir = Path(settings.UPLOAD_DIRECTORY)
    saved_files = [f for f in upload_dir.iterdir() if f.name.endswith("_test.pdf")]
    assert len(saved_files) == 1, f"Expected 1 saved file, found: {saved_files}"

    saved_file = saved_files[0]
    assert saved_file.exists(), "Saved file does not exist on disk"
    assert saved_file.stat().st_size > 0, (
        "REGRESSION: Uploaded file is 0 bytes on disk. "
        "This means the file pointer was not reset before writing."
    )
    assert saved_file.stat().st_size == len(expected_content), (
        f"REGRESSION: File size mismatch. Got {saved_file.stat().st_size} bytes, "
        f"expected {len(expected_content)} bytes."
    )
    assert saved_file.read_bytes() == expected_content, (
        "REGRESSION: File content on disk does not match uploaded content."
    )


def test_upload_docx_file_content_written_correctly(client, tmp_path):
    """REGRESSION: DOCX upload writes correct bytes to disk."""
    expected_content = b"PK fake docx content bytes"
    resp = _upload(
        client,
        tmp_path,
        "test.docx",
        expected_content,
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["data"]["file_size_bytes"] == len(expected_content), (
        f"REGRESSION: DOCX file size mismatch: {data['data']['file_size_bytes']} != {len(expected_content)}"
    )

    upload_dir = Path(settings.UPLOAD_DIRECTORY)
    saved_files = [f for f in upload_dir.iterdir() if f.name.endswith("_test.docx")]
    assert len(saved_files) == 1
    assert saved_files[0].read_bytes() == expected_content


def test_upload_txt_file_content_written_correctly(client, tmp_path):
    """REGRESSION: TXT upload writes correct bytes to disk."""
    expected_content = "Hello SuperDocs! This is a text file upload regression test.\n"
    resp = _upload(client, tmp_path, "test.txt", expected_content, "text/plain")
    assert resp.status_code == 200

    upload_dir = Path(settings.UPLOAD_DIRECTORY)
    saved_files = [f for f in upload_dir.iterdir() if f.name.endswith("_test.txt")]
    assert len(saved_files) == 1
    assert saved_files[0].read_text(encoding="utf-8") == expected_content


# ────────────────────────────────────────────────────
# API response shape
# ────────────────────────────────────────────────────

def test_upload_response_schema(client, tmp_path):
    """Upload response contains expected fields with correct types."""
    resp = _upload(client, tmp_path, "report.txt", "some content", "text/plain")
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert isinstance(data["data"]["job_id"], str)
    assert data["data"]["job_id"].startswith("doc-")
    assert data["data"]["filename"] == "report.txt"
    assert data["data"]["file_size_bytes"] > 0
    assert data["data"]["status"] in ("uploaded", "ready", "processing", "failed")
    assert isinstance(data["data"]["uploaded_at"], str)


# ────────────────────────────────────────────────────
# Validation
# ────────────────────────────────────────────────────

def test_upload_unsupported_file_type_rejected(client, tmp_path):
    resp = _upload(client, tmp_path, "virus.exe", b"bad bytes", "application/x-msdownload")
    assert resp.status_code == 400
    assert "Unsupported file type" in resp.json()["detail"]


def test_upload_empty_filename_rejected(client, tmp_path):
    """Upload with no filename should fail with a 4xx error.
    FastAPI returns 422 (Unprocessable Entity) when the file field
    is present but has an empty filename, which is also valid rejection.
    """
    resp = client.post(
        "/api/upload",
        files={"file": ("", b"some data", "text/plain")},
    )
    assert resp.status_code in (400, 422), (
        f"Expected 400 or 422 for empty filename, got {resp.status_code}"
    )


# ────────────────────────────────────────────────────
# PostgreSQL record creation
# ────────────────────────────────────────────────────

def test_upload_creates_db_record(client, tmp_path):
    """After upload, document appears in GET /api/documents."""
    assert client.get("/api/documents").json()["total_count"] == 0

    resp = _upload(client, tmp_path, "memo.txt", "Memo content.", "text/plain")
    assert resp.status_code == 200
    doc_id = resp.json()["data"]["job_id"]

    list_resp = client.get("/api/documents")
    assert list_resp.status_code == 200
    data = list_resp.json()
    assert data["total_count"] == 1
    assert data["data"][0]["id"] == doc_id
    assert data["data"][0]["title"] == "memo.txt"


def test_upload_single_document_accessible(client, tmp_path):
    """Uploaded document is accessible via GET /api/documents/{doc_id}."""
    resp = _upload(client, tmp_path, "note.txt", "Note content.", "text/plain")
    doc_id = resp.json()["data"]["job_id"]

    single = client.get(f"/api/documents/{doc_id}")
    assert single.status_code == 200
    assert single.json()["id"] == doc_id
    assert single.json()["title"] == "note.txt"


def test_get_document_not_found(client):
    response = client.get("/api/documents/doc-doesnotexist")
    assert response.status_code == 404


# ────────────────────────────────────────────────────
# Delete removes file from DB and disk
# ────────────────────────────────────────────────────

def test_delete_removes_db_record_and_file(client, tmp_path):
    resp = _upload(client, tmp_path, "todelete.txt", "to be deleted", "text/plain")
    assert resp.status_code == 200
    doc_id = resp.json()["data"]["job_id"]

    # Verify file is on disk
    upload_dir = Path(settings.UPLOAD_DIRECTORY)
    before = list(upload_dir.iterdir())
    assert len(before) == 1

    del_resp = client.delete(f"/api/documents/{doc_id}")
    assert del_resp.status_code == 200
    assert del_resp.json()["success"] is True

    # DB record gone
    assert client.get("/api/documents").json()["total_count"] == 0

    # Physical file gone
    after = list(upload_dir.iterdir())
    assert len(after) == 0, f"Orphan file left on disk: {after}"


# ────────────────────────────────────────────────────
# Path traversal protection
# ────────────────────────────────────────────────────

def test_path_traversal_protection(client, tmp_path):
    file_path = tmp_path / "evil.txt"
    file_path.write_text("evil content")
    with open(file_path, "rb") as f:
        response = client.post(
            "/api/upload",
            files={"file": ("../../../etc/passwd.txt", f, "text/plain")},
        )
    assert response.status_code == 200

    doc_title = client.get("/api/documents").json()["data"][0]["title"]
    assert "passwd.txt" in doc_title
    assert "../" not in doc_title
    assert doc_title == "passwd.txt"


# ────────────────────────────────────────────────────
# Multiple files
# ────────────────────────────────────────────────────

def test_multiple_uploads_all_saved(client, tmp_path):
    """Uploading multiple files creates separate DB records and disk files."""
    files = [
        ("doc1.txt", "Content one"),
        ("doc2.txt", "Content two"),
        ("doc3.pdf", "PDF content"),
    ]
    ids = []
    for name, content in files:
        ct = "application/pdf" if name.endswith(".pdf") else "text/plain"
        resp = _upload(client, tmp_path, name, content, ct)
        assert resp.status_code == 200
        ids.append(resp.json()["data"]["job_id"])

    list_resp = client.get("/api/documents")
    assert list_resp.json()["total_count"] == 3

    upload_dir = Path(settings.UPLOAD_DIRECTORY)
    disk_files = list(upload_dir.iterdir())
    assert len(disk_files) == 3

    for saved in disk_files:
        assert saved.stat().st_size > 0, f"File {saved.name} is 0 bytes on disk"
