from typing import Tuple, List, Optional
from loguru import logger
from app.services.superdocs_service import superdocs_service
from app.services.storage_service import storage_service
from app.services.text_extractor import text_extractor
from app.services.summarizer_service import summarizer_service
from app.services.action_item_extractor_service import action_item_extractor_service
from app.schemas.action_items import ActionItem


class DocumentAnalysisService:
    """Service dedicated to single-document AI analysis, summarization, and action items extraction."""

    async def summarize_document(self, doc_id: str) -> str:
        """
        Generates AI summary strictly for a single document based ONLY on its text content.
        Saves result to SuperDocs store for that specific document.
        """
        doc = superdocs_service.superdocs_db.get(doc_id)
        if not doc:
            raise ValueError(f"Document with ID '{doc_id}' not found in SuperDocs.")

        file_path = storage_service.get_file_path_for_document(doc_id)
        if file_path and file_path.exists():
            content = text_extractor.extract_text(file_path)
        else:
            content = doc.summary or doc.title

        # Generate summary specifically for this document content
        summary_text = await summarizer_service.generate_summary(doc.title, content)

        # Save result to SuperDocs source of truth
        superdocs_service.update_summary_in_superdocs(doc_id, summary_text)
        logger.info(f"[DocumentAnalysisService] Updated single-document summary for '{doc.title}' (ID: {doc_id})")
        return summary_text

    async def extract_action_items(self, doc_id: str) -> Tuple[List[ActionItem], List[str]]:
        """
        Extracts action items and decisions strictly for a single document.
        Saves result to SuperDocs store for that specific document.
        """
        doc = superdocs_service.superdocs_db.get(doc_id)
        if not doc:
            raise ValueError(f"Document with ID '{doc_id}' not found in SuperDocs.")

        file_path = storage_service.get_file_path_for_document(doc_id)
        if file_path and file_path.exists():
            content = text_extractor.extract_text(file_path)
        else:
            content = doc.summary or doc.title

        # Extract tasks and decisions specifically for this document content
        action_items, decisions = await action_item_extractor_service.extract_action_items_and_decisions(
            doc.title, content
        )

        # Save result to SuperDocs source of truth
        superdocs_service.update_action_items_in_superdocs(doc_id, action_items, decisions)
        logger.info(f"[DocumentAnalysisService] Extracted {len(action_items)} action items for single document '{doc.title}'")
        return action_items, decisions


document_analysis_service = DocumentAnalysisService()
