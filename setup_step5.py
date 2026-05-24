import os

# ============================================
# AI Study Assistant - Step 5 Auto-Generator
# ============================================

def create_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ Created: {path}")

# ------------------------------------------
# 1. RAG CHAT SERVICE (The Brain!)
# ------------------------------------------
create_file("backend/app/services/chat_service.py", """
from google import genai
from app.core.config import get_settings
from app.services import vector_service
import logging

logger = logging.getLogger(__name__)
settings = get_settings()

# Initialize Gemini Client for Chat (using your free Gemini Flash model)
gemini_client = genai.Client(api_key=settings.GOOGLE_API_KEY)

async def get_chat_answer(document_id: str, question: str):
    # ------------------------------------------
    # STEP 1: RETRIEVE relevant chunks from ChromaDB
    # ------------------------------------------
    relevant_chunks = vector_service.query_similar_chunks(
        query_text=question, 
        doc_id=document_id
    )
    
    if not relevant_chunks:
        return {
            "answer": "I couldn't find any relevant information in the uploaded document to answer your question. Please try rephrasing or ask something related to the document.",
            "sources": []
        }

    # ------------------------------------------
    # STEP 2: BUILD the Context and Prompt
    # ------------------------------------------
    # Join the chunks into a single block of text
    context = "\\n\\n---\\n\\n".join(relevant_chunks)
    
    # CRITICAL: Prompt Engineering to prevent hallucinations
    prompt = f\"\"\"
    You are a helpful AI study assistant. Your job is to answer the student's question based ONLY on the provided study material context.
    
    Rules:
    1. If the answer is in the context, answer it clearly and concisely.
    2. If the answer is NOT in the context, say "I don't have enough information in the document to answer that." Do NOT guess or use outside knowledge.
    3. Do not make up information.
    
    Context from study material:
    {context}
    
    Student's Question: {question}
    
    Answer:
    \"\"\"

    # ------------------------------------------
    # STEP 3: GENERATE answer using Gemini Flash
    # ------------------------------------------
    try:
        response = gemini_client.models.generate_content(
            model="gemini-1.5-flash", # Fast, free, and highly capable
            contents=prompt
        )
        
        answer = response.text
        
        # ------------------------------------------
        # STEP 4: RETURN answer and source references
        # ------------------------------------------
        # We'll return the first 2 chunks as "sources" so the user can verify
        sources = [chunk[:200] + "..." for chunk in relevant_chunks[:2]]
        
        return {
            "answer": answer,
            "sources": sources
        }
        
    except Exception as e:
        logger.error(f"Error generating response from Gemini: {e}")
        return {
            "answer": "Sorry, I encountered an error while generating a response.",
            "sources": []
        }

async def get_chat_history(document_id: str):
    # Will implement Supabase history in Step 6
    return []
""")

print("\n🚀 Step 5 RAG Chat System Generation Complete!")
print("➡️ Next: Restart your server and test it in Swagger!")