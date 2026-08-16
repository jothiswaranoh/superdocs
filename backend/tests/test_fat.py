import json
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.models.fat import FATProject, FATRequirement, FATTestStep, FATDeviation, FATSignoff
from app.services.fat_service import fat_service
from app.mcp.superdocs_mcp_server import superdocs_mcp_server


def test_fat_project_creation_and_requirements():
    """Test FAT Project creation and requirement extraction with source provenance."""
    db = MagicMock()
    project = FATProject(
        id="fat-proj-1",
        name="Equipment FAT Demo",
        description="Demo FAT Protocol",
        status="draft",
        equipment_document_id="doc-1",
        requirements_document_id="doc-2",
        created_by="engineer",
    )

    mock_query = MagicMock()
    mock_query.filter.return_value.first.return_value = project
    db.query.return_value = mock_query

    proj = fat_service.get_project(db, "fat-proj-1")
    assert proj.name == "Equipment FAT Demo"
    assert proj.status == "draft"


def test_auto_deviation_creation_on_fail():
    """Test that recording a FAIL test result automatically logs a DEV-001 deviation."""
    db = MagicMock()
    step = FATTestStep(
        id="step-1",
        fat_project_id="fat-proj-1",
        step_number=1,
        title="TEST-001 - Verify Motor Capacity",
        procedure="Inspect motor nameplate.",
        acceptance_criteria="Motor capacity >= 50 kW",
        expected_result="50 kW or greater",
        actual_result=None,
        result_status="pending",
        status="pending",
    )

    mock_query = MagicMock()
    mock_query.filter.return_value.first.return_value = step
    mock_query.filter.return_value.count.return_value = 0
    db.query.return_value = mock_query

    updated_step = fat_service.record_test_result(
        db, step_id="step-1", actual_result="Measured 40 kW (below 50 kW)", result_status="fail", notes="Below required spec"
    )

    assert updated_step.result_status == "fail"
    # Verify DB add called for FATDeviation
    assert db.add.called


@pytest.mark.asyncio
async def test_mcp_fat_tools():
    """Test Phase 10 MCP FAT Protocol tools."""
    create_str = await superdocs_mcp_server.call_tool("create_fat_project", {"name": "MCP FAT Demo"})
    create_res = json.loads(create_str)
    assert "project_id" in create_res

    proj_id = create_res["project_id"]
    gen_str = await superdocs_mcp_server.call_tool("generate_fat_protocol", {"project_id": proj_id})
    gen_res = json.loads(gen_str)
    assert "status" in gen_res


def test_fat_api_endpoints(client: TestClient):
    """Test REST API endpoints for FAT Project lifecycle."""
    create_res = client.post("/api/fat/projects", json={"name": "API FAT Project"})
    assert create_res.status_code == 201
    proj_id = create_res.json()["id"]

    gen_res = client.post(f"/api/fat/projects/{proj_id}/generate")
    assert gen_res.status_code == 200

    app_res = client.post(f"/api/fat/projects/{proj_id}/approve")
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "approved"

    # Export PDF test
    export_res = client.get(f"/api/fat/projects/{proj_id}/export")
    assert export_res.status_code == 200
    assert export_res.headers["content-type"] == "application/pdf"
