from pydantic import BaseModel
from typing import List, Optional
from enum import Enum

class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"

class CreateSessionRequest(BaseModel):
    title: str
    document_ids: List[str]

class ChatRequest(BaseModel):
    session_id: str
    question: str

class ChatMessageResponse(BaseModel):
    id: str
    role: MessageRole
    content: str

class ChatResponse(BaseModel):
    answer: str
    sources: List[str] = []

class SessionResponse(BaseModel):
    id: str
    title: str
    created_at: str
    document_ids: List[str] = []
    is_locked: Optional[bool] = False

# NEW: Schema for the updated history response
class ChatHistoryResponse(BaseModel):
    messages: List[ChatMessageResponse]
    is_locked: bool