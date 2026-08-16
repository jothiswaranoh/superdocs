import json
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from loguru import logger

from app.mcp.superdocs_mcp_server import superdocs_mcp_server

router = APIRouter()


class MCPToolCallRequest(BaseModel):
    name: str = Field(..., description="Target MCP tool name")
    arguments: Dict[str, Any] = Field(default_factory=dict, description="Input parameters for the tool")


class MCPJSONRPCRequest(BaseModel):
    jsonrpc: str = "2.0"
    id: Optional[Any] = 1
    method: str = Field(..., description="MCP Protocol method (tools/list or tools/call)")
    params: Optional[Dict[str, Any]] = Field(default_factory=dict)


@router.get("/status")
def get_mcp_status():
    """
    GET /api/mcp/status
    Returns health, connection status, tool count, and server version for MCP Server.
    """
    tools = superdocs_mcp_server.list_tools()
    return {
        "status": "connected",
        "server_name": superdocs_mcp_server.server_name,
        "version": superdocs_mcp_server.version,
        "tools_count": len(tools),
        "is_running": superdocs_mcp_server.is_running,
    }


@router.get("/tools")
def list_mcp_tools():
    """
    GET /api/mcp/tools
    Returns the list of registered MCP tools and JSON schemas.
    """
    return {"tools": superdocs_mcp_server.list_tools()}


@router.post("/tools/call")
async def call_mcp_tool(request: MCPToolCallRequest):
    """
    POST /api/mcp/tools/call
    Executes a registered MCP tool directly by name.
    """
    try:
        res_str = await superdocs_mcp_server.call_tool(request.name, request.arguments)
        try:
            return json.loads(res_str)
        except Exception:
            return {"result": res_str}
    except Exception as e:
        logger.error(f"MCP tool execution failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"MCP tool execution failed: {str(e)}"
        )


@router.post("/rpc")
async def mcp_jsonrpc_endpoint(request: MCPJSONRPCRequest):
    """
    POST /api/mcp/rpc
    Standard MCP JSON-RPC 2.0 Protocol endpoint for external MCP clients.
    """
    method = request.method
    req_id = request.id

    if method == "tools/list":
        tools = superdocs_mcp_server.list_tools()
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"tools": tools}
        }
    elif method == "tools/call":
        params = request.params or {}
        tool_name = params.get("name")
        arguments = params.get("arguments", {})

        if not tool_name:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": "Missing 'name' in tools/call params"}
            }

        try:
            res_str = await superdocs_mcp_server.call_tool(tool_name, arguments)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": res_str}]
                }
            }
        except Exception as e:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32603, "message": str(e)}
            }
    else:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method '{method}' not found."}
        }
