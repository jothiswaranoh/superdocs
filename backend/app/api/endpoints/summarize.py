from typing import List, Optional
from fastapi import APIRouter, HTTPException, status, Body
from loguru import logger
from app.schemas.summarize import SummarizeResponse, SummarizeDocumentItem, SummarizeRequest
from app.services.superdocs_service import superdocs_service
from app.services.storage_service import storage_service
from app.services.text_extractor import text_extractor
from app.services.summarizer_service import summarizer_service

router = APIRouter()


@router.post("/summarize", response_model=SummarizeResponse, tags=["Summarize"])
async def summarize_documents(payload: Optional[SummarizeRequest] = None):
    """
    POST /api/summarize
    1. Reads target documents (filtered by payload.doc_ids if provided, or all documents).
    2. Generates a concise 3 to 8 sentence AI summary for each document.
    3. Saves summary directly into SuperDocs (source of truth).
    4. Continues processing remaining documents if any single file fails.
    5. Returns structured JSON summaries list.
    """
    all_documents = superdocs_service.get_all_documents()
    
    # Filter by target doc_ids if specified
    if payload and payload.doc_ids and len(payload.doc_ids) > 0:
        target_ids = set(payload.doc_ids)
        documents = [d for d in all_documents if d.id in target_ids]
        logger.info(f"Starting selective AI summarization for {len(documents)} target documents: {payload.doc_ids}")
    else:
        documents = all_documents
        logger.info(f"Starting full AI summarization for all {len(documents)} SuperDocs documents.")

    summarized_items: List[SummarizeDocumentItem] = []
    success_count = 0
    failure_count = 0

    for doc in documents:
        try:
            file_path = storage_service.get_file_path_for_document(doc.id)

            # 1. Read document text content
            if file_path and file_path.exists():
                text_content = text_extractor.extract_text(file_path)
            else:
                text_content = doc.summary or doc.title

            # 2. Generate 3 to 8 sentence summary via AI summarizer
            summary_text = await summarizer_service.generate_summary(doc.title, text_content)

            # 3. Save summary into SuperDocs source of truth
            superdocs_service.update_summary_in_superdocs(doc.id, summary_text)
            success_count += 1

            summarized_items.append(
                SummarizeDocumentItem(
                    doc_id=doc.id,
                    superdocs_id=doc.superdocs_id or f"sd-{doc.id}",
                    filename=doc.title,
                    summary=summary_text,
                    category=doc.category or "Uncategorized",
                    confidence=doc.confidence or 0.95
                )
            )
            logger.info(f"Successfully generated summary for '{doc.title}' and saved to SuperDocs.")

        except Exception as e:
            logger.error(f"Failed to summarize document '{doc.title}': {e}")
            failure_count += 1
            summarized_items.append(
                SummarizeDocumentItem(
                    doc_id=doc.id,
                    superdocs_id=doc.superdocs_id or f"sd-{doc.id}",
                    filename=doc.title,
                    summary=doc.summary or "Summary generation failed.",
                    category=doc.category or "Uncategorized",
                    confidence=doc.confidence or 0.0
                )
            )

    return SummarizeResponse(
        success=True,
        message=f"Summarization complete. {success_count} summaries saved to SuperDocs.",
        total_summarized=success_count,
        total_failed=failure_count,
        data=summarized_items
    )
