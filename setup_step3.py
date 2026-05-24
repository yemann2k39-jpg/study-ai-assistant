import os

# ============================================
# AI Study Assistant - Step 3 Auto-Generator
# ============================================

def create_file(path, content):
    """Creates a file with the given content, making directories as needed."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ Created: {path}")

# ------------------------------------------
# 1. CORE CONFIGURATION
# ------------------------------------------
create_file("backend/app/core/config.py", """
from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    # App
    APP_NAME: str = "AI Study Assistant"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # OpenAI
    OPENAI_API_KEY: str = ""
    
    # Supabase
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""
    SUPABASE_SERVICE_KEY: str = ""
    
    # ChromaDB
    CHROMA_PERSIST_DIR: str = "./chroma_data"
    CHROMA_COLLECTION_NAME: str = "study_documents"
    
    # CORS
    FRONTEND_URL: str = "http://localhost:8081"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

# WHY lru_cache? This creates the Settings object only once.
# Subsequent calls return the cached object, saving resources.
@lru_cache()
def get_settings() -> Settings:
    return Settings()
""")

# ------------------------------------------
# 2. PYDANTIC SCHEMAS (Data Validation)
# ------------------------------------------
create_file("backend/app/schemas/auth.py", """
from pydantic import BaseModel, EmailStr

# ------------------------------------------
# Request Schemas
# ------------------------------------------
class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    confirm_password: str

# ------------------------------------------
# Response Schemas
# ------------------------------------------
class UserResponse(BaseModel):
    id: str
    email: str

class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
""")

create_file("backend/app/schemas/document.py", """
from pydantic import BaseModel
from enum import Enum

class DocumentStatus(str, Enum):
    UPLOADING = "uploading"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"

class DocumentResponse(BaseModel):
    id: str
    filename: str
    status: DocumentStatus
    page_count: int
""")

create_file("backend/app/schemas/chat.py", """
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
""")

# ------------------------------------------
# 3. SERVICES (Business Logic - Mocked for now)
# ------------------------------------------
create_file("backend/app/services/auth_service.py", """
import uuid

# MOCK SERVICE: In Step 6, this will talk to Supabase.
async def register_user(email: str, password: str):
    # Simulate checking if user exists & creating one
    mock_user_id = str(uuid.uuid4())
    mock_token = f"mock-jwt-token-{mock_user_id}"
    
    return {
        "access_token": mock_token,
        "user": {
            "id": mock_user_id,
            "email": email
        }
    }

async def login_user(email: str, password: str):
    # Simulate verifying password & returning token
    mock_user_id = str(uuid.uuid4())
    mock_token = f"mock-jwt-token-{mock_user_id}"
    
    return {
        "access_token": mock_token,
        "user": {
            "id": mock_user_id,
            "email": email
        }
    }

async def get_current_user(token: str):
    # Simulate decoding token
    if "mock-jwt-token" in token:
        return {"id": "mock-user-id", "email": "user@example.com"}
    return None
""")

create_file("backend/app/services/document_service.py", """
import uuid
import os
from app.schemas.document import DocumentStatus

# MOCK SERVICE: In Step 4, this will save to disk, parse PDFs, and use ChromaDB.
async def process_document(file_name: str, file_content: bytes):
    # 1. Generate unique ID for the document
    doc_id = str(uuid.uuid4())
    
    # 2. Save file to disk temporarily
    upload_dir = "uploads"
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, f"{doc_id}_{file_name}")
    
    with open(file_path, "wb") as f:
        f.write(file_content)
        
    # 3. Return mock metadata
    return {
        "id": doc_id,
        "filename": file_name,
        "status": DocumentStatus.PROCESSING,
        "page_count": 0  # Will be updated in Step 4
    }

async def get_user_documents(user_id: str):
    # Return empty list for now
    return []
""")

create_file("backend/app/services/chat_service.py", """
import uuid

# MOCK SERVICE: In Step 5, this will use RAG (ChromaDB + OpenAI).
async def get_chat_answer(document_id: str, question: str):
    # Simulate AI processing time & response
    mock_answer = f"This is a mock answer to your question: '{question}'. In Step 5, this will use RAG!"
    
    return {
        "answer": mock_answer,
        "sources": ["page 1", "page 3"]
    }

async def get_chat_history(document_id: str):
    # Return empty history for now
    return []
""")

# ------------------------------------------
# 4. API ROUTES
# ------------------------------------------
create_file("backend/app/api/routes/auth.py", """
from fastapi import APIRouter, HTTPException, Depends
from app.schemas.auth import LoginRequest, RegisterRequest, AuthResponse, UserResponse
from app.services import auth_service

router = APIRouter()

@router.post("/register", response_model=AuthResponse)
async def register(request: RegisterRequest):
    if request.password != request.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match")
    
    result = await auth_service.register_user(request.email, request.password)
    return AuthResponse(**result)

@router.post("/login", response_model=AuthResponse)
async def login(request: LoginRequest):
    result = await auth_service.login_user(request.email, request.password)
    return AuthResponse(**result)

@router.get("/me", response_model=UserResponse)
async def get_me(token: str = "missing"):
    # In a real app, we'd extract the token from the Authorization header
    user = await auth_service.get_current_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return UserResponse(**user)
""")

create_file("backend/app/api/routes/documents.py", """
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from app.services import document_service
from app.schemas.document import DocumentResponse

router = APIRouter()

@router.post("/upload", response_model=DocumentResponse)
async def upload_document(file: UploadFile = File(...)):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    contents = await file.read()
    result = await document_service.process_document(file.filename, contents)
    return DocumentResponse(**result)

@router.get("/")
async def list_documents():
    # In Step 6, this will fetch from Supabase for the logged-in user
    result = await document_service.get_user_documents("mock-user-id")
    return {"documents": result}
""")

create_file("backend/app/api/routes/chat.py", """
from fastapi import APIRouter, HTTPException
from app.schemas.chat import ChatRequest, ChatResponse, ChatMessageResponse
from app.services import chat_service
from typing import List

router = APIRouter()

@router.post("/send", response_model=ChatResponse)
async def send_chat_message(request: ChatRequest):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")
        
    result = await chat_service.get_chat_answer(request.document_id, request.question)
    return ChatResponse(**result)

@router.get("/history/{document_id}", response_model=List[ChatMessageResponse])
async def get_history(document_id: str):
    result = await chat_service.get_chat_history(document_id)
    return result
""")

# ------------------------------------------
# 5. UPDATE MAIN.PY (Register Routers)
# ------------------------------------------
create_file("backend/app/main.py", """
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os

from app.api.routes import auth, documents, chat
from app.core.config import get_settings

# Load environment variables from .env file
load_dotenv()

settings = get_settings()

# ------------------------------------------
# Create FastAPI application instance
# ------------------------------------------
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Backend API for AI Study Assistant — RAG-powered study companion",
)

# ------------------------------------------
# Configure CORS
# ------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL,
        "http://localhost:19006",
        "http://localhost:19000",
        "http://127.0.0.1:8081",
        "http://127.0.0.1:19006",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ------------------------------------------
# Health check endpoint
# ------------------------------------------
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }

# ------------------------------------------
# Register Routers
# ------------------------------------------
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(documents.router, prefix="/api/documents", tags=["Documents"])
app.include_router(chat.router, prefix="/api/chat", tags=["Chat"])
""")

print("\n🚀 Step 3 Backend Foundation Generation Complete!")
print("➡️ Next: Activate venv and start the server to test!")