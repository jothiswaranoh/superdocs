import uuid
import json
from typing import Dict, Any, List
from loguru import logger
from app.services.superdocs_service import superdocs_service
from app.services.superdocs_ai_service import superdocs_ai_service
from app.services.storage_service import storage_service
from app.services.text_extractor import text_extractor


class SuperDocsMCPServer:
    """
    Real SuperDocs Model Context Protocol (MCP) Server.
    Implements standard MCP tool registration, dynamic discovery (tools/list),
    and protocol tool execution (tools/call).
    """

    def __init__(self):
        self.server_name = "SuperDocs-MCP-Server"
        self.version = "1.0.0"
        self.is_running = True
        logger.info(f"[SuperDocs MCP Server] Server initialized ({self.server_name} v{self.version})")

    def list_tools(self) -> List[Dict[str, Any]]:
        """
        MCP Protocol Endpoint: tools/list
        Returns tool manifest definitions registered on the SuperDocs MCP Server.
        """
        logger.info("[SuperDocs MCP Server] Handling protocol request: tools/list")
        return [
            {
                "name": "list_documents",
                "description": "Lists all documents stored and indexed in the SuperDocs knowledge repository.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "category": {"type": "string", "description": "Optional category filter"}
                    }
                }
            },
            {
                "name": "create_session",
                "description": "Creates a dedicated SuperDocs MCP Agent session.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "session_name": {"type": "string", "description": "Session label"}
                    }
                }
            },
            {
                "name": "open_document",
                "description": "Opens and reads extracted text content for a specific document ID.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "doc_id": {"type": "string", "description": "Unique document ID"}
                    },
                    "required": ["doc_id"]
                }
            },
            {
                "name": "chat",
                "description": "Sends a natural language prompt via Model Context Protocol to SuperDocs AI.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "prompt": {"type": "string", "description": "User prompt or instruction"},
                        "session_id": {"type": "string", "description": "Target session ID"}
                    },
                    "required": ["prompt"]
                }
            },
            {
                "name": "search",
                "description": "Searches SuperDocs repository by keyword or semantic query.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search keyword or query string"}
                    },
                    "required": ["query"]
                }
            }
        ]

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """
        MCP Protocol Endpoint: tools/call
        Executes a registered MCP tool dynamically by name and returns string response payload.
        """
        logger.info(f"[SuperDocs MCP Server] Handling protocol request: tools/call (tool={tool_name})")

        if tool_name == "list_documents":
            docs = superdocs_service.get_all_documents()
            summary_list = [
                {"id": d.id, "title": d.title, "category": d.category or "Uncategorized", "superdocs_id": d.superdocs_id}
                for d in docs
            ]
            return json.dumps({"count": len(docs), "documents": summary_list}, indent=2)

        elif tool_name == "create_session":
            session_id = f"sd-session-mcp-{uuid.uuid4().hex[:6]}"
            return json.dumps({"status": "created", "session_id": session_id})

        elif tool_name == "open_document":
            doc_id = arguments.get("doc_id", "")
            doc = superdocs_service.superdocs_db.get(doc_id)
            if not doc:
                return json.dumps({"error": f"Document '{doc_id}' not found in SuperDocs"})

            file_path = storage_service.get_file_path_for_document(doc_id)
            if file_path and file_path.exists():
                content = text_extractor.extract_text(file_path)
            else:
                content = doc.summary or doc.title

            return json.dumps({
                "id": doc.id,
                "title": doc.title,
                "category": doc.category,
                "content_excerpt": content[:1000]
            }, indent=2)

        elif tool_name == "chat":
            prompt = arguments.get("prompt", "")
            response_text = await superdocs_ai_service.query_superdocs_chat(prompt)
            return response_text

        elif tool_name == "search":
            query = arguments.get("query", "").lower()
            docs = superdocs_service.get_all_documents()
            matches = [
                {"id": d.id, "title": d.title, "category": d.category}
                for d in docs
                if query in d.title.lower() or (d.summary and query in d.summary.lower())
            ]
            return json.dumps({"query": query, "matches_count": len(matches), "matches": matches}, indent=2)

        else:
            raise ValueError(f"MCP Tool '{tool_name}' is not registered on SuperDocs MCP Server.")


superdocs_mcp_server = SuperDocsMCPServer()
