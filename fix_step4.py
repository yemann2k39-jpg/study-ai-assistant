import os

def create_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ Fixed: {path}")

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
chroma_client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)

openai_ef = embedding_functions.OpenAIEmbeddingFunction(
    api_key=settings.OPENAI_API_KEY,
    model_name="text-embedding-3-small"
)

def get_or_create_collection():
    return chroma_client.get_or_create_collection(
        name=settings.CHROMA_COLLECTION_NAME,
        embedding_function=openai_ef
    )

# REMOVED 'async' - ChromaDB operations are synchronous
def add_document_chunks(doc_id: str, chunks: list[str]):
    collection = get_or_create_collection()
    chunk_ids = [f"{doc_id}_chunk_{i}" for i in range(len(chunks))]
    
    collection.add(
        documents=chunks,
        ids=chunk_ids,
        metadatas=[{"doc_id": doc_id, "chunk_index": i} for i in range(len(chunks))]
    )
    
    logger.info(f"Added {len(chunks)} chunks for document {doc_id} to ChromaDB")

# REMOVED 'async' - ChromaDB operations are synchronous
def query_similar_chunks(query_text: str, doc_id: str, n_results: int = 4):
    collection = get_or_create_collection()
    
    results = collection.query(
        query_texts=[query_text],
        n_results=n_results,
        where={"doc_id": doc_id}
    )
    
    return results
""")

print("\n✅ Vector Service Fixed! Restart your backend server.")