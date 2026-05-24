import os

def create_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ Created: {path}")

create_file("backend/app/main.py", """
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os

from app.api.routes import auth, documents, chat
from app.core.config import get_settings

load_dotenv()

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Backend API for AI Study Assistant — RAG-powered study companion",
    # THIS IS THE FIX: Tells Swagger UI to show the Authorize button for Bearer tokens
    swagger_ui_parameters={"persistAuthorization": True}
)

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

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }

app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(documents.router, prefix="/api/documents", tags=["Documents"])
app.include_router(chat.router, prefix="/api/chat", tags=["Chat"])
""")

# Also need to update the routes to use FastAPI's security to make the lock icon appear
create_file("backend/app/api/routes/documents.py", """
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.services import document_service, auth_service
from app.schemas.document import DocumentResponse

router = APIRouter()
security = HTTPBearer()

async def get_current_user_id(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    user = await auth_service.get_current_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return user.id

@router.post("/upload", response_model=DocumentResponse)
async def upload_document(file: UploadFile = File(...), user_id: str = Depends(get_current_user_id)):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    contents = await file.read()
    result = await document_service.process_document(user_id, file.filename, contents)
    return DocumentResponse(**result)

@router.get("/")
async def list_documents(user_id: str = Depends(get_current_user_id)):
    result = await document_service.get_user_documents(user_id)
    return {"documents": result}
""")

create_file("backend/app/api/routes/chat.py", """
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
""")

print("\n✅ Swagger UI Authorize button enabled! Restart your server.")