import os

def create_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ Created: {path}")

# 1. Update Config to look for Google API Key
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
    
    # Google Gemini
    GOOGLE_API_KEY: str = ""
    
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

@lru_cache()
def get_settings() -> Settings:
    return Settings()
""")

# 2. Update Vector Service to use LangChain + Google Embeddings + ChromaDB
create_file("backend/app/services/vector_service.py", """
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import Chroma
from app.core.config import get_settings
import logging

logger = logging.getLogger(__name__)
settings = get_settings()

# ------------------------------------------
# Initialize Embeddings & Vector Store
# ------------------------------------------
# WHY GoogleGenerativeAIEmbeddings? It uses Gemini's embedding models 
# which are free and highly performant.
embeddings = GoogleGenerativeAIEmbeddings(
    model="models/embedding-001", # Google's free embedding model
    google_api_key=settings.GOOGLE_API_KEY
)

# LangChain's Chroma wrapper handles the low-level ChromaDB client for us!
vector_db = Chroma(
    collection_name=settings.CHROMA_COLLECTION_NAME,
    persist_directory=settings.CHROMA_PERSIST_DIR,
    embedding_function=embeddings
)

def add_document_chunks(doc_id: str, chunks: list[str]):
    \"\"\"
    Adds text chunks to the ChromaDB vector store using LangChain.
    \"\"\"
    # Create metadata for filtering later
    metadatas = [{"doc_id": doc_id, "chunk_index": i} for i in range(len(chunks))]
    
    # LangChain automatically embeds the chunks and saves them to ChromaDB
    vector_db.add_texts(
        texts=chunks,
        metadatas=metadatas
    )
    vector_db.persist() # Ensure it saves to disk
    
    logger.info(f"Added {len(chunks)} chunks for document {doc_id} to ChromaDB")

def query_similar_chunks(query_text: str, doc_id: str, n_results: int = 4):
    \"\"\"
    Searches ChromaDB for the most similar text chunks to the user's question.
    \"\"\"
    results = vector_db.similarity_search_with_score(
        query=query_text,
        k=n_results,
        filter={"doc_id": doc_id} # Only search within the specific document
    )
    
    # Extract just the document content, ignoring the similarity scores for now
    # results format: [(Document(page_content="...", metadata={...}), score)]
    relevant_chunks = [doc.page_content for doc, score in results]
    
    return relevant_chunks
""")

print("\n✅ Gemini Pivot Complete! Restart your backend server.")