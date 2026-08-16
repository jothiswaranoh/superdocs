from typing import List
from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.orm import Session
from loguru import logger
from app.schemas.analyze import AnalyzeResponse, AnalyzeDocumentItem
from app.schemas.auth import UserProfile
from app.services.storage_service import storage_service
from app.services.superdocs_service import superdocs_service
from app.services.text_extractor import text_extractor
from app.services.classifier_service import classifier_service
from app.api.middleware.auth_middleware import get_current_user
from app.core.database import get_db
from app.models.document import Document

router = APIRouter()


@router.post("/analyze", response_model=AnalyzeResponse, tags=["Analyze"])
async def analyze_documents(
    current_user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    POST /api/analyze
    Analyzes and categorizes documents owned by the authenticated user.
    Uses PostgreSQL database storage and updates category metadata.
    """
    filter_user_id = current_user.id if current_user.role != "admin" else None
    documents = storage_service.get_all_documents(db, user_id_filter=filter_user_id)
    logger.info(f"Starting AI analysis & SuperDocs sync for {len(documents)} documents (User: {current_user.email}).")

    analyzed_items: List[AnalyzeDocumentItem] = []
    synced_count = 0
    failed_count = 0

    for doc in documents:
        try:
            file_path = storage_service.get_file_path_for_document(db, doc.id)

            if file_path and file_path.exists():
                content_text = text_extractor.extract_text(file_path)
            else:
                content_text = doc.summary or doc.title

            category, confidence, reason = await classifier_service.classify_document(
                filename=doc.title,
                content=content_text
            )

            # Update database model with category & confidence
            doc_model = db.query(Document).filter(Document.id == doc.id).first()
            if doc_model:
                doc_model.category = category
                doc_model.confidence = confidence
                db.commit()

            sync_res = await superdocs_service.save_document_to_superdocs(
                doc_id=doc.id,
                filename=doc.title,
                category=category,
                confidence=confidence,
                reason=reason,
                file_path=file_path,
                user_id=current_user.id,
                uploaded_by=current_user.email
            )

            superdocs_id = sync_res.get("superdocs_id", doc.superdocs_id or f"sd-{doc.id}")
            sync_status = sync_res.get("sync_status", "synced")

            if sync_res.get("success", True):
                synced_count += 1
            else:
                failed_count += 1

            analyzed_items.append(
                AnalyzeDocumentItem(
                    doc_id=doc.id,
                    superdocs_id=superdocs_id,
                    filename=doc.title,
                    category=category,
                    confidence=confidence,
                    reason=reason,
                    sync_status=sync_status,
                    summary_snippet=doc.summary or content_text[:150]
                )
            )

        except Exception as e:
            logger.error(f"Error analyzing document '{doc.title}': {e}")
            failed_count += 1

    return AnalyzeResponse(
        success=True,
        message=f"Categorization complete. {synced_count} saved to SuperDocs" + (f", {failed_count} failed." if failed_count > 0 else "."),
        total_analyzed=len(analyzed_items),
        total_synced=synced_count,
        total_failed=failed_count,
        data=analyzed_items
    )
