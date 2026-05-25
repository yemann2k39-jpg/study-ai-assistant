import os

# ============================================
# Delete PDF & Lock Chat Update
# ============================================

def create_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ Created: {path}")

# ------------------------------------------
# 1. UPDATE VECTOR SERVICE (Add Delete Method)
# ------------------------------------------
create_file("backend/app/services/vector_service.py", """
from langchain_core.embeddings import Embeddings
from langchain_community.vectorstores import Chroma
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
""")

# ------------------------------------------
# 2. UPDATE DOCUMENT SERVICE (Delete Logic)
# ------------------------------------------
create_file("backend/app/services/document_service.py", """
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
    separators=["\\n\\n", "\\n", ". ", " ", ""]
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
""")

# ------------------------------------------
# 3. UPDATE CHAT SERVICE (Respect Locks)
# ------------------------------------------
create_file("backend/app/services/chat_service.py", """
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

    context = "\\n\\n---\\n\\n".join(relevant_chunks)
    prompt = f\"\"\"
    You are a helpful AI study assistant. Answer the student's question based ONLY on the provided study material context.
    Rules:
    1. If the answer is in the context, answer clearly.
    2. If NOT in the context, say "I don't have enough information in the documents to answer that." Do NOT guess.
    
    Context:
    {context}
    
    Question: {question}
    Answer:
    \"\"\"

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
    response = supabase_admin.table("chat_messages").select("*").eq("session_id", session_id).order("created_at", desc=False).execute()
    return response.data
""")

# ------------------------------------------
# 4. UPDATE API ROUTES (Add Delete Endpoint)
# ------------------------------------------
create_file("backend/app/api/routes/documents.py", """
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.services import document_service, auth_service
from app.schemas.document import DocumentResponse

router = APIRouter()
security = HTTPBearer()

async def get_current_user_id(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    user = await auth_service.get_current_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return user.id

@router.post("/upload", response_model=DocumentResponse)
async def upload_document(file: UploadFile = File(...), user_id: str = Depends(get_current_user_id)):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    contents = await file.read()
    result = await document_service.process_document(user_id, file.filename, contents)
    return DocumentResponse(**result)

@router.get("/")
async def list_documents(user_id: str = Depends(get_current_user_id)):
    result = await document_service.get_user_documents(user_id)
    return {"documents": result}

@router.delete("/{document_id}")
async def delete_document(document_id: str, user_id: str = Depends(get_current_user_id)):
    try:
        await document_service.delete_document(user_id, document_id)
        return {"status": "deleted"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
""")

# ------------------------------------------
# 5. UPDATE MOBILE APP - Home Screen (Delete Button)
# ------------------------------------------
create_file("mobile/src/screens/Home/HomeScreen.tsx", """
import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, FlatList, TouchableOpacity, Linking, Alert } from 'react-native';
import { lightColors } from '../../theme';
import apiClient from '../../services/api';
import { useAuth } from '../../hooks/useAuth';

export default function HomeScreen() {
  const [documents, setDocuments] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const { logout } = useAuth();

  useEffect(() => {
    fetchDocuments();
  }, []);

  const fetchDocuments = async () => {
    try {
      const response = await apiClient.get('/api/documents/');
      setDocuments(response.data.documents || []);
    } catch (error) {
      console.error('Failed to fetch documents', error);
    } finally {
      setLoading(false);
    }
  };

  const openPdf = async (fileUrl: string) => {
    if (!fileUrl) {
      Alert.alert('Preview Unavailable', 'This file is still processing or has no URL.');
      return;
    }
    try {
      await Linking.openURL(fileUrl);
    } catch (error) {
      Alert.alert('Error', 'Could not open the PDF.');
    }
  };

  const deleteDocument = (id: string, filename: string) => {
    Alert.alert(
      "Delete PDF",
      `Deleting "${filename}" will also lock any chat sessions that use it. Are you sure?`,
      [
        { text: "Cancel", style: "cancel" },
        { text: "Delete", style: "destructive", onPress: async () => {
          await apiClient.delete(`/api/documents/${id}`);
          fetchDocuments();
        }}
      ]
    );
  };

  const renderItem = ({ item }: { item: any }) => (
    <View style={styles.docCard}>
      <TouchableOpacity onPress={() => openPdf(item.file_url)} disabled={item.status !== 'ready'} style={styles.docContent}>
        <Text style={styles.docTitle}>{item.filename}</Text>
        <View style={styles.docMeta}>
          <Text style={[styles.docStatus, { color: item.status === 'ready' ? lightColors.success : lightColors.warning }]}>
            {item.status.toUpperCase()}
          </Text>
          {item.status === 'ready' && <Text style={styles.viewPdf}>View PDF 👁️</Text>}
        </View>
      </TouchableOpacity>
      
      <TouchableOpacity style={styles.deleteDocButton} onPress={() => deleteDocument(item.id, item.filename)}>
        <Text style={styles.deleteDocText}>🗑️</Text>
      </TouchableOpacity>
    </View>
  );

  return (
    <View style={styles.container}>
      <TouchableOpacity style={styles.logoutButton} onPress={logout}>
        <Text style={styles.logoutText}>Logout</Text>
      </TouchableOpacity>
      
      {documents.length === 0 ? (
        <View style={styles.emptyState}>
          <Text style={styles.emptyTitle}>No Documents Yet</Text>
          <Text style={styles.emptySubtitle}>Go to the Upload tab to add a PDF!</Text>
        </View>
      ) : (
        <FlatList
          data={documents}
          keyExtractor={(item) => item.id}
          renderItem={renderItem}
          contentContainerStyle={{ padding: 16 }}
          onRefresh={fetchDocuments}
          refreshing={loading}
        />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: lightColors.backgroundSecondary },
  logoutButton: { alignSelf: 'flex-end', padding: 16 },
  logoutText: { color: lightColors.error, fontWeight: '600' },
  emptyState: { flex: 1, justifyContent: 'center', alignItems: 'center' },
  emptyTitle: { fontSize: 20, fontWeight: 'bold', color: lightColors.textPrimary, marginBottom: 8 },
  emptySubtitle: { fontSize: 14, color: lightColors.textSecondary },
  docCard: {
    flexDirection: 'row',
    backgroundColor: lightColors.background,
    borderRadius: 12,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: lightColors.borderLight,
  },
  docContent: {
    flex: 1,
    padding: 16,
  },
  docTitle: { fontSize: 18, fontWeight: '600', color: lightColors.textPrimary, marginBottom: 8 },
  docMeta: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  docStatus: { fontSize: 12, fontWeight: '600' },
  viewPdf: { fontSize: 12, color: lightColors.primary, fontWeight: '600' },
  deleteDocButton: { padding: 16, justifyContent: 'center', alignItems: 'center', borderLeftWidth: 1, borderColor: lightColors.borderLight },
  deleteDocText: { fontSize: 18, color: lightColors.error },
});
""")

# ------------------------------------------
# 6. UPDATE MOBILE APP - Chat List (Show Lock Icon)
# ------------------------------------------
create_file("mobile/src/screens/Chat/ChatListScreen.tsx", """
import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, FlatList, TouchableOpacity, Alert } from 'react-native';
import { lightColors } from '../../theme';
import apiClient from '../../services/api';
import { useNavigation } from '@react-navigation/native';

export default function ChatListScreen() {
  const [sessions, setSessions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const navigation = useNavigation<any>();

  useEffect(() => {
    const unsubscribe = navigation.addListener('focus', () => {
      fetchSessions();
    });
    return unsubscribe;
  }, [navigation]);

  const fetchSessions = async () => {
    try {
      const response = await apiClient.get('/api/chat/sessions');
      setSessions(response.data || []);
    } catch (error) {
      console.error('Failed to fetch sessions', error);
    } finally {
      setLoading(false);
    }
  };

  const openChat = (session: any) => {
    navigation.navigate('ChatDetail', { 
      sessionId: session.id, 
      sessionTitle: session.title,
      isLocked: session.is_locked || false
    });
  };

  const deleteSession = (id: string) => {
    Alert.alert(
      "Delete Chat",
      "Are you sure you want to delete this chat and its history?",
      [
        { text: "Cancel", style: "cancel" },
        { text: "Delete", style: "destructive", onPress: async () => {
          await apiClient.delete(`/api/chat/sessions/${id}`);
          fetchSessions();
        }}
      ]
    );
  };

  return (
    <View style={styles.container}>
      <TouchableOpacity style={styles.newChatButton} onPress={() => navigation.navigate('NewChat')}>
        <Text style={styles.newChatButtonText}>+ New Chat</Text>
      </TouchableOpacity>

      {sessions.length === 0 ? (
        <View style={styles.emptyState}>
          <Text style={styles.emptyTitle}>No Chats Yet</Text>
          <Text style={styles.emptySubtitle}>Start a new chat to ask questions about your PDFs!</Text>
        </View>
      ) : (
        <FlatList
          data={sessions}
          keyExtractor={(item) => item.id}
          renderItem={({ item }) => (
            <TouchableOpacity style={styles.sessionCard} onPress={() => openChat(item)}>
              <View style={styles.sessionInfo}>
                <Text style={styles.sessionTitle}>
                  {item.is_locked ? "🔒 " : ""}{item.title}
                </Text>
                <Text style={styles.sessionMeta}>
                  {item.is_locked ? "PDF deleted - Read only" : `${item.document_ids.length} PDF(s) linked`}
                </Text>
              </View>
              <TouchableOpacity style={styles.deleteButton} onPress={() => deleteSession(item.id)}>
                <Text style={styles.deleteButtonText}>🗑️</Text>
              </TouchableOpacity>
            </TouchableOpacity>
          )}
          contentContainerStyle={{ padding: 16 }}
          onRefresh={fetchSessions}
          refreshing={loading}
        />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: lightColors.background },
  newChatButton: { backgroundColor: lightColors.primary, margin: 16, height: 50, borderRadius: 12, justifyContent: 'center', alignItems: 'center' },
  newChatButtonText: { color: '#FFF', fontSize: 16, fontWeight: '600' },
  emptyState: { flex: 1, justifyContent: 'center', alignItems: 'center' },
  emptyTitle: { fontSize: 20, fontWeight: 'bold', color: lightColors.textPrimary, marginBottom: 8 },
  emptySubtitle: { fontSize: 14, color: lightColors.textSecondary },
  sessionCard: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', backgroundColor: lightColors.backgroundSecondary, padding: 16, borderRadius: 12, marginBottom: 12 },
  sessionInfo: { flex: 1 },
  sessionTitle: { fontSize: 16, fontWeight: '600', color: lightColors.textPrimary, marginBottom: 4 },
  sessionMeta: { fontSize: 12, color: lightColors.textSecondary },
  deleteButton: { padding: 8 },
  deleteButtonText: { fontSize: 18 },
});
""")

# ------------------------------------------
# 7. UPDATE MOBILE APP - Chat Detail (Lock Logic)
# ------------------------------------------
create_file("mobile/src/screens/Chat/ChatDetailScreen.tsx", """
import React, { useState, useEffect, useRef } from 'react';
import { View, Text, StyleSheet, FlatList, TextInput, TouchableOpacity, KeyboardAvoidingView, Platform, ActivityIndicator } from 'react-native';
import { lightColors } from '../../theme';
import { MessageRole } from '../../types';
import apiClient from '../../services/api';
import { useRoute } from '@react-navigation/native';

export default function ChatDetailScreen() {
  const route = useRoute<any>();
  const { sessionId, sessionTitle, isLocked } = route.params || {};

  const [inputText, setInputText] = useState('');
  const [messages, setMessages] = useState<any[]>([]);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [sending, setSending] = useState(false);
  const flatListRef = useRef<FlatList>(null);

  useEffect(() => {
    if (sessionId) fetchHistory();
  }, [sessionId]);

  const fetchHistory = async () => {
    try {
      const response = await apiClient.get(`/api/chat/history/${sessionId}`);
      setMessages(response.data || []);
    } catch (error) {
      console.error('Failed to load history', error);
    } finally {
      setLoadingHistory(false);
    }
  };

  const handleSend = async () => {
    if (!inputText.trim() || !sessionId) return;

    const userMessage = { id: Date.now().toString(), role: MessageRole.USER, content: inputText };
    setMessages(prev => [...prev, userMessage]);
    setInputText('');
    setSending(true);

    try {
      const response = await apiClient.post('/api/chat/send', {
        session_id: sessionId,
        question: userMessage.content,
      });

      const aiMessage = { 
        id: (Date.now() + 1).toString(), 
        role: MessageRole.ASSISTANT, 
        content: response.data.answer 
      };
      setMessages(prev => [...prev, aiMessage]);
    } catch (err) {
      setMessages(prev => [...prev, { id: (Date.now() + 1).toString(), role: MessageRole.ASSISTANT, content: 'Error getting response.' }]);
    } finally {
      setSending(false);
    }
  };

  if (loadingHistory) {
    return <View style={styles.loadingContainer}><ActivityIndicator size="large" color={lightColors.primary} /></View>;
  }

  return (
    <KeyboardAvoidingView style={styles.container} behavior={Platform.OS === 'ios' ? 'padding' : 'height'} keyboardVerticalOffset={90}>
      
      {isLocked && (
        <View style={styles.lockedBanner}>
          <Text style={styles.lockedText}>🔒 This chat is locked because a source PDF was deleted</Text>
        </View>
      )}

      <FlatList
        ref={flatListRef}
        data={messages}
        keyExtractor={(item) => item.id}
        renderItem={({ item }) => (
          <View style={[styles.messageBubble, item.role === MessageRole.USER ? styles.userBubble : styles.assistantBubble]}>
            <Text style={[styles.messageText, item.role === MessageRole.USER ? styles.userText : styles.assistantText]}>
              {item.content}
            </Text>
          </View>
        )}
        contentContainerStyle={styles.messageList}
        onContentSizeChange={() => flatListRef.current?.scrollToEnd()}
        onLayout={() => flatListRef.current?.scrollToEnd()}
      />

      <View style={styles.inputContainer}>
        <TextInput
          style={styles.input}
          placeholder={isLocked ? "Chat is locked..." : "Ask about your PDFs..."}
          placeholderTextColor={lightColors.textTertiary}
          value={inputText}
          onChangeText={setInputText}
          editable={!sending && !isLocked}
          multiline
        />
        <TouchableOpacity 
          style={[styles.sendButton, (sending || isLocked) && styles.disabledButton]} 
          onPress={handleSend} 
          disabled={sending || isLocked}
        >
          <Text style={styles.sendButtonText}>↑</Text>
        </TouchableOpacity>
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: lightColors.background },
  loadingContainer: { flex: 1, justifyContent: 'center', alignItems: 'center', backgroundColor: lightColors.background },
  lockedBanner: { backgroundColor: lightColors.warning + '20', padding: 12, alignItems: 'center' },
  lockedText: { color: lightColors.warning, fontWeight: '600', fontSize: 14 },
  messageList: { padding: 16 },
  messageBubble: { maxWidth: '80%', padding: 12, borderRadius: 16, marginBottom: 12 },
  userBubble: { alignSelf: 'flex-end', backgroundColor: lightColors.userBubble, borderBottomRightRadius: 4 },
  assistantBubble: { alignSelf: 'flex-start', backgroundColor: lightColors.assistantBubble, borderBottomLeftRadius: 4 },
  messageText: { fontSize: 16, lineHeight: 22 },
  userText: { color: lightColors.userBubbleText },
  assistantText: { color: lightColors.assistantBubbleText },
  inputContainer: { flexDirection: 'row', padding: 12, borderTopWidth: 1, borderTopColor: lightColors.borderLight, backgroundColor: lightColors.background, alignItems: 'center' },
  input: { flex: 1, backgroundColor: lightColors.inputBackground, borderRadius: 20, paddingHorizontal: 16, paddingVertical: 10, fontSize: 16, maxHeight: 100, color: lightColors.textPrimary },
  sendButton: { marginLeft: 8, width: 40, height: 40, borderRadius: 20, backgroundColor: lightColors.primary, justifyContent: 'center', alignItems: 'center' },
  disabledButton: { backgroundColor: lightColors.textTertiary },
  sendButtonText: { color: '#FFFFFF', fontSize: 20, fontWeight: 'bold' },
});
""")

print("\n🚀 Delete PDF & Lock Chat Update Complete!")