import os

# ============================================
# AI Study Assistant - Step 4 Auto-Generator
# ============================================

def create_file(path, content):
    """Creates a file with the given content, making directories as needed."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ Created: {path}")

# ------------------------------------------
# 1. PDF EXTRACTION SERVICE
# ------------------------------------------
create_file("backend/app/services/pdf_service.py", """
import pypdf
import logging

logger = logging.getLogger(__name__)

async def extract_text_from_pdf(file_path: str) -> str:
    \"\"\"
    Reads a PDF file and extracts all text content.
    Uses pypdf which is lightweight and fast.
    \"\"\"
    text = ""
    try:
        with open(file_path, "rb") as f:
            reader = pypdf.PdfReader(f)
            # Loop through all pages and extract text
            for page_num, page in enumerate(reader.pages):
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\\n"
                    
        logger.info(f"Extracted {len(text)} characters from {file_path}")
    except Exception as e:
        logger.error(f"Error extracting text from PDF: {e}")
        raise e
        
    return text
""")

# ------------------------------------------
# 2. VECTOR DATABASE SERVICE (ChromaDB)
# ------------------------------------------
create_file("backend/app/services/vector_service.py", """
import chromadb
from chromadb.utils import embedding_functions
from app.core.config import get_settings
import logging

logger = logging.getLogger(__name__)
settings = get_settings()

# ------------------------------------------
# Initialize ChromaDB Client
# ------------------------------------------
# WHY PersistentClient? It saves the vectors to disk so they 
# survive server restarts. We don't want to re-process PDFs every time.
chroma_client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)

# Initialize OpenAI Embedding Function for Chroma
# This tells ChromaDB how to convert text to vectors
openai_ef = embedding_functions.OpenAIEmbeddingFunction(
    api_key=settings.OPENAI_API_KEY,
    model_name="text-embedding-3-small" # Fast, cheap, and highly accurate
)

def get_or_create_collection():
    \"\"\"Gets the collection if it exists, otherwise creates it.\"\"\"
    return chroma_client.get_or_create_collection(
        name=settings.CHROMA_COLLECTION_NAME,
        embedding_function=openai_ef
    )

async def add_document_chunks(doc_id: str, chunks: list[str]):
    \"\"\"
    Adds text chunks to the ChromaDB vector store.
    \"\"\"
    collection = get_or_create_collection()
    
    # Create unique IDs for each chunk based on doc_id and chunk index
    chunk_ids = [f"{doc_id}_chunk_{i}" for i in range(len(chunks))]
    
    # ChromaDB automatically generates embeddings when we add documents
    collection.add(
        documents=chunks,
        ids=chunk_ids,
        metadatas=[{"doc_id": doc_id, "chunk_index": i} for i in range(len(chunks))]
    )
    
    logger.info(f"Added {len(chunks)} chunks for document {doc_id} to ChromaDB")

async def query_similar_chunks(query_text: str, doc_id: str, n_results: int = 4):
    \"\"\"
    Searches ChromaDB for the most similar text chunks to the user's question.
    \"\"\"
    collection = get_or_create_collection()
    
    results = collection.query(
        query_texts=[query_text],
        n_results=n_results,
        where={"doc_id": doc_id} # Only search within the specific document
    )
    
    return results
""")

# ------------------------------------------
# 3. UPDATE DOCUMENT SERVICE (Integration)
# ------------------------------------------
create_file("backend/app/services/document_service.py", """
import uuid
import os
import asyncio
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.schemas.document import DocumentStatus
from app.services import pdf_service, vector_service
import logging

logger = logging.getLogger(__name__)

# ------------------------------------------
# Chunking Strategy
# ------------------------------------------
# WHY RecursiveCharacterTextSplitter? It tries to split on 
# paragraphs first, then sentences, then words. This keeps 
# semantically related text together, which vastly improves RAG quality.
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,      # Max characters per chunk
    chunk_overlap=200,    # Overlap to prevent losing context between chunks
    length_function=len,
    separators=["\\n\\n", "\\n", ". ", " ", ""] # Order of preference for splitting
)

async def process_document(file_name: str, file_content: bytes):
    # 1. Generate unique ID and save file to disk
    doc_id = str(uuid.uuid4())
    upload_dir = "uploads"
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, f"{doc_id}_{file_name}")
    
    with open(file_path, "wb") as f:
        f.write(file_content)

    try:
        # 2. Extract text from PDF
        raw_text = await pdf_service.extract_text_from_pdf(file_path)
        
        if not raw_text.strip():
            raise Exception("No text could be extracted from the PDF. It might be image-based.")
            
        # 3. Split text into chunks
        chunks = text_splitter.split_text(raw_text)
        logger.info(f"Split document {doc_id} into {len(chunks)} chunks")
        
        # 4. Generate embeddings and store in ChromaDB
        # We run this in a thread because ChromaDB operations are synchronous
        # and could block the async event loop.
        await asyncio.to_thread(vector_service.add_document_chunks, doc_id, chunks)
        
        # 5. Clean up the uploaded file from disk (optional, saves space)
        os.remove(file_path)
        
        return {
            "id": doc_id,
            "filename": file_name,
            "status": DocumentStatus.READY,  # Now ready for chat!
            "page_count": len(chunks) // 3   # Rough estimate
        }
        
    except Exception as e:
        # If processing fails, mark as failed
        logger.error(f"Failed to process document {doc_id}: {e}")
        if os.path.exists(file_path):
            os.remove(file_path)
            
        return {
            "id": doc_id,
            "filename": file_name,
            "status": DocumentStatus.FAILED,
            "page_count": 0
        }

async def get_user_documents(user_id: str):
    # Will implement Supabase fetching in Step 6
    return []
""")

print("\n🚀 Step 4 PDF Processing Generation Complete!")
print("➡️ Next: Restart your backend server and test the upload!")