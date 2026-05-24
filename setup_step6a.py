import os

# ============================================
# AI Study Assistant - Step 6A Auto-Generator
# ============================================

def create_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ Created: {path}")

# 1. Supabase Client Setup
create_file("backend/app/core/supabase.py", """
from supabase import create_client, Client
from app.core.config import get_settings

settings = get_settings()

# Standard client (respects RLS - used for user-specific actions)
supabase: Client = create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)

# Admin client (bypasses RLS - used for backend processing)
supabase_admin: Client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_KEY)
""")

# 2. Auth Service (Real Supabase Auth)
create_file("backend/app/services/auth_service.py", """
from app.core.supabase import supabase
from fastapi import HTTPException

async def register_user(email: str, password: str):
    try:
        response = supabase.auth.sign_up({
            "email": email,
            "password": password
        })
        
        if response.user is None:
            raise HTTPException(status_code=400, detail="Registration failed")
            
        return {
            "access_token": response.session.access_token,
            "user": {
                "id": response.user.id,
                "email": response.user.email
            }
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

async def login_user(email: str, password: str):
    try:
        response = supabase.auth.sign_in_password({
            "email": email, 
            "password": password
        })
        
        if response.user is None:
            raise HTTPException(status_code=401, detail="Invalid credentials")
            
        return {
            "access_token": response.session.access_token,
            "user": {
                "id": response.user.id,
                "email": response.user.email
            }
        }
    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid email or password")

async def get_current_user(token: str):
    try:
        response = supabase.auth.get_user(token)
        return response.user
    except Exception:
        return None
""")

# 3. Document Service (Real Supabase DB)
create_file("backend/app/services/document_service.py", """
import uuid
import os
import asyncio
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.schemas.document import DocumentStatus
from app.services import pdf_service, vector_service
from app.core.supabase import supabase_admin
import logging

logger = logging.getLogger(__name__)

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200,
    length_function=len,
    separators=["\\n\\n", "\\n", ". ", " ", ""]
)

async def process_document(user_id: str, file_name: str, file_content: bytes):
    # 1. Generate unique ID
    doc_id = str(uuid.uuid4())
    
    # 2. Create initial record in Supabase (Status: Uploading)
    supabase_admin.table("documents").insert({
        "id": doc_id,
        "user_id": user_id,
        "filename": file_name,
        "status": "uploading"
    }).execute()

    # 3. Save temporarily for PDF parsing
    upload_dir = "uploads"
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, f"{doc_id}_{file_name}")
    
    with open(file_path, "wb") as f:
        f.write(file_content)

    try:
        # 4. Update status to processing
        supabase_admin.table("documents").update({"status": "processing"}).eq("id", doc_id).execute()

        # 5. Extract text
        raw_text = await pdf_service.extract_text_from_pdf(file_path)
        
        if not raw_text.strip():
            raise Exception("No text could be extracted from the PDF.")
            
        # 6. Chunk text
        chunks = text_splitter.split_text(raw_text)
        
        # 7. Store embeddings
        await asyncio.to_thread(vector_service.add_document_chunks, doc_id, chunks)
        
        # 8. Update status to ready & clean up file
        supabase_admin.table("documents").update({
            "status": "ready",
            "page_count": len(chunks) // 3
        }).eq("id", doc_id).execute()
        
        os.remove(file_path)
        
        return {
            "id": doc_id,
            "filename": file_name,
            "status": DocumentStatus.READY,
            "page_count": len(chunks) // 3
        }
        
    except Exception as e:
        logger.error(f"Failed to process document {doc_id}: {e}")
        supabase_admin.table("documents").update({"status": "failed"}).eq("id", doc_id).execute()
        if os.path.exists(file_path):
            os.remove(file_path)
        return {
            "id": doc_id,
            "filename": file_name,
            "status": DocumentStatus.FAILED,
            "page_count": 0
        }

async def get_user_documents(user_id: str):
    response = supabase_admin.table("documents").select("*").eq("user_id", user_id).order("created_at", desc=True).execute()
    return response.data
""")

# 4. Chat Service (Real Supabase DB + RAG)
create_file("backend/app/services/chat_service.py", """
from google import genai
from app.core.config import get_settings
from app.services import vector_service
from app.core.supabase import supabase_admin
import logging

logger = logging.getLogger(__name__)
settings = get_settings()

gemini_client = genai.Client(api_key=settings.GOOGLE_API_KEY)

async def get_chat_answer(user_id: str, document_id: str, question: str):
    # 1. Save User Message to Supabase
    supabase_admin.table("chat_messages").insert({
        "document_id": document_id,
        "user_id": user_id,
        "role": "user",
        "content": question
    }).execute()

    # 2. Retrieve relevant chunks from ChromaDB
    relevant_chunks = vector_service.query_similar_chunks(
        query_text=question, 
        doc_id=document_id
    )
    
    if not relevant_chunks:
        answer = "I couldn't find any relevant information in the uploaded document to answer your question."
        # Save AI response
        supabase_admin.table("chat_messages").insert({
            "document_id": document_id,
            "user_id": user_id,
            "role": "assistant",
            "content": answer
        }).execute()
        return {"answer": answer, "sources": []}

    # 3. Build Prompt
    context = "\\n\\n---\\n\\n".join(relevant_chunks)
    
    prompt = f\"\"\"
    You are a helpful AI study assistant. Answer the student's question based ONLY on the provided study material context.
    
    Rules:
    1. If the answer is in the context, answer clearly.
    2. If NOT in the context, say "I don't have enough information in the document to answer that." Do NOT guess.
    3. Do not make up information.
    
    Context:
    {context}
    
    Question: {question}
    
    Answer:
    \"\"\"

    # 4. Generate answer using Gemini
    try:
        response = gemini_client.models.generate_content(
            model="gemini-2.5-flash", 
            contents=prompt
        )
        answer = response.text
    except Exception as e:
        logger.error(f"Error generating response: {e}")
        answer = "Sorry, I encountered an error generating a response."

    # 5. Save AI Message to Supabase
    supabase_admin.table("chat_messages").insert({
        "document_id": document_id,
        "user_id": user_id,
        "role": "assistant",
        "content": answer
    }).execute()

    sources = [chunk[:200] + "..." for chunk in relevant_chunks[:2]]
    return {"answer": answer, "sources": sources}

async def get_chat_history(document_id: str):
    response = supabase_admin.table("chat_messages").select("*").eq("document_id", document_id).order("created_at", desc=False).execute()
    return response.data
""")

# 5. Update API Routes to pass user_id (Security!)
create_file("backend/app/api/routes/documents.py", """
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from app.services import document_service, auth_service
from app.schemas.document import DocumentResponse

router = APIRouter()

# Dependency to get the current user from the Authorization header
async def get_current_user_id(authorization: str = None):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = authorization.split(" ")[1]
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
from app.schemas.chat import ChatRequest, ChatResponse, ChatMessageResponse
from app.services import chat_service, auth_service
from typing import List

router = APIRouter()

async def get_current_user_id(authorization: str = None):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = authorization.split(" ")[1]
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

print("\n🚀 Step 6A Backend Integration Complete! Restart your server.")