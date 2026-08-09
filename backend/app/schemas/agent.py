from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class MCPToolCall(BaseModel):
    """Schema for individual MCP tool invocation."""
    tool_name: str = Field(..., description="Name of the MCP tool invoked (e.g. list_documents)")
    arguments: Dict[str, Any] = Field(default_factory=dict, description="Arguments passed to MCP tool")
    result: str = Field(..., description="Output string or result payload from MCP tool")
    status: str = Field(default="completed", description="Execution status: completed, failed")


class AgentStepLog(BaseModel):
    """Schema for a single step log in the Agent execution timeline."""
    step_number: int = Field(..., description="Step sequence index")
    title: str = Field(..., description="Human-readable step description")
    status: str = Field(default="completed", description="Step status: pending, running, completed, failed")
    details: Optional[str] = Field(default=None, description="Additional details or output snippet")


class AgentRunRequest(BaseModel):
    """Payload for POST /api/agent/run."""
    prompt: str = Field(..., description="User prompt or task instruction for AI Agent")


class AgentRunResponse(BaseModel):
    """Response returned by POST /api/agent/run."""
    success: bool = True
    session_id: str = Field(..., description="SuperDocs MCP Agent session ID")
    plan: List[str] = Field(default_factory=list, description="Generated agent plan steps")
    logs: List[AgentStepLog] = Field(default_factory=list, description="Step-by-step execution timeline logs")
    tool_calls: List[MCPToolCall] = Field(default_factory=list, description="MCP tool execution details")
    final_answer: str = Field(..., description="Final synthesized response for user")
