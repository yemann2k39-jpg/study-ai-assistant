from pydantic import BaseModel
from typing import List
from enum import Enum

class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"

class ChatRequest(BaseModel):
    document_id: str
    question: str

class ChatMessageResponse(BaseModel):
    id: str
    role: MessageRole
    content: str

class ChatResponse(BaseModel):
    answer: str
    sources: List[str] = []