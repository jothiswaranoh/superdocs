from typing import List


class Planner:
    """Deconstructs natural language prompts into autonomous multi-step execution plans."""

    def create_plan(self, prompt: str) -> List[str]:
        """Returns step-by-step plan based on user prompt instructions."""
        p_lower = prompt.lower()

        if "analyze" in p_lower or "executive report" in p_lower or "report" in p_lower:
            return [
                "List project documents via MCP tool list_documents",
                "Open dedicated SuperDocs session via MCP tool create_session",
                "Read document content and metadata",
                "Generate executive summaries via MCP chat",
                "Extract project action items and decisions",
                "Synthesize final executive report"
            ]

        if "docker" in p_lower or "auth" in p_lower or "find" in p_lower or "search" in p_lower:
            return [
                "List workspace documents via MCP tool list_documents",
                "Open SuperDocs session via MCP tool create_session",
                "Query SuperDocs MCP chat for matching document references",
                "Format document search results"
            ]

        if "action items" in p_lower or "tasks" in p_lower:
            return [
                "List workspace documents via MCP tool list_documents",
                "Open SuperDocs session via MCP tool create_session",
                "Extract action items and assigned owners via MCP chat",
                "Format prioritized action items checklist"
            ]

        # Default multi-step plan
        return [
            "List project documents via MCP tool list_documents",
            "Open SuperDocs session via MCP tool create_session",
            "Process request through SuperDocs AI chat engine",
            "Synthesize structured response"
        ]


planner = Planner()
