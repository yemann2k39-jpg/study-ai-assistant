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
    separators=["\n\n", "\n", ". ", " ", ""]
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