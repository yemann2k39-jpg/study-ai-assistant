import os

def create_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ Created: {path}")

create_file("backend/app/services/vector_service.py", """
from langchain_core.embeddings import Embeddings
from langchain_community.vectorstores import Chroma
from app.core.config import get_settings
from google import genai
from typing import List
import logging
import os

logger = logging.getLogger(__name__)
settings = get_settings()

# ------------------------------------------
# Custom Google Gemini Embeddings Wrapper
# ------------------------------------------
# We wrap your exact code in a class that LangChain understands.
class GeminiEmbeddings(Embeddings):
    def __init__(self, model_name: str):
        # It automatically reads the GOOGLE_API_KEY from your .env file
        self.client = genai.Client()
        self.model_name = model_name

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        # LangChain calls this for chunks
        result = self.client.models.embed_content(
            model=self.model_name,
            contents=texts
        )
        # Extract the embedding vectors from the response
        return [embedding.values for embedding in result.embeddings]

    def embed_query(self, text: str) -> List[float]:
        # LangChain calls this for the user's question
        result = self.client.models.embed_content(
            model=self.model_name,
            contents=[text]
        )
        return result.embeddings[0].values

# ------------------------------------------
# Initialize Embeddings & Vector Store
# ------------------------------------------
embeddings = GeminiEmbeddings(model_name="gemini-embedding-2")

vector_db = Chroma(
    collection_name=settings.CHROMA_COLLECTION_NAME,
    persist_directory=settings.CHROMA_PERSIST_DIR,
    embedding_function=embeddings
)

def add_document_chunks(doc_id: str, chunks: list[str]):
    metadatas = [{"doc_id": doc_id, "chunk_index": i} for i in range(len(chunks))]
    
    vector_db.add_texts(
        texts=chunks,
        metadatas=metadatas
    )
    vector_db.persist()
    
    logger.info(f"Added {len(chunks)} chunks for document {doc_id} to ChromaDB")

def query_similar_chunks(query_text: str, doc_id: str, n_results: int = 4):
    results = vector_db.similarity_search_with_score(
        query=query_text,
        k=n_results,
        filter={"doc_id": doc_id}
    )
    
    relevant_chunks = [doc.page_content for doc, score in results]
    
    return relevant_chunks
""")

print("\n✅ Custom Gemini Embeddings Wrapper created! Restart your server.")