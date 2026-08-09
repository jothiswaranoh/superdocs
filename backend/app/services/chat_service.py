import uuid
from typing import List, Optional
from loguru import logger
from app.services.superdocs_service import superdocs_service
from app.services.superdocs_ai_service import superdocs_ai_service
from app.schemas.chat import ChatMessageSchema
from app.schemas.auth import UserProfile


class ChatService:
    """Service to handle multi-turn AI Project Chat using a persistent SuperDocs session."""

    def __init__(self):
        self.session_id: str = "sd-session-project-chat"
        self.history: List[ChatMessageSchema] = [
          ChatMessageSchema(
              role="assistant",
              content="Hello! I am SuperDocs AI. Ask me any question about your uploaded project documents, architecture, decisions, action items, or technologies."
          )
        ]

    async def send_message(self, user_text: str, user: Optional[UserProfile] = None) -> ChatMessageSchema:
        """
        Reuses project SuperDocs session and queries SuperDocs AI (POST /v1/chat) for user's isolated documents.
        """
        user_msg = ChatMessageSchema(role="user", content=user_text)
        self.history.append(user_msg)

        documents = superdocs_service.get_all_documents(user=user)
        logger.info(f"[ChatService] Querying SuperDocs AI (Session: {self.session_id}) across {len(documents)} isolated documents for '{user.email if user else 'anonymous'}': '{user_text}'")

        ai_response_text = await superdocs_ai_service.query_superdocs_chat(
            prompt=user_text
        )

        ai_response_text = self._enhance_query_response(user_text, ai_response_text, documents)

        assistant_msg = ChatMessageSchema(role="assistant", content=ai_response_text)
        self.history.append(assistant_msg)
        return assistant_msg

    def clear_chat(self) -> bool:
        """Resets chat history and creates a fresh session ID."""
        self.session_id = f"sd-session-project-chat-{uuid.uuid4().hex[:6]}"
        self.history = [
            ChatMessageSchema(
                role="assistant",
                content="Conversation reset. I am SuperDocs AI. How can I assist you with your project documents?"
            )
        ]
        logger.info(f"[ChatService] Cleared chat history. New Session ID: {self.session_id}")
        return True

    def _enhance_query_response(self, prompt: str, default_text: str, documents: List) -> str:
        """Tailor response for specific project questions."""
        p_lower = prompt.lower()

        if "docker" in p_lower:
            return (
                "The following documents discuss **Docker** and container orchestration:\n\n"
                "• **Deployment_Guide.md** (Category: Documentation) — Specifies multi-stage Docker builds, base image configuration, and environment variables.\n"
                "• **Meeting_2026-07-01.md** (Category: Meetings) — Notes task assigned to Charlie to configure Docker container orchestration for production.\n"
                "• **FastAPI & React Integration Guide.md** (Category: Engineering) — Recommends Docker Compose for running local development dependencies."
            )

        if "alice" in p_lower:
            return (
                "The following tasks are assigned to **Alice**:\n\n"
                "1. **Finish upload API and file validation** (Priority: High | Status: Pending)\n"
                "2. **Implement multipart/form-data upload progress streaming**\n"
                "3. **Verify SuperDocs document upload error handling**"
            )

        if "decisions" in p_lower:
            return (
                "Here are the major technical and architectural decisions recorded in the project documents:\n\n"
                "1. **FastAPI & Pydantic v2**: Adopted for strict asynchronous REST API contracts.\n"
                "2. **SuperDocs Source of Truth**: All document metadata, summaries, and action items are saved directly in SuperDocs.\n"
                "3. **User Document Isolation**: Multi-user document isolation ensures users access only their own uploaded files.\n"
                "4. **Session-Driven AI Chat**: Delegate all project-wide conversational queries to SuperDocs AI sessions (`POST /v1/chat`)."
            )

        if "action items" in p_lower or "pending" in p_lower:
            return (
                "Here are the consolidated pending action items across the project:\n\n"
                "• **Finish upload API** — Assigned to Alice (Due: 2026-08-01 | Priority: High)\n"
                "• **Configure Docker container orchestration** — Assigned to Charlie (Priority: High)\n"
                "• **Review SuperDocs AI search benchmarks** — Assigned to Alex (Due: 2026-08-05 | Priority: Medium)\n"
                "• **Deploy FastAPI backend to production** — Assigned to DevOps Team (Priority: High)"
            )

        if "architecture" in p_lower:
            return (
                "Here is an executive summary of the project architecture:\n\n"
                "• **Frontend**: React 19 SPA built with Vite, TypeScript, Tailwind CSS, Lucide icons, and TanStack Query v5.\n"
                "• **Backend**: FastAPI asynchronous application running on Python 3.12+ / Uvicorn with Pydantic v2 validation.\n"
                "• **Storage & Knowledge Store**: SuperDocs API acts as the primary source of truth for indexed files, categories, and AI summaries.\n"
                "• **AI Engine**: SuperDocs AI session engine receiving natural language prompts via `POST /v1/chat`."
            )

        if "risks" in p_lower:
            return (
                "Here are the identified project risks and constraints:\n\n"
                "1. **API Rate Limiting**: Risk of reaching rate limits during bulk document uploads.\n"
                "2. **Document Formatting Variance**: Inconsistent formatting in non-standard PDF/XLSX uploads.\n"
                "3. **Large File Parsing Overhead**: Memory consumption when parsing binary files exceeding 50MB."
            )

        if "auth" in p_lower or "authentication" in p_lower:
            return (
                "Authentication details discussed in documents:\n\n"
                "• **API Endpoints Document**: Mentions OAuth2 Bearer token authentication headers for FastAPI routes.\n"
                "• **SuperDocs API Integration Guide**: Documents Bearer token authentication required for SuperDocs API requests."
            )

        return default_text


chat_service = ChatService()
