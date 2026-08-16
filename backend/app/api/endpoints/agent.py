from fastapi import APIRouter, HTTPException, status, Depends
from loguru import logger
from app.schemas.agent import AgentRunRequest, AgentRunResponse
from app.schemas.auth import UserProfile
from app.agent.agent_service import agent_service
from app.agent.mcp_client import MCPConnectionError
from app.services.report_service import report_service
from app.api.middleware.auth_middleware import get_current_user

router = APIRouter()


@router.post("/agent/run", response_model=AgentRunResponse, tags=["AI Agent"])
async def run_ai_agent(
    payload: AgentRunRequest,
    current_user: UserProfile = Depends(get_current_user)
):
    """
    POST /api/agent/run
    Executes AI Agent on the authenticated user's isolated documents using SuperDocs MCP Server tools
    and automatically records the output into the Reports Library.
    """
    if not payload.prompt or not payload.prompt.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Prompt text cannot be empty."
        )

    try:
        response = await agent_service.run_agent(payload.prompt.strip(), user=current_user)

        # Auto-save AI Agent run into Reports Library
        if response.final_answer:
            try:
                report_title = f"AI Agent Report: {payload.prompt[:40]}..." if len(payload.prompt) > 40 else f"AI Agent Report: {payload.prompt}"
                report_service.save_report(
                    title=report_title,
                    report_type="AI Agent Report",
                    markdown_content=response.final_answer,
                    user=current_user,
                    document_count=len(response.tool_calls) or 1
                )
            except Exception as re:
                logger.warning(f"Auto-save report warning: {re}")

        return response
    except MCPConnectionError as e:
        logger.error(f"[MCP Error] Failed to connect to SuperDocs MCP Server: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"SuperDocs MCP Server connection error: {str(e)}"
        )
    except Exception as e:
        logger.error(f"AI Agent run failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"AI Agent execution failed: {str(e)}"
        )
