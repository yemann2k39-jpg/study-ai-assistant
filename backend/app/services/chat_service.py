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
    context = "\n\n---\n\n".join(relevant_chunks)
    
    prompt = f"""
    You are a helpful AI study assistant. Answer the student's question based ONLY on the provided study material context.
    
    Rules:
    1. If the answer is in the context, answer clearly.
    2. If NOT in the context, say "I don't have enough information in the document to answer that." Do NOT guess.
    3. Do not make up information.
    
    Context:
    {context}
    
    Question: {question}
    
    Answer:
    """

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