from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.schemas.chat import ChatRequest, ChatResponse, ChatMessageResponse, CreateSessionRequest, SessionResponse, ChatHistoryResponse
from app.services import chat_service, auth_service
from typing import List

router = APIRouter()
security = HTTPBearer()

async def get_current_user_id(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    user = await auth_service.get_current_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return user.id

@router.post("/sessions", response_model=SessionResponse)
async def create_session(request: CreateSessionRequest, user_id: str = Depends(get_current_user_id)):
    result = await chat_service.create_chat_session(user_id, request.title, request.document_ids)
    return result

@router.get("/sessions", response_model=List[SessionResponse])
async def list_sessions(user_id: str = Depends(get_current_user_id)):
    result = await chat_service.get_user_sessions(user_id)
    return result

@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str, user_id: str = Depends(get_current_user_id)):
    await chat_service.delete_chat_session(user_id, session_id)
    return {"status": "deleted"}

@router.post("/send", response_model=ChatResponse)
async def send_chat_message(request: ChatRequest, user_id: str = Depends(get_current_user_id)):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    result = await chat_service.get_chat_answer(user_id, request.session_id, request.question)
    return ChatResponse(**result)

@router.get("/history/{session_id}", response_model=ChatHistoryResponse)
async def get_history(session_id: str, user_id: str = Depends(get_current_user_id)):
    result = await chat_service.get_chat_history(session_id)
    return result