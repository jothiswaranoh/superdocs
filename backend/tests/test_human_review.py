import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient

from app.schemas.document_chunk import SearchResultItem
from app.schemas.research import GroundedAnswer, Claim, SourceReference
from app.services.research_service import research_service
from app.models.research_run import ResearchRun


@patch("app.agent.agent_graph.retrieval_service.search")
@patch("app.agent.agent_graph.llm_service.generate_structured")
def test_workflow_pauses_at_human_review(mock_llm, mock_search, client: TestClient):
    """Test that LangGraph execution pauses at human_review with awaiting_review status."""
    mock_search.return_value = [
        SearchResultItem(
            document_id="doc-1",
            document_name="contract.pdf",
            chunk_id="chk-1",
            content="Payment is due within 30 days.",
            page_number=2,
            section="Payment",
            similarity=0.95,
        )
    ]

    mock_answer = GroundedAnswer(
        answer="Payment is required within 30 days.",
        claims=[
            Claim(text="Payment is due in 30 days.", source_chunk_ids=["chk-1"]),
            Claim(text="Late fee is 5%.", source_chunk_ids=["chk-1"]),
        ],
        sources=[
            SourceReference(
                chunk_id="chk-1",
                document_id="doc-1",
                document_name="contract.pdf",
                page_number=2,
                section="Payment",
                snippet="Payment is due within 30 days.",
                similarity=0.95,
            )
        ],
        is_sufficient_evidence=True,
    )
    mock_llm.return_value = (mock_answer, {"prompt_tokens": 50, "completion_tokens": 30, "total_tokens": 80})

    run_res = client.post("/api/research/runs", json={"question": "What are payment terms?"})
    run_id = run_res.json()["id"]

    research_service.run_workflow(run_id)

    get_res = client.get(f"/api/research/runs/{run_id}")
    run_data = get_res.json()

    assert run_data["status"] == "awaiting_review"
    assert run_data["review_status"] == "awaiting_review"
    assert run_data["proposed_result"] is not None
    assert run_data["result"] is None  # Not committed until human approves


@patch("app.agent.agent_graph.retrieval_service.search")
@patch("app.agent.agent_graph.llm_service.generate_structured")
def test_human_review_full_approval(mock_llm, mock_search, client: TestClient):
    """Test submitting full human approval commits the final result."""
    mock_search.return_value = [
        SearchResultItem(
            document_id="doc-1",
            document_name="contract.pdf",
            chunk_id="chk-1",
            content="Payment is due within 30 days.",
            page_number=2,
            section="Payment",
            similarity=0.95,
        )
    ]
    mock_answer = GroundedAnswer(
        answer="Payment is required within 30 days.",
        claims=[Claim(text="Payment is due in 30 days.", source_chunk_ids=["chk-1"])],
        sources=[],
        is_sufficient_evidence=True,
    )
    mock_llm.return_value = (mock_answer, {"prompt_tokens": 50, "completion_tokens": 30, "total_tokens": 80})

    run_res = client.post("/api/research/runs", json={"question": "What are payment terms?"})
    run_id = run_res.json()["id"]

    research_service.run_workflow(run_id)

    # Submit Human Approval
    review_res = client.post(
        f"/api/research/runs/{run_id}/review",
        json={
            "decision": "approved",
            "claim_reviews": [{"claim_index": 0, "status": "approved"}],
            "reviewer_notes": "All claims verified.",
        },
    )
    assert review_res.status_code == 200
    data = review_res.json()
    assert data["status"] == "completed"
    assert data["review_status"] == "approved"
    assert data["result"] is not None
    assert len(data["result"]["claims"]) == 1


@patch("app.agent.agent_graph.retrieval_service.search")
@patch("app.agent.agent_graph.llm_service.generate_structured")
def test_human_review_partial_approval(mock_llm, mock_search, client: TestClient):
    """Test partial approval filters out rejected claims from committed result."""
    mock_search.return_value = [
        SearchResultItem(
            document_id="doc-1",
            document_name="contract.pdf",
            chunk_id="chk-1",
            content="Payment is due within 30 days.",
            page_number=2,
            section="Payment",
            similarity=0.95,
        )
    ]
    mock_answer = GroundedAnswer(
        answer="Payment is required within 30 days.",
        claims=[
            Claim(text="Payment is due in 30 days.", source_chunk_ids=["chk-1"]),
            Claim(text="Incorrect unverified claim.", source_chunk_ids=["chk-1"]),
        ],
        sources=[
            SourceReference(
                chunk_id="chk-1",
                document_id="doc-1",
                document_name="contract.pdf",
                page_number=2,
                section="Payment",
                snippet="Payment is due within 30 days.",
                similarity=0.95,
            )
        ],
        is_sufficient_evidence=True,
    )
    mock_llm.return_value = (mock_answer, {"prompt_tokens": 50, "completion_tokens": 30, "total_tokens": 80})

    run_res = client.post("/api/research/runs", json={"question": "Payment terms?"})
    run_id = run_res.json()["id"]

    research_service.run_workflow(run_id)

    # Approve claim 0, Reject claim 1
    review_res = client.post(
        f"/api/research/runs/{run_id}/review",
        json={
            "decision": "partially_approved",
            "claim_reviews": [
                {"claim_index": 0, "status": "approved"},
                {"claim_index": 1, "status": "rejected", "comment": "Unverified claim"},
            ],
            "reviewer_notes": "Rejected claim 1.",
        },
    )
    assert review_res.status_code == 200
    data = review_res.json()
    assert data["status"] == "completed"
    assert data["review_status"] == "partially_approved"
    assert len(data["result"]["claims"]) == 1
    assert data["result"]["claims"][0]["text"] == "Payment is due in 30 days."


@patch("app.agent.agent_graph.retrieval_service.search")
@patch("app.agent.agent_graph.llm_service.generate_structured")
def test_human_review_rejection(mock_llm, mock_search, client: TestClient):
    """Test rejecting entire research run."""
    mock_search.return_value = [
        SearchResultItem(
            document_id="doc-1",
            document_name="contract.pdf",
            chunk_id="chk-1",
            content="Payment is due within 30 days.",
            page_number=2,
            section="Payment",
            similarity=0.95,
        )
    ]
    mock_answer = GroundedAnswer(
        answer="Payment is required within 30 days.",
        claims=[Claim(text="Payment is due in 30 days.", source_chunk_ids=["chk-1"])],
        sources=[],
        is_sufficient_evidence=True,
    )
    mock_llm.return_value = (mock_answer, {"prompt_tokens": 50, "completion_tokens": 30, "total_tokens": 80})

    run_res = client.post("/api/research/runs", json={"question": "Payment terms?"})
    run_id = run_res.json()["id"]

    research_service.run_workflow(run_id)

    review_res = client.post(
        f"/api/research/runs/{run_id}/review",
        json={
            "decision": "rejected",
            "reviewer_notes": "Complete rejection by human auditor.",
        },
    )
    assert review_res.status_code == 200
    data = review_res.json()
    assert data["status"] == "rejected"
    assert data["review_status"] == "rejected"
    assert data["result"] is None
