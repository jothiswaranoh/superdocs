from fastapi import APIRouter, HTTPException, Depends, status
from loguru import logger
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.auth import UserProfile
from app.services.chat_service import chat_service
from app.api.middleware.auth_middleware import get_current_user

router = APIRouter()


@router.post("/chat", response_model=ChatResponse, tags=["AI Chat"])
async def send_chat_message(
    payload: ChatRequest,
    current_user: UserProfile = Depends(get_current_user)
):
    """
    POST /api/chat
    Sends user prompt to SuperDocs AI session including ONLY the authenticated user's isolated documents.
    """
    if not payload.message or not payload.message.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message content cannot be empty."
        )

    assistant_msg = await chat_service.send_message(payload.message.strip(), user=current_user)
    return ChatResponse(
        success=True,
        session_id=chat_service.session_id,
        message=assistant_msg
    )


@router.post("/chat/clear", tags=["AI Chat"])
async def clear_chat_history(current_user: UserProfile = Depends(get_current_user)):
    """
    POST /api/chat/clear
    Resets chat conversation history and generates a fresh SuperDocs session.
    """
    success = chat_service.clear_chat()
    return {
        "success": success,
        "message": "Chat conversation cleared and session reset.",
        "session_id": chat_service.session_id
    }
