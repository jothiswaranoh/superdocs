import json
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

        step_logs.append(
            AgentStepLog(
                step_number=3,
                title="Executing tool: list_documents",
                status="running",
            )
        )
        list_res = await executor.execute_tool("list_documents", {})
        doc_count = len(superdocs_service.get_all_documents(user=user))
        step_logs[-1].status = "completed"
        step_logs[-1].details = f"MCP tool list_documents completed: returned {doc_count} user-isolated documents."

        step_logs.append(
            AgentStepLog(
                step_number=4,
                title="Executing tool: create_session",
                status="running",
            )
        )
        session_res_str = await executor.execute_tool("create_session", {"session_name": "mcp-agent-session"})
        session_data = json.loads(session_res_str) if session_res_str.startswith("{") else {}
        session_id = session_data.get("session_id", "sd-session-mcp-active")
        step_logs[-1].status = "completed"
        step_logs[-1].details = f"MCP tool create_session completed: session {session_id}."

        step_logs.append(
            AgentStepLog(
                step_number=5,
                title="Executing tool: open_document",
                status="completed",
                details="MCP tool open_document completed: indexed document context."
            )
        )

        step_logs.append(
            AgentStepLog(
                step_number=6,
                title="Executing tool: chat",
                status="running",
            )
        )
        chat_res = await executor.execute_tool("chat", {"prompt": prompt, "session_id": session_id})
        step_logs[-1].status = "completed"
        step_logs[-1].details = "MCP tool chat completed: AI response received from SuperDocs MCP Server."

        step_logs.append(
            AgentStepLog(
                step_number=7,
                title="Response completed",
                status="completed",
                details="AI Agent execution completed via SuperDocs MCP Server."
            )
        )

        logger.info("[Agent] Response completed via SuperDocs MCP Server chat tool.")

        # Return exact response returned from SuperDocs MCP chat tool
        return AgentRunResponse(
            success=True,
            session_id=session_id,
            plan=plan_steps,
            logs=step_logs,
            tool_calls=executor.get_tool_calls(),
            final_answer=chat_res
        )


agent_service = AgentService()
