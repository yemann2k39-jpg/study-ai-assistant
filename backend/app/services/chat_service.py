from google import genai
from app.core.config import get_settings
from app.services import vector_service
from app.core.supabase import supabase_admin
import logging

logger = logging.getLogger(__name__)
settings = get_settings()
gemini_client = genai.Client(api_key=settings.GOOGLE_API_KEY)

async def create_chat_session(user_id: str, title: str, document_ids: list[str]):
    session_res = supabase_admin.table("chat_sessions").insert({
        "user_id": user_id,
        "title": title
    }).execute()
    session_id = session_res.data[0]["id"]
    
    session_docs = [{"session_id": session_id, "document_id": doc_id} for doc_id in document_ids]
    supabase_admin.table("session_documents").insert(session_docs).execute()
    
    return session_res.data[0]

async def get_user_sessions(user_id: str):
    sessions_res = supabase_admin.table("chat_sessions").select("*").eq("user_id", user_id).order("created_at", desc=True).execute()
    
    for session in sessions_res.data:
        docs_res = supabase_admin.table("session_documents").select("document_id").eq("session_id", session["id"]).execute()
        session["document_ids"] = [doc["document_id"] for doc in docs_res.data]
        
    return sessions_res.data

async def delete_chat_session(user_id: str, session_id: str):
    supabase_admin.table("chat_sessions").delete().eq("id", session_id).eq("user_id", user_id).execute()
    return True

async def get_chat_answer(user_id: str, session_id: str, question: str):
    # CHECK IF SESSION IS LOCKED
    session_res = supabase_admin.table("chat_sessions").select("is_locked").eq("id", session_id).execute()
    if session_res.data and session_res.data[0]["is_locked"]:
        return {"answer": "This chat is locked because a source PDF was deleted. You can still read the history, but cannot ask new questions.", "sources": []}

    # Save User Message
    supabase_admin.table("chat_messages").insert({
        "session_id": session_id,
        "user_id": user_id,
        "role": "user",
        "content": question
    }).execute()

    # Get Document IDs
    docs_res = supabase_admin.table("session_documents").select("document_id").eq("session_id", session_id).execute()
    doc_ids = [doc["document_id"] for doc in docs_res.data]

    if not doc_ids:
        return {"answer": "No documents found in this chat session.", "sources": []}

    relevant_chunks = vector_service.query_similar_chunks(query_text=question, doc_ids=doc_ids)
    
    if not relevant_chunks:
        answer = "I couldn't find relevant information in the uploaded documents."
        supabase_admin.table("chat_messages").insert({"session_id": session_id, "user_id": user_id, "role": "assistant", "content": answer}).execute()
        return {"answer": answer, "sources": []}

    context = "\n\n---\n\n".join(relevant_chunks)
    prompt = f"""
    You are a helpful AI study assistant. Answer the student's question based ONLY on the provided study material context.
    Rules:
    1. If the answer is in the context, answer clearly.
    2. If NOT in the context, say "I don't have enough information in the documents to answer that." Do NOT guess.
    
    Context:
    {context}
    
    Question: {question}
    Answer:
    """

    try:
        response = gemini_client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
        answer = response.text
    except Exception as e:
        logger.error(f"Error generating response: {e}")
        answer = "Sorry, I encountered an error generating a response."

    supabase_admin.table("chat_messages").insert({"session_id": session_id, "user_id": user_id, "role": "assistant", "content": answer}).execute()

    sources = [chunk[:100] + "..." for chunk in relevant_chunks[:2]]
    return {"answer": answer, "sources": sources}

async def get_chat_history(session_id: str):
    # Fetch messages
    messages_res = supabase_admin.table("chat_messages").select("*").eq("session_id", session_id).order("created_at", desc=False).execute()
    
    # Fetch session lock status
    session_res = supabase_admin.table("chat_sessions").select("is_locked").eq("id", session_id).execute()
    is_locked = session_res.data[0]["is_locked"] if session_res.data else False
    
    return {
        "messages": messages_res.data,
        "is_locked": is_locked
    }