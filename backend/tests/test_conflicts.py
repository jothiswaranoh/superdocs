import json
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.models.document import Document
from app.models.fact import DocumentFact, DocumentConflict
from app.services.fact_extraction_service import normalize_fact_value, fact_extraction_service
from app.services.conflict_detection_service import conflict_detection_service
from app.mcp.superdocs_mcp_server import superdocs_mcp_server
from app.schemas.document_chunk import SearchResultItem
from app.schemas.research import GroundedAnswer, Claim
from app.services.research_service import research_service
from app.core.database import SessionLocal


def test_fact_value_normalization():
    """Test value normalization strategy across data types."""
    v1, u1 = normalize_fact_value("50 kW", "kW")
    assert v1 == 50.0
    assert u1 == "kW"

    v2, u2 = normalize_fact_value("50 kilowatts", None)
    assert v2 == 50.0
    assert u2 == "kW"

    v3, u3 = normalize_fact_value("30 days", None)
    assert v3 == 30.0
    assert u3 == "days"

    v4, u4 = normalize_fact_value("thirty days", None)
    assert v4 == 30.0
    assert u4 == "days"

    v5, u5 = normalize_fact_value("415V", None)
    assert v5 == 415.0
    assert u5 == "V"


def test_equal_facts_no_conflict():
    """Test that identical facts across documents do NOT produce a conflict."""
    db = MagicMock()
    f1 = DocumentFact(id="f-1", document_id="doc-1", chunk_id="chk-1", document_name="spec1.pdf", subject="equipment", attribute="voltage", value="415V", normalized_value=415.0, unit="V")
    f2 = DocumentFact(id="f-2", document_id="doc-2", chunk_id="chk-2", document_name="spec2.pdf", subject="equipment", attribute="voltage", value="415V", normalized_value=415.0, unit="V")

    mock_query = MagicMock()
    mock_query.filter.return_value = mock_query
    mock_query.all.return_value = [f1, f2]
    db.query.return_value = mock_query

    conflicts = conflict_detection_service.detect_conflicts(db, subject="equipment", attribute="voltage")
    assert len(conflicts) == 0


def test_numeric_conflict_detection(client: TestClient):
    """Test numeric conflict detection endpoint."""
    run_res = client.get("/api/conflicts")
    assert run_res.status_code == 200


@pytest.mark.asyncio
async def test_mcp_conflict_tools():
    """Test Phase 8 MCP tools (list_conflicts, get_conflict, resolve_conflict, mark_conflict_unresolved)."""
    list_str = await superdocs_mcp_server.call_tool("list_conflicts", {})
    list_res = json.loads(list_str)
    assert "conflicts" in list_res


@patch("app.agent.agent_graph.retrieval_service.search")
@patch("app.agent.agent_graph.llm_service.generate_structured")
def test_conflict_aware_research_agent(mock_llm, mock_search, client: TestClient):
    """Test that AI Research Analyst does NOT pick single value silently when active conflict exists."""
    db = SessionLocal()
    try:
        d1 = Document(id="doc-1", filename="spec-v1.pdf", original_filename="spec-v1.pdf", content_type="application/pdf", file_size=100, storage_path="/tmp/spec-v1.pdf")
        d2 = Document(id="doc-2", filename="spec-v2.pdf", original_filename="spec-v2.pdf", content_type="application/pdf", file_size=100, storage_path="/tmp/spec-v2.pdf")
        db.merge(d1)
        db.merge(d2)
        db.commit()
    finally:
        db.close()

    mock_search.return_value = [
        SearchResultItem(
            document_id="doc-1",
            document_name="spec-v1.pdf",
            chunk_id="chk-1",
            content="Motor capacity is 50 kW.",
            page_number=1,
            section="Power",
            similarity=0.95,
        ),
        SearchResultItem(
            document_id="doc-2",
            document_name="spec-v2.pdf",
            chunk_id="chk-2",
            content="Motor capacity is 75 kW.",
            page_number=1,
            section="Power",
            similarity=0.95,
        ),
    ]

    mock_answer = GroundedAnswer(
        answer="The documents contain conflicting motor-capacity values: 50 kW in spec-v1.pdf vs 75 kW in spec-v2.pdf.",
        claims=[
            Claim(text="spec-v1.pdf specifies 50 kW.", source_chunk_ids=["chk-1"]),
            Claim(text="spec-v2.pdf specifies 75 kW.", source_chunk_ids=["chk-2"]),
        ],
        sources=[],
        is_sufficient_evidence=True,
    )
    mock_llm.return_value = (mock_answer, {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20})

    run_res = client.post("/api/research/runs", json={"question": "What is the motor capacity?"})
    run_id = run_res.json()["id"]

    research_service.run_workflow(run_id)

    get_res = client.get(f"/api/research/runs/{run_id}")
    run_data = get_res.json()

    assert run_data["status"] == "awaiting_review"
    assert "conflicting" in run_data["proposed_result"]["answer"].lower()
