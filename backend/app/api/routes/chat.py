from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from app.repositories import get_repository_container
from app.repositories.interfaces import IRepositoryContainer
from app.services.chat_service import ChatService
from app.schemas.chat_schema import (
    ChatMessageRequest,
    ChatMessageResponse,
    ChatSessionHistory,
)

router = APIRouter()


@router.post("/chat", response_model=ChatMessageResponse)
async def chat_with_assistant(
    request: ChatMessageRequest,
    repo: IRepositoryContainer = Depends(get_repository_container)
):
    """
    Conversational Problem-Finder & Dataset Analysis Chatbot.
    Answers questions grounded in live datasets, incidents, alerts, and deterministic risk/root-cause engines.
    """
    service = ChatService(repo)
    return await service.handle_message(request)


@router.get("/chat/prompts", response_model=List[str])
async def get_chat_prompts(
    dataset_id: Optional[str] = Query(None),
    incident_id: Optional[str] = Query(None),
    repo: IRepositoryContainer = Depends(get_repository_container)
):
    """Get contextual starter prompts for the Problem-Finder Chatbot."""
    service = ChatService(repo)
    return await service.get_suggested_prompts(dataset_id=dataset_id, incident_id=incident_id)


@router.get("/chat/sessions/{session_id}", response_model=ChatSessionHistory)
async def get_chat_session(
    session_id: str,
    repo: IRepositoryContainer = Depends(get_repository_container)
):
    """Retrieve message history for a chat session."""
    service = ChatService(repo)
    session = await service.get_session(session_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chat session '{session_id}' not found.",
        )
    return session


@router.delete("/chat/sessions/{session_id}", response_model=Dict[str, Any])
async def delete_chat_session(
    session_id: str,
    repo: IRepositoryContainer = Depends(get_repository_container)
):
    """Clear a chat session."""
    service = ChatService(repo)
    deleted = await service.clear_session(session_id)
    return {"deleted": deleted, "session_id": session_id}
