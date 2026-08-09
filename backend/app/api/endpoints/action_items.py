from typing import List, Optional
from fastapi import APIRouter, HTTPException, status, Body
from loguru import logger
from app.schemas.action_items import (
    ExtractActionItemsResponse,
    ExtractActionItemsDocumentResult,
    ExtractActionItemsRequest,
)
from app.services.superdocs_service import superdocs_service
from app.services.storage_service import storage_service
from app.services.text_extractor import text_extractor
from app.services.action_item_extractor_service import action_item_extractor_service

router = APIRouter()


@router.post("/action-items", response_model=ExtractActionItemsResponse, tags=["Action Items"])
async def extract_action_items(payload: Optional[ExtractActionItemsRequest] = None):
    """
    POST /api/action-items
    1. Reads target documents (filtered by payload.doc_ids if provided, or all documents).
    2. Extracts action items (task, owner, due_date) and strategic decisions from content.
    3. Saves extracted task items and decisions to SuperDocs (source of truth).
    4. Continues processing remaining documents if any single file fails.
    5. Returns structured JSON action items list to frontend.
    """
    all_documents = superdocs_service.get_all_documents()

    if payload and payload.doc_ids and len(payload.doc_ids) > 0:
        target_ids = set(payload.doc_ids)
        documents = [d for d in all_documents if d.id in target_ids]
        logger.info(f"Starting selective action item extraction for {len(documents)} target documents.")
    else:
        documents = all_documents
        logger.info(f"Starting full action item extraction for all {len(documents)} SuperDocs documents.")

    results: List[ExtractActionItemsDocumentResult] = []
    success_count = 0
    failure_count = 0

    for doc in documents:
        try:
            file_path = storage_service.get_file_path_for_document(doc.id)

            # 1. Extract text content
            if file_path and file_path.exists():
                text_content = text_extractor.extract_text(file_path)
            else:
                text_content = doc.summary or doc.title

            # 2. Extract action items and decisions via AI extractor
            action_items, decisions = await action_item_extractor_service.extract_action_items_and_decisions(
                doc.title, text_content
            )

            # 3. Save directly to SuperDocs source of truth
            superdocs_service.update_action_items_in_superdocs(doc.id, action_items, decisions)
            success_count += 1

            results.append(
                ExtractActionItemsDocumentResult(
                    doc_id=doc.id,
                    superdocs_id=doc.superdocs_id or f"sd-{doc.id}",
                    filename=doc.title,
                    action_items=action_items,
                    decisions=decisions,
                )
            )
            logger.info(f"Successfully extracted {len(action_items)} action items & {len(decisions)} decisions for '{doc.title}'.")

        except Exception as e:
            logger.error(f"Failed to extract action items for document '{doc.title}': {e}")
            failure_count += 1
            results.append(
                ExtractActionItemsDocumentResult(
                    doc_id=doc.id,
                    superdocs_id=doc.superdocs_id or f"sd-{doc.id}",
                    filename=doc.title,
                    action_items=[],
                    decisions=[],
                )
            )

    return ExtractActionItemsResponse(
        success=True,
        message=f"Action item extraction complete. Extracted for {success_count} documents.",
        total_processed=success_count,
        total_failed=failure_count,
        data=results,
    )
