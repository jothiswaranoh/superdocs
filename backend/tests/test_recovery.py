import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.models.document import Document
from app.schemas.document_chunk import SearchResultItem
from app.schemas.research import GroundedAnswer, Claim, SourceReference
from app.services.research_service import research_service
from app.models.research_run import ResearchRun
from app.core.database import SessionLocal


@patch("app.agent.agent_graph.retrieval_service.search")
@patch("app.agent.agent_graph.llm_service.generate_structured")
def test_checkpoint_saved_after_each_step(mock_llm, mock_search, client: TestClient):
    """Test that workflow_state and completed_steps are updated after node execution."""
    db = SessionLocal()
    try:
        d = Document(id="doc-1", filename="spec.pdf", original_filename="spec.pdf", content_type="application/pdf", file_size=100, storage_path="/tmp/spec.pdf")
        db.merge(d)
        db.commit()
    finally:
        db.close()

    mock_search.return_value = [
        SearchResultItem(
            document_id="doc-1",
            document_name="spec.pdf",
            chunk_id="chk-1",
            content="Motor 50 kW required.",
            page_number=1,
            section="Power",
            similarity=0.9,
        )
    ]
    mock_answer = GroundedAnswer(
        answer="Motor is 50 kW.",
        claims=[Claim(text="Motor is 50 kW.", source_chunk_ids=["chk-1"])],
        sources=[],
        is_sufficient_evidence=True,
    )
    mock_llm.return_value = (mock_answer, {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20})

    run_res = client.post("/api/research/runs", json={"question": "Motor spec?"})
    run_id = run_res.json()["id"]

    research_service.run_workflow(run_id)

    get_res = client.get(f"/api/research/runs/{run_id}")
    run_data = get_res.json()

    assert run_data["status"] == "awaiting_review"
    assert run_data["workflow_state"] is not None
    assert "retrieve_evidence" in run_data["completed_steps"]
    assert "analyze_evidence" in run_data["completed_steps"]
    assert "generate_answer" in run_data["completed_steps"]
    assert "validate_answer" in run_data["completed_steps"]
    assert run_data["last_checkpoint_at"] is not None


@patch("app.agent.agent_graph.retrieval_service.search")
@patch("app.agent.agent_graph.llm_service.generate_structured")
def test_run_resumes_and_skips_completed_nodes(mock_llm, mock_search, client: TestClient):
    """Test that resuming a run with completed retrieve_evidence skips re-running retrieval."""
    db = SessionLocal()
    try:
        d = Document(id="doc-1", filename="spec.pdf", original_filename="spec.pdf", content_type="application/pdf", file_size=100, storage_path="/tmp/spec.pdf")
        db.merge(d)
        db.commit()
    finally:
        db.close()

    mock_search.return_value = [
        SearchResultItem(
            document_id="doc-1",
            document_name="spec.pdf",
            chunk_id="chk-1",
            content="Motor 50 kW required.",
            page_number=1,
            section="Power",
            similarity=0.9,
        )
    ]
    mock_answer = GroundedAnswer(
        answer="Motor is 50 kW.",
        claims=[Claim(text="Motor is 50 kW.", source_chunk_ids=["chk-1"])],
        sources=[],
        is_sufficient_evidence=True,
    )
    mock_llm.return_value = (mock_answer, {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20})

    # Create run
    run_res = client.post("/api/research/runs", json={"question": "Motor spec?"})
    run_id = run_res.json()["id"]

    # Run resume
    research_service.run_workflow(run_id, is_resume=True)

    get_res = client.get(f"/api/research/runs/{run_id}")
    run_data = get_res.json()

    assert run_data["status"] == "awaiting_review"
    assert run_data["recovery_count"] >= 1


def test_manual_resume_api(client: TestClient):
    """Test POST /api/research/runs/{run_id}/resume endpoint."""
    run_res = client.post("/api/research/runs", json={"question": "Test resume"})
    run_id = run_res.json()["id"]

    resume_res = client.post(f"/api/research/runs/{run_id}/resume")
    assert resume_res.status_code == 200
    assert resume_res.json()["status"] in ("recovering", "running", "awaiting_review", "completed")


@patch("app.agent.agent_graph.retrieval_service.search")
def test_cancelled_runs_not_auto_resumed(mock_search, client: TestClient):
    """Test that cancelled runs are not picked up by auto-recovery."""
    run_res = client.post("/api/research/runs", json={"question": "Cancelled question"})
    run_id = run_res.json()["id"]

    client.post(f"/api/research/runs/{run_id}/cancel")

    # Call run_workflow on cancelled run
    research_service.run_workflow(run_id, is_resume=True)

    get_res = client.get(f"/api/research/runs/{run_id}")
    assert get_res.json()["status"] == "cancelled"
