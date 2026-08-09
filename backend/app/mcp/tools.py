from typing import List, Dict, Any


def get_registered_mcp_tools() -> List[Dict[str, Any]]:
    """Return tool schemas available for SuperDocs AI Agent."""
    return [
        {
            "name": "superdocs_semantic_search",
            "description": "Perform hybrid vector & keyword search over indexed documents",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search prompt"},
                    "limit": {"type": "integer", "default": 5}
                },
                "required": ["query"]
            }
        },
        {
            "name": "generate_executive_summary",
            "description": "Synthesize multiple documents into a structured executive brief",
            "parameters": {
                "type": "object",
                "properties": {
                    "document_ids": {"type": "array", "items": {"type": "string"}},
                    "topic": {"type": "string"}
                },
                "required": ["document_ids"]
            }
        }
    ]
