from langchain_core.embeddings import Embeddings
from langchain_chroma import Chroma
from app.core.config import get_settings
from google import genai
from typing import List
import chromadb
import logging

logger = logging.getLogger(__name__)
settings = get_settings()

class GeminiEmbeddings(Embeddings):
    def __init__(self, model_name: str):
        self.client = genai.Client(api_key=settings.GOOGLE_API_KEY)
        self.model_name = model_name

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        result = self.client.models.embed_content(model=self.model_name, contents=texts)
        return [embedding.values for embedding in result.embeddings]

    def embed_query(self, text: str) -> List[float]:
        result = self.client.models.embed_content(model=self.model_name, contents=[text])
        return result.embeddings[0].values

embeddings = GeminiEmbeddings(model_name="gemini-embedding-2")

vector_db = Chroma(
    collection_name=settings.CHROMA_COLLECTION_NAME,
    persist_directory=settings.CHROMA_PERSIST_DIR,
    embedding_function=embeddings,
    client_settings=chromadb.config.Settings(anonymized_telemetry=False)
)

def add_document_chunks(doc_id: str, chunks: list[str]):
    metadatas = [{"doc_id": doc_id, "chunk_index": i} for i in range(len(chunks))]
    vector_db.add_texts(texts=chunks, metadatas=metadatas)
    logger.info(f"Added {len(chunks)} chunks for document {doc_id} to ChromaDB")

def delete_document_chunks(doc_id: str):
    # LangChain Chroma wrapper uses _collection to access native ChromaDB deletes
    vector_db._collection.delete(where={"doc_id": doc_id})
    logger.info(f"Deleted chunks for document {doc_id} from ChromaDB")

def query_similar_chunks(query_text: str, doc_ids: list[str], n_results: int = 5):
    results = vector_db.similarity_search_with_score(
        query=query_text,
        k=n_results,
        filter={"doc_id": {"$in": doc_ids}}
    )
    relevant_chunks = [doc.page_content for doc, score in results]
    return relevant_chunks