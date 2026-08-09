from typing import Dict, Any, List
from app.agent.mcp_client import mcp_client
from app.schemas.agent import MCPToolCall


class ToolExecutor:
    """Executes MCP tools through the MCP client protocol and records execution metrics."""

    def __init__(self):
        self.tool_calls: List[MCPToolCall] = []

    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """Dispatches tool execution via MCP Protocol call_tool and logs output."""
        try:
            result_str = await mcp_client.call_tool(tool_name, arguments)
            call_obj = MCPToolCall(
                tool_name=tool_name,
                arguments=arguments,
                result=result_str,
                status="completed"
            )
            self.tool_calls.append(call_obj)
            return result_str
        except Exception as e:
            error_msg = f"MCP Protocol execution error: {str(e)}"
            call_obj = MCPToolCall(
                tool_name=tool_name,
                arguments=arguments,
                result=error_msg,
                status="failed"
            )
            self.tool_calls.append(call_obj)
            return error_msg

    def get_tool_calls(self) -> List[MCPToolCall]:
        """Returns recorded MCP tool calls."""
        return self.tool_calls


tool_executor = ToolExecutor()
