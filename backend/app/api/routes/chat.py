from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.schemas.chat import ChatRequest, ChatResponse, ChatMessageResponse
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

@router.post("/send", response_model=ChatResponse)
async def send_chat_message(request: ChatRequest, user_id: str = Depends(get_current_user_id)):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")
        
    result = await chat_service.get_chat_answer(user_id, request.document_id, request.question)
    return ChatResponse(**result)

@router.get("/history/{document_id}", response_model=List[ChatMessageResponse])
async def get_history(document_id: str, user_id: str = Depends(get_current_user_id)):
    result = await chat_service.get_chat_history(document_id)
    return result