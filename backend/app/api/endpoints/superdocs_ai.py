from typing import Optional
from fastapi import APIRouter, status
from loguru import logger
from app.schemas.superdocs_ai import (
    SuperdocsAIRequest,
    SuperdocsSummarizeResponse,
    SuperdocsActionItemsResponse,
)
from app.services.superdocs_ai_service import superdocs_ai_service

router = APIRouter()


@router.post("/superdocs/summarize", response_model=SuperdocsSummarizeResponse, tags=["SuperDocs AI"])
async def superdocs_summarize(payload: Optional[SuperdocsAIRequest] = None):
    """
    POST /api/superdocs/summarize
    Calls SuperDocs AI POST /v1/chat endpoint with prompt:
    "Summarize all uploaded documents. Return: Executive Summary, Key Findings, Important Decisions"
    """
    doc_ids = payload.doc_ids if payload else None
    logger.info(f"[SuperDocs AI Endpoint] Summarizing via SuperDocs AI (doc_ids={doc_ids})")
    response = await superdocs_ai_service.summarize_documents(doc_ids)
    return response


@router.post("/superdocs/action-items", response_model=SuperdocsActionItemsResponse, tags=["SuperDocs AI"])
async def superdocs_action_items(payload: Optional[SuperdocsAIRequest] = None):
    """
    POST /api/superdocs/action-items
    Calls SuperDocs AI POST /v1/chat endpoint with prompt:
    "Extract all action items from the uploaded documents. Return: Task, Owner, Due Date, Priority"
    """
    doc_ids = payload.doc_ids if payload else None
    logger.info(f"[SuperDocs AI Endpoint] Extracting action items via SuperDocs AI (doc_ids={doc_ids})")
    response = await superdocs_ai_service.extract_action_items(doc_ids)
    return response
