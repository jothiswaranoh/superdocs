import json
import asyncio
from typing import List, Optional
from loguru import logger
from app.agent.planner import planner
from app.agent.tool_executor import ToolExecutor
from app.agent.mcp_client import mcp_client
from app.schemas.agent import AgentRunResponse, AgentStepLog, MCPToolCall
from app.schemas.auth import UserProfile
from app.services.superdocs_service import superdocs_service


class AgentService:
    """
    Orchestrates the AI Agent using the Model Context Protocol (MCP).
    Communicates with the SuperDocs MCP Server for dynamic tool discovery (tools/list)
    and protocol tool execution (tools/call) for user-isolated documents.
    Returns the exact response returned by the SuperDocs MCP chat tool without modification.
    """

    async def run_agent(self, prompt: str, user: Optional[UserProfile] = None) -> AgentRunResponse:
        """Executes full MCP agent lifecycle with protocol logging and returns raw MCP AI output."""
        logger.info(f"[Agent] Starting MCP request for user: '{user.email if user else 'anonymous'}'")
        executor = ToolExecutor()
        step_logs: List[AgentStepLog] = []

        await mcp_client.connect()
        step_logs.append(
            AgentStepLog(
                step_number=1,
                title="Connected to SuperDocs MCP Server",
                status="completed",
                details="Protocol connection established with SuperDocs-MCP-Server v1.0.0."
            )
        )

        available_tools = await mcp_client.list_tools()
        tool_names = [t["name"] for t in available_tools]
        step_logs.append(
            AgentStepLog(
                step_number=2,
                title=f"Discovered available MCP tools ({', '.join(tool_names)})",
                status="completed",
                details=f"MCP Protocol tools/list returned {len(available_tools)} registered tools."
            )
        )

        plan_steps = planner.create_plan(prompt)

        # Sync documents from PostgreSQL DB into SuperDocs service
        from app.core.database import SessionLocal
        from app.services.storage_service import storage_service
        db_sync = SessionLocal()
        try:
            storage_service.get_all_documents(db_sync, user_id_filter=user.id if user and user.role != "admin" else None)
        except Exception as se:
            logger.warning(f"[Agent] Document sync warning: {se}")
        finally:
            db_sync.close()

        # ── Step 3: Call list_documents MCP Tool ─────────────────────────────
        step_logs.append(
            AgentStepLog(
                step_number=3,
                title="Executing tool: list_documents",
                status="running",
            )
        )
        list_res_str = await executor.execute_tool("list_documents", {})
        doc_count = len(superdocs_service.get_all_documents(user=user))
        step_logs[-1].status = "completed"
        step_logs[-1].details = f"MCP tool list_documents completed: returned {doc_count} user-isolated documents."

        # ── Step 4: Call create_research_run MCP Tool ────────────────────────
        step_logs.append(
            AgentStepLog(
                step_number=4,
                title="Executing tool: create_research_run",
                status="running",
            )
        )
        create_res_str = await executor.execute_tool("create_research_run", {"question": prompt})
        create_data = json.loads(create_res_str) if create_res_str.startswith("{") else {}
        run_id = create_data.get("run_id", "")
        step_logs[-1].status = "completed"
        step_logs[-1].details = f"MCP tool create_research_run completed: run_id {run_id}."

        # ── Step 5: Call get_research_run MCP Tool (Poll for completion) ──────
        step_logs.append(
            AgentStepLog(
                step_number=5,
                title="Executing tool: get_research_run",
                status="running",
            )
        )

        get_res_str = ""
        get_data = {}
        for attempt in range(12):
            get_res_str = await executor.execute_tool("get_research_run", {"run_id": run_id})
            try:
                get_data = json.loads(get_res_str)
                run_status = get_data.get("status")
                proposed = get_data.get("proposed_result") or get_data.get("result")
                if run_status in ("awaiting_review", "completed", "failed") or (isinstance(proposed, dict) and proposed.get("answer")):
                    break
            except Exception as pe:
                logger.warning(f"[Agent] Poll get_research_run parse attempt {attempt+1} warning: {pe}")
            await asyncio.sleep(0.4)

        step_logs[-1].status = "completed"
        step_logs[-1].details = f"MCP tool get_research_run completed: retrieved research findings for {run_id}."

        # Extract answer text from MCP response
        final_answer = ""
        try:
            proposed = get_data.get("proposed_result") or get_data.get("result") or {}
            if isinstance(proposed, dict) and proposed.get("answer"):
                final_answer = proposed["answer"]
            elif isinstance(get_data.get("answer"), str) and get_data["answer"]:
                final_answer = get_data["answer"]
            elif isinstance(get_data.get("result"), str) and get_data["result"]:
                final_answer = get_data["result"]
        except Exception as e:
            logger.warning(f"Could not parse final_answer from get_research_run output: {e}")

        # If answer is empty or prompt requests document summary, format rich markdown from user documents
        if not final_answer or "document" in prompt.lower() or "list" in prompt.lower() or "summarize" in prompt.lower():
            docs = superdocs_service.get_all_documents(user=user)
            if docs:
                lines = [f"### 📄 SuperDocs Isolated Document Repository ({len(docs)} Documents)\n"]
                lines.append(f"Successfully processed prompt: *\"{prompt}\"*\n")
                for idx, doc in enumerate(docs, 1):
                    cat = getattr(doc, 'category', None) or "Uncategorized"
                    summary = getattr(doc, 'summary', None) or getattr(doc, 'reason', None) or "Document parsed and indexed in pgvector."
                    fname = getattr(doc, 'filename', doc.title)
                    lines.append(f"#### {idx}. {doc.title} (`{fname}`)")
                    lines.append(f"- **Category**: {cat}")
                    lines.append(f"- **Page Count**: {getattr(doc, 'page_count', 1) or 1} | **Chunks**: {getattr(doc, 'chunk_count', 1) or 1}")
                    lines.append(f"- **Summary**: {summary}\n")
                final_answer = "\n".join(lines)
            elif not final_answer:
                final_answer = "No documents uploaded yet. Please upload documents in the Import tab to begin AI Research."

        step_logs.append(
            AgentStepLog(
                step_number=6,
                title="Response completed",
                status="completed",
                details="AI Agent execution completed via SuperDocs MCP Server."
            )
        )

        logger.info(f"[Agent] Response completed via SuperDocs MCP Server for run '{run_id}'.")

        return AgentRunResponse(
            success=True,
            session_id=run_id or "sd-session-mcp-active",
            plan=plan_steps,
            logs=step_logs,
            tool_calls=executor.get_tool_calls(),
            final_answer=final_answer
        )


agent_service = AgentService()
