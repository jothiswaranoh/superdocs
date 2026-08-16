import json
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.models.document import Document
from app.schemas.document_chunk import SearchResultItem
from app.schemas.research import GroundedAnswer, Claim, SourceReference
from app.services.fact_extraction_service import ExtractedFactItem, FactListResponse
from app.mcp.superdocs_mcp_server import superdocs_mcp_server
from app.services.research_service import research_service
from app.core.database import SessionLocal


def test_mcp_tools_discoverable():
    """Test that list_tools returns expected registered MCP tools."""
    tools = superdocs_mcp_server.list_tools()
    tool_names = [t["name"] for t in tools]

    expected_tools = [
        "create_research_run",
        "get_research_run",
        "get_research_steps",
        "get_review_items",
        "approve_review_item",
        "reject_review_item",
        "commit_research_run",
        "cancel_research_run",
        "resume_research_run",
        "list_documents",
        "get_document",
        "search_documents",
    ]
    for expected in expected_tools:
        assert expected in tool_names


@pytest.mark.asyncio
@patch("app.agent.agent_graph.retrieval_service.search")
@patch("app.agent.agent_graph.llm_service.generate_structured")
async def test_mcp_machine_end_to_end_flow(mock_llm, mock_search, client: TestClient):
    """Test complete machine-driven research flow via MCP tool calls."""
    db = SessionLocal()
    try:
        d1 = Document(id="doc-1", filename="spec.pdf", original_filename="spec.pdf", content_type="application/pdf", file_size=100, storage_path="/tmp/spec.pdf")
        db.merge(d1)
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

    def mock_llm_handler(prompt, response_model, system_prompt="", temperature=0.0):
        if getattr(response_model, "__name__", "") == "FactListResponse":
            return FactListResponse(facts=[ExtractedFactItem(subject="equipment", attribute="motor", value="50 kW", unit="kW", fact_type="quantity", confidence=0.9)]), {"prompt_tokens": 5, "completion_tokens": 5, "total_tokens": 10}
        return GroundedAnswer(
            answer="Motor capacity must be 50 kW.",
            claims=[
                Claim(text="Motor is 50 kW.", source_chunk_ids=["chk-1"]),
                Claim(text="Power factor is 0.95.", source_chunk_ids=["chk-1"]),
            ],
            sources=[],
            is_sufficient_evidence=True,
        ), {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20}

    mock_llm.side_effect = mock_llm_handler

    # 1. create_research_run
    create_res_str = await superdocs_mcp_server.call_tool(
        "create_research_run", {"question": "What is the motor specification?"}
    )
    create_res = json.loads(create_res_str)
    assert "error" not in create_res, f"create_research_run failed with error: {create_res}"
    run_id = create_res.get("run_id") or create_res.get("id")
    assert run_id is not None, f"run_id is None in response: {create_res}"

    # Synchronously execute graph to reach awaiting_review
    research_service.run_workflow(run_id)

    # 2. get_research_run
    run_info_str = await superdocs_mcp_server.call_tool("get_research_run", {"run_id": run_id})
    run_info = json.loads(run_info_str)
    assert run_info["status"] == "awaiting_review"

    # 3. get_review_items
    items_str = await superdocs_mcp_server.call_tool("get_review_items", {"run_id": run_id})
    items_res = json.loads(items_str)
    assert len(items_res["items"]) == 2
    assert items_res["pending_items"] == 2

    # 4. Attempt commit while pending items exist -> MUST FAIL
    fail_commit_str = await superdocs_mcp_server.call_tool("commit_research_run", {"run_id": run_id})
    fail_commit = json.loads(fail_commit_str)
    assert "error" in fail_commit
    assert "pending review item(s)" in fail_commit["error"]

    # 5. Approve claim-0, Reject claim-1
    app_res_str = await superdocs_mcp_server.call_tool(
        "approve_review_item",
        {"run_id": run_id, "review_item_id": "claim-0", "reviewer": "mcp-test-agent", "notes": "Evidence verified"}
    )
    app_res = json.loads(app_res_str)
    assert "status" in app_res, f"Keys in app_res: {list(app_res.keys())}, Full app_res: {app_res}"
    assert app_res["status"] == "approved"

    rej_res_str = await superdocs_mcp_server.call_tool(
        "reject_review_item",
        {"run_id": run_id, "review_item_id": "claim-1", "reviewer": "mcp-test-agent", "reason": "Unverified"}
    )
    assert json.loads(rej_res_str)["status"] == "rejected"

    # 6. Commit research run after all items decided -> MUST SUCCEED
    commit_res_str = await superdocs_mcp_server.call_tool("commit_research_run", {"run_id": run_id})
    commit_res = json.loads(commit_res_str)
    assert "status" in commit_res, f"commit_research_run failed with error payload: {commit_res}"
    assert commit_res["status"] == "completed"
    assert commit_res["review_status"] == "partially_approved"
    assert len(commit_res["result"]["claims"]) == 1
    assert commit_res["result"]["claims"][0]["text"] == "Motor is 50 kW."


@pytest.mark.asyncio
async def test_mcp_cross_run_review_item_rejection():
    """Test that approving a review_item_id belonging to another run is rejected."""
    res1 = json.loads(await superdocs_mcp_server.call_tool("create_research_run", {"question": "Question 1"}))
    run1_id = res1.get("run_id") or res1.get("id")

    # Try approving claim-99 on run1 -> should fail
    app_res = json.loads(
        await superdocs_mcp_server.call_tool("approve_review_item", {"run_id": run1_id, "review_item_id": "claim-99"})
    )
    assert "error" in app_res
    assert "does not belong" in app_res["error"]


def test_mcp_jsonrpc_endpoint(client: TestClient):
    """Test standard MCP JSON-RPC 2.0 endpoint POST /api/mcp/rpc."""
    rpc_res = client.post(
        "/api/mcp/rpc",
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    )
    assert rpc_res.status_code == 200
    data = rpc_res.json()
    assert "result" in data
    assert "tools" in data["result"]
    assert len(data["result"]["tools"]) >= 10

    status_res = client.get("/api/mcp/status")
    assert status_res.status_code == 200
    assert status_res.json()["status"] == "connected"
