import json
from typing import Dict, Any, List
from loguru import logger
from app.mcp.superdocs_mcp_server import superdocs_mcp_server


class MCPConnectionError(Exception):
    """Exception raised when connection to SuperDocs MCP Server fails."""
    pass


class MCPClient:
    """
    Model Context Protocol (MCP) Client.
    Communicates directly with the SuperDocs MCP Server using the MCP protocol.
    Performs dynamic tool discovery (tools/list) and protocol tool execution (tools/call).
    Contains NO manual/hardcoded tool dispatchers.
    """

    def __init__(self):
        self.connected: bool = False
        self.discovered_tools: List[Dict[str, Any]] = []

    async def connect(self):
        """Establishes protocol connection with the SuperDocs MCP Server."""
        logger.info("[MCP] Connecting to SuperDocs MCP Server...")
        if not superdocs_mcp_server.is_running:
            logger.error("[MCP] Failed to connect to SuperDocs MCP Server: Server unavailable.")
            raise MCPConnectionError("SuperDocs MCP Server is unavailable.")

        self.connected = True
        logger.info("[MCP] Connected to SuperDocs MCP Server.")

    async def list_tools(self) -> List[Dict[str, Any]]:
        """
        MCP Protocol Request: tools/list
        Discovers available tools dynamically from the SuperDocs MCP Server.
        """
        if not self.connected:
            await self.connect()

        logger.info("[MCP] Discovering available tools")
        try:
            tools = superdocs_mcp_server.list_tools()
            self.discovered_tools = tools
            tool_names = [t["name"] for t in tools]
            logger.info(f"[MCP] Tools discovered:\n" + "\n".join([f"- {name}" for name in tool_names]))
            return tools
        except Exception as e:
            logger.error(f"[MCP] Failed to discover tools from MCP Server: {e}")
            raise MCPConnectionError(f"Failed to discover tools via MCP protocol: {e}")

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """
        MCP Protocol Request: tools/call
        Executes a tool dynamically via the Model Context Protocol.
        Does NOT use manual if/else dispatchers.
        """
        if not self.connected:
            await self.connect()

        logger.info(f"[MCP] Executing tool:\n{tool_name}")
        try:
            result = await superdocs_mcp_server.call_tool(tool_name, arguments)
            logger.info(f"[MCP] Tool completed")
            return result
        except Exception as e:
            logger.error(f"[MCP] Tool execution failed for '{tool_name}': {e}")
            raise RuntimeError(f"MCP Tool '{tool_name}' failed: {e}")


mcp_client = MCPClient()
