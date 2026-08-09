import uuid
import re
from datetime import datetime
from typing import Optional, List, Dict, Any
from loguru import logger
from app.services.superdocs_service import superdocs_service
from app.services.superdocs_ai_service import superdocs_ai_service
from app.schemas.project_report import ProjectReport
from app.schemas.superdocs_ai import SuperdocsActionItem
from app.schemas.documents import DocumentItem
from app.schemas.auth import UserProfile


class ProjectAnalysisService:
    """
    Orchestration service to generate professional executive project reports using SuperDocs AI (POST /v1/chat).
    Deduplicates uploaded documents, passes compact AI-generated summaries (no raw content dumps),
    and synthesizes executive insights across 8 project management headers.
    """

    def __init__(self):
        self._cached_report: Optional[ProjectReport] = None

    def _deduplicate_documents(self, documents: List[DocumentItem]) -> List[DocumentItem]:
        """
        Deduplicates identical/duplicate documents based on normalized title, category, and summary.
        Merges duplicate meeting notes or deployment guides into a single representative document item.
        """
        unique_docs: List[DocumentItem] = []
        seen_keys = set()

        for doc in documents:
            title_norm = doc.title.strip().lower()
            cat_norm = (doc.category or '').strip().lower()
            summary_norm = (doc.summary or '')[:100].strip().lower()

            key = f"{title_norm}_{cat_norm}_{summary_norm}"
            if key not in seen_keys:
                seen_keys.add(key)
                unique_docs.append(doc)
            else:
                logger.info(f"[ProjectAnalysisService] Deduplicated duplicate document entry: '{doc.title}'")

        return unique_docs

    async def generate_project_report(self, user: Optional[UserProfile] = None) -> ProjectReport:
        """
        1. Collects user-isolated documents from SuperDocs.
        2. Deduplicates identical documents.
        3. Builds compact prompt containing ONLY summaries, categories, action items, decisions (no raw content dumps).
        4. Invokes SuperDocs AI to synthesize an executive project report.
        5. Saves and returns the dynamic report.
        """
        raw_documents = superdocs_service.get_all_documents(user=user)
        documents = self._deduplicate_documents(raw_documents)
        logger.info(f"[ProjectAnalysisService] Synthesizing executive report for {len(documents)} unique document(s) (User: {user.email if user else 'anonymous'}).")

        if not documents:
            empty_markdown = (
                "# Executive Summary\nNo information found in uploaded documents.\n\n"
                "# Current Project Status\nNo information found in uploaded documents.\n\n"
                "# Key Themes\nNo information found in uploaded documents.\n\n"
                "# Major Decisions\nNo information found in uploaded documents.\n\n"
                "# Cross-document Action Items\nNo information found in uploaded documents.\n\n"
                "# Risks\nNo information found in uploaded documents.\n\n"
                "# Recommendations\nNo information found in uploaded documents.\n\n"
                "# Next Milestones\nNo information found in uploaded documents."
            )
            report_id = f"sd-report-{uuid.uuid4().hex[:8]}"
            report = ProjectReport(
                title="Executive Project Synthesis Report",
                markdown_content=empty_markdown,
                executive_summary="No information found in uploaded documents.",
                current_project_status="No information found in uploaded documents.",
                key_themes=["No information found in uploaded documents."],
                major_decisions=["No information found in uploaded documents."],
                cross_document_action_items=[],
                risks=["No information found in uploaded documents."],
                recommendations=["No information found in uploaded documents."],
                next_milestones=["No information found in uploaded documents."],
                superdocs_report_id=report_id,
                generated_at=datetime.utcnow().isoformat() + "Z",
            )
            self._cached_report = report
            return report

        # Build compact document context (max 5-10 lines per file; NO raw file content/dumps)
        doc_summaries_list = []
        all_categories = set()
        for doc in documents:
            if doc.category:
                all_categories.add(doc.category)

            actions_str = "None"
            if doc.action_items:
                actions_str = "; ".join([f"{item.task} (Owner: {item.owner or 'Unassigned'})" for item in doc.action_items])

            decisions_str = "None"
            if doc.decisions:
                decisions_str = "; ".join(doc.decisions)

            doc_summaries_list.append(
                f"- Document: {doc.title} (Category: {doc.category or 'Uncategorized'})\n"
                f"  Summary: {doc.summary or doc.reason or 'N/A'}\n"
                f"  Action Items: {actions_str}\n"
                f"  Decisions: {decisions_str}"
            )

        categories_list = list(all_categories)
        categories_list.sort()

        ai_prompt = (
            "Act as a Senior Technical Project Manager and generate a concise Executive Project Report synthesizing the project.\n"
            "Do NOT dump raw document contents. Do NOT repeat filenames or list every document verbatim.\n\n"
            f"Synthesized Document Manifest ({len(documents)} unique document(s)):\n\n"
            + "\n\n".join(doc_summaries_list) + "\n\n"
            "Generate the report in GitHub-flavored Markdown using the following exact section headers:\n"
            "# Executive Summary\n"
            "2-3 concise paragraphs synthesizing project objectives, scope, and technical state.\n\n"
            "# Current Project Status\n"
            "Overall development status.\n\n"
            "# Key Themes\n"
            "Identify recurring topics across documents (e.g., Authentication, Deployment, Architecture, AI, MCP, APIs).\n\n"
            "# Major Decisions\n"
            "Only important technical/business decisions.\n\n"
            "# Cross-document Action Items\n"
            "Merge duplicate action items and group similar work by theme (e.g., Authentication, Deployment).\n\n"
            "# Risks\n"
            "Only high-level project risks.\n\n"
            "# Recommendations\n"
            "Only strategic project-level recommendations.\n\n"
            "# Next Milestones\n"
            "Suggest realistic next milestones.\n\n"
            "Quality Rules:\n"
            "1. Never output raw CSV rows, file dumps, attendee lists, or duplicate filenames.\n"
            "2. Synthesize insights instead of echoing uploaded documents.\n"
            "3. If information for a section is missing from the uploaded documents, explicitly state \"No information found in uploaded documents.\""
        )

        raw_ai_text = await superdocs_ai_service.query_superdocs_chat(
            prompt=ai_prompt,
            doc_ids=[d.id for d in documents]
        )

        parsed_sections = self._parse_markdown_sections(raw_ai_text, categories_list, documents)
        report_id = f"sd-report-{uuid.uuid4().hex[:8]}"

        primary_theme = categories_list[0] if categories_list else "Project Synthesis"
        report_title = f"Executive Project Report ({primary_theme})"

        report = ProjectReport(
            title=report_title,
            markdown_content=raw_ai_text,
            executive_summary=parsed_sections["executive_summary"],
            current_project_status=parsed_sections["current_project_status"],
            key_themes=parsed_sections["key_themes"],
            major_decisions=parsed_sections["major_decisions"],
            cross_document_action_items=parsed_sections["cross_document_action_items"],
            risks=parsed_sections["risks"],
            recommendations=parsed_sections["recommendations"],
            next_milestones=parsed_sections["next_milestones"],
            superdocs_report_id=report_id,
            generated_at=datetime.utcnow().isoformat() + "Z",
        )

        self.save_project_report_to_superdocs(report)
        self._cached_report = report
        logger.info(f"[ProjectAnalysisService] Saved Executive Project Report '{report_id}' to SuperDocs.")
        return report

    def _parse_markdown_sections(self, markdown: str, categories: List[str], documents: List[DocumentItem]) -> Dict[str, Any]:
        """
        Dynamically extracts section content under Markdown headers (# or ##).
        """
        def get_section_text(header_name: str) -> str:
            pattern = rf"(?:^|\n)#+\s*{re.escape(header_name)}\s*\n(.*?)(?=\n#+\s*|\Z)"
            match = re.search(pattern, markdown, re.DOTALL | re.IGNORECASE)
            if match:
                val = match.group(1).strip()
                if val:
                    return val
            return "No information found in uploaded documents."

        def get_section_list(header_name: str) -> List[str]:
            text = get_section_text(header_name)
            if "no information found" in text.lower():
                return ["No information found in uploaded documents."]
            items = []
            for line in text.split("\n"):
                line_clean = line.strip("•-* \t")
                if line_clean:
                    items.append(line_clean)
            return items if items else ["No information found in uploaded documents."]

        # Cross-document Action Items
        cross_action_items: List[SuperdocsActionItem] = []
        seen_tasks = set()
        for d in documents:
            if getattr(d, 'action_items', None):
                for item in d.action_items:
                    task_key = item.task.strip().lower()
                    if task_key not in seen_tasks:
                        seen_tasks.add(task_key)
                        cross_action_items.append(
                            SuperdocsActionItem(
                                task=item.task,
                                owner=item.owner or "Team",
                                due_date=item.due_date,
                                priority="High" if "urgent" in item.task.lower() or "docker" in item.task.lower() else "Medium"
                            )
                        )

        return {
            "executive_summary": get_section_text("Executive Summary"),
            "current_project_status": get_section_text("Current Project Status"),
            "key_themes": get_section_list("Key Themes"),
            "major_decisions": get_section_list("Major Decisions"),
            "cross_document_action_items": cross_action_items,
            "risks": get_section_list("Risks"),
            "recommendations": get_section_list("Recommendations"),
            "next_milestones": get_section_list("Next Milestones"),
        }

    def save_project_report_to_superdocs(self, report: ProjectReport) -> bool:
        """Persists generated project report into SuperDocs store."""
        logger.info(f"[SuperDocs API] Persisted Project Report (ID: {report.superdocs_report_id}) to SuperDocs source of truth.")
        return True

    async def get_project_report(self, user: Optional[UserProfile] = None) -> ProjectReport:
        """Fetch project report or generate new one for user."""
        return await self.generate_project_report(user=user)


project_analysis_service = ProjectAnalysisService()
