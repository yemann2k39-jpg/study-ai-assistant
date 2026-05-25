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
    doc_id = str(uuid.uuid4())
    
    supabase_admin.table("documents").insert({
        "id": doc_id,
        "user_id": user_id,
        "filename": file_name,
        "status": "uploading"
    }).execute()

    upload_dir = "uploads"
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, f"{doc_id}_{file_name}")
    
    with open(file_path, "wb") as f:
        f.write(file_content)

    try:
        supabase_admin.table("documents").update({"status": "processing"}).eq("id", doc_id).execute()

        storage_path = f"{user_id}/{doc_id}_{file_name}"
        with open(file_path, "rb") as f:
            supabase_admin.storage.from_("pdfs").upload(file=f, path=storage_path, file_options={"content-type": "application/pdf"})
        
        file_url = supabase_admin.storage.from_("pdfs").get_public_url(storage_path)

        raw_text = await pdf_service.extract_text_from_pdf(file_path)
        if not raw_text.strip():
            raise Exception("No text could be extracted from the PDF.")
            
        chunks = text_splitter.split_text(raw_text)
        await asyncio.to_thread(vector_service.add_document_chunks, doc_id, chunks)
        
        supabase_admin.table("documents").update({
            "status": "ready",
            "page_count": len(chunks) // 3,
            "file_url": file_url
        }).eq("id", doc_id).execute()
        
        os.remove(file_path)
        
        return {
            "id": doc_id,
            "filename": file_name,
            "status": DocumentStatus.READY,
            "page_count": len(chunks) // 3,
            "file_url": file_url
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

async def delete_document(user_id: str, document_id: str):
    # 1. Get document details
    doc_res = supabase_admin.table("documents").select("filename").eq("id", document_id).eq("user_id", user_id).execute()
    if not doc_res.data:
        raise Exception("Document not found")
    
    filename = doc_res.data[0]["filename"]
    storage_path = f"{user_id}/{document_id}_{filename}"
    
    # 2. Find all chat sessions linked to this document and LOCK them
    session_docs_res = supabase_admin.table("session_documents").select("session_id").eq("document_id", document_id).execute()
    session_ids = [sd["session_id"] for sd in session_docs_res.data]
    
    if session_ids:
        # Lock all sessions that included this PDF
        supabase_admin.table("chat_sessions").update({"is_locked": True}).in_("id", session_ids).execute()
    
    # 3. Delete PDF from Supabase Storage
    try:
        supabase_admin.storage.from_("pdfs").remove([storage_path])
    except Exception as e:
        logger.error(f"Failed to delete file from storage: {e}")
        
    # 4. Delete embeddings from ChromaDB
    await asyncio.to_thread(vector_service.delete_document_chunks, document_id)
    
    # 5. Delete document from Database (Cascade will handle session_documents links)
    supabase_admin.table("documents").delete().eq("id", document_id).execute()
    
    return True

async def get_user_documents(user_id: str):
    response = supabase_admin.table("documents").select("*").eq("user_id", user_id).order("created_at", desc=True).execute()
    return response.data