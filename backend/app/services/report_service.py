import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
from loguru import logger

from app.schemas.reports import ReportItem
from app.schemas.auth import UserProfile


class ReportService:
    """
    Primary service for persisting, fetching, filtering, and managing generated reports
    in the SuperDocs Reports Library with multi-user isolation.
    """

    def __init__(self):
        self.reports_db: Dict[str, ReportItem] = {}
        self._seed_initial_reports()

    def _seed_initial_reports(self) -> None:
        """Seed representative initial reports into the SuperDocs Reports Library."""
        initial_reports = [
            ReportItem(
                id="rep-admin-001",
                title="SuperDocs AI Architecture Whitepaper Synthesis",
                report_type="Research Report",
                markdown_content=(
                    "# SuperDocs AI Architecture Whitepaper Synthesis\n\n"
                    "## Executive Summary\n"
                    "Project Phoenix provides an asynchronous FastAPI orchestration framework backed by SuperDocs API as the single source of truth for indexed files, categorization metadata, and AI chat sessions.\n\n"
                    "## Current Project Status\n"
                    "System features automated document categorization, per-document AI analysis isolation, and Model Context Protocol (MCP) agent tool calls.\n\n"
                    "## Key Themes\n"
                    "• Architecture & REST APIs\n"
                    "• SuperDocs Source of Truth\n"
                    "• Multi-User Authorization & Token Isolation\n\n"
                    "## Major Decisions\n"
                    "• Adopt FastAPI and Pydantic v2 for backend contracts.\n"
                    "• Enforce Bearer token security across all protected routes.\n\n"
                    "## Risks & Recommendations\n"
                    "• Implement rate limiting for bulk document imports."
                ),
                generated_by="admin@superdocs.app",
                user_id="usr-admin-001",
                generated_at="2026-07-26T08:30:00Z",
                document_count=5,
                status="Ready"
            ),
            ReportItem(
                id="rep-user-001",
                title="Quarterly Technical & Performance Research Brief",
                report_type="Performance Report",
                markdown_content=(
                    "# Quarterly Technical & Performance Research Brief\n\n"
                    "## Executive Summary\n"
                    "This brief synthesizes technical research on vector search indexing throughput, upload validation pipelines, and frontend Vite React 19 rendering optimization.\n\n"
                    "## Key Themes\n"
                    "• High Throughput File Extraction (PDF, DOCX, XLSX, MD, CSV)\n"
                    "• Local Multi-User Document Ownership\n\n"
                    "## Recommendations\n"
                    "• Add client-side drag-and-drop format validation.\n"
                    "• Enable WebSocket streaming for batch analysis feedback."
                ),
                generated_by="user@superdocs.app",
                user_id="usr-user-002",
                generated_at="2026-07-26T09:15:00Z",
                document_count=3,
                status="Ready"
            )
        ]

        for rep in initial_reports:
            self.reports_db[rep.id] = rep
        logger.info(f"ReportService initialized with {len(self.reports_db)} seeded reports in Reports Library.")

    def save_report(
        self,
        title: str,
        report_type: str,
        markdown_content: str,
        user: UserProfile,
        document_count: int = 1,
        report_id: Optional[str] = None
    ) -> ReportItem:
        """Saves a new or updated report into the SuperDocs Reports Library."""
        rid = report_id or f"rep-{uuid.uuid4().hex[:8]}"
        rep_item = ReportItem(
            id=rid,
            title=title,
            report_type=report_type,
            markdown_content=markdown_content,
            generated_by=user.email,
            user_id=user.id,
            generated_at=datetime.utcnow().isoformat() + "Z",
            document_count=document_count,
            status="Ready"
        )
        self.reports_db[rid] = rep_item
        logger.info(f"[Reports Library] Saved '{title}' (ID: {rid}, Type: {report_type}) for user '{user.email}'")
        return rep_item

    def get_reports_for_user(
        self,
        user: UserProfile,
        report_type_filter: Optional[str] = None,
        user_id_filter: Optional[str] = None
    ) -> List[ReportItem]:
        """
        Retrieves report library list with multi-user isolation:
        - Normal user: returns ONLY reports where rep.user_id == user.id
        - Admin user: returns all reports (or filtered by user_id_filter)
        """
        all_reps = list(self.reports_db.values())

        # Sort newest first
        all_reps.sort(key=lambda r: r.generated_at, reverse=True)

        if user.role != "admin":
            filtered = [r for r in all_reps if r.user_id == user.id]
        else:
            if user_id_filter and user_id_filter != "all":
                filtered = [r for r in all_reps if r.user_id == user_id_filter or r.generated_by == user_id_filter]
            else:
                filtered = all_reps

        if report_type_filter and report_type_filter != "all":
            filtered = [r for r in filtered if r.report_type.lower() == report_type_filter.lower()]

        return filtered

    def get_report(self, report_id: str) -> Optional[ReportItem]:
        """Fetch single report from database."""
        return self.reports_db.get(report_id)

    def delete_report(self, report_id: str, current_user: UserProfile) -> bool:
        """Deletes report with ownership authorization check."""
        rep = self.reports_db.get(report_id)
        if not rep:
            return False

        if current_user.role != "admin" and rep.user_id != current_user.id:
            raise PermissionError("Access forbidden: You can only delete your own reports.")

        del self.reports_db[report_id]
        logger.info(f"[Reports Library] Deleted report '{report_id}' by user '{current_user.email}'")
        return True


report_service = ReportService()
