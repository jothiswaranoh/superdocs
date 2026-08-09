from typing import Dict, Any, Optional
from loguru import logger


class MCPClientStub:
    """MCP Protocol Client stub interface for future extension."""

    def __init__(self, server_url: str):
        self.server_url = server_url

    async def connect(self) -> bool:
        """Establish connection to remote MCP server."""
        logger.info(f"[MCP Stub] Connecting to {self.server_url}...")
        return True

    async def send_request(self, method: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Send JSON-RPC request to MCP server."""
        logger.info(f"[MCP Stub] Calling method '{method}' with params: {params}")
        return {"jsonrpc": "2.0", "result": {"status": "ok"}, "id": 1}
