import os

# ============================================
# Professional Chat Sessions Update
# ============================================

def create_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ Created: {path}")

# ------------------------------------------
# 1. UPDATE SCHEMAS
# ------------------------------------------
create_file("backend/app/schemas/chat.py", """
from pydantic import BaseModel
from typing import List, Optional
from enum import Enum

class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"

class CreateSessionRequest(BaseModel):
    title: str
    document_ids: List[str]

class ChatRequest(BaseModel):
    session_id: str
    question: str

class ChatMessageResponse(BaseModel):
    id: str
    role: MessageRole
    content: str

class ChatResponse(BaseModel):
    answer: str
    sources: List[str] = []

class SessionResponse(BaseModel):
    id: str
    title: str
    created_at: str
    document_ids: List[str] = []
""")

# ------------------------------------------
# 2. UPDATE VECTOR SERVICE (Multi-PDF Support)
# ------------------------------------------
create_file("backend/app/services/vector_service.py", """
from langchain_community.embeddings import FastEmbedEmbeddings
from langchain_community.vectorstores import Chroma
from app.core.config import get_settings
import chromadb
import logging

logger = logging.getLogger(__name__)
settings = get_settings()

class GeminiEmbeddings:
    # Keeping your working Gemini setup here
    from google import genai
    from app.core.config import get_settings
    settings = get_settings()
    client = genai.Client(api_key=settings.GOOGLE_API_KEY)
    
    def embed_documents(self, texts):
        result = self.client.models.embed_content(
            model="gemini-embedding-2", contents=texts
        )
        return [e.values for e in result.embeddings]

    def embed_query(self, text):
        result = self.client.models.embed_content(
            model="gemini-embedding-2", contents=[text]
        )
        return result.embeddings[0].values

embeddings = GeminiEmbeddings()

chroma_client = chromadb.PersistentClient(
    path=settings.CHROMA_PERSIST_DIR,
    settings=chromadb.config.Settings(anonymized_telemetry=False)
)

vector_db = Chroma(
    collection_name=settings.CHROMA_COLLECTION_NAME,
    client=chroma_client,
    embedding_function=embeddings
)

def add_document_chunks(doc_id: str, chunks: list[str]):
    metadatas = [{"doc_id": doc_id, "chunk_index": i} for i in range(len(chunks))]
    vector_db.add_texts(texts=chunks, metadatas=metadatas)
    vector_db.persist()
    logger.info(f"Added {len(chunks)} chunks for document {doc_id} to ChromaDB")

# UPDATED: Now accepts a list of doc_ids for Multi-PDF RAG!
def query_similar_chunks(query_text: str, doc_ids: list[str], n_results: int = 5):
    # ChromaDB $in operator allows searching across multiple documents at once
    results = vector_db.similarity_search_with_score(
        query=query_text,
        k=n_results,
        where={"doc_id": {"$in": doc_ids}}
    )
    relevant_chunks = [doc.page_content for doc, score in results]
    return relevant_chunks
""")

# ------------------------------------------
# 3. UPDATE CHAT SERVICE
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
    # 1. Create the session
    session_res = supabase_admin.table("chat_sessions").insert({
        "user_id": user_id,
        "title": title
    }).execute()
    session_id = session_res.data[0]["id"]
    
    # 2. Link documents to the session
    session_docs = [{"session_id": session_id, "document_id": doc_id} for doc_id in document_ids]
    supabase_admin.table("session_documents").insert(session_docs).execute()
    
    return session_res.data[0]

async def get_user_sessions(user_id: str):
    sessions_res = supabase_admin.table("chat_sessions").select("*").eq("user_id", user_id).order("created_at", desc=True).execute()
    
    # Fetch document IDs for each session
    for session in sessions_res.data:
        docs_res = supabase_admin.table("session_documents").select("document_id").eq("session_id", session["id"]).execute()
        session["document_ids"] = [doc["document_id"] for doc in docs_res.data]
        
    return sessions_res.data

async def delete_chat_session(user_id: str, session_id: str):
    # Cascading deletes in Supabase will handle session_documents and chat_messages
    supabase_admin.table("chat_sessions").delete().eq("id", session_id).eq("user_id", user_id).execute()
    return True

async def get_chat_answer(user_id: str, session_id: str, question: str):
    # 1. Save User Message
    supabase_admin.table("chat_messages").insert({
        "session_id": session_id,
        "user_id": user_id,
        "role": "user",
        "content": question
    }).execute()

    # 2. Get Document IDs for this session
    docs_res = supabase_admin.table("session_documents").select("document_id").eq("session_id", session_id).execute()
    doc_ids = [doc["document_id"] for doc in docs_res.data]

    if not doc_ids:
        return {"answer": "No documents found in this chat session.", "sources": []}

    # 3. Retrieve relevant chunks from ChromaDB (Now supports multiple PDFs!)
    relevant_chunks = vector_service.query_similar_chunks(
        query_text=question, 
        doc_ids=doc_ids
    )
    
    if not relevant_chunks:
        answer = "I couldn't find relevant information in the uploaded documents."
        supabase_admin.table("chat_messages").insert({"session_id": session_id, "user_id": user_id, "role": "assistant", "content": answer}).execute()
        return {"answer": answer, "sources": []}

    # 4. Build Prompt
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

    # 5. Generate answer
    try:
        response = gemini_client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
        answer = response.text
    except Exception as e:
        logger.error(f"Error generating response: {e}")
        answer = "Sorry, I encountered an error generating a response."

    # 6. Save AI Message
    supabase_admin.table("chat_messages").insert({"session_id": session_id, "user_id": user_id, "role": "assistant", "content": answer}).execute()

    sources = [chunk[:100] + "..." for chunk in relevant_chunks[:2]]
    return {"answer": answer, "sources": sources}

async def get_chat_history(session_id: str):
    response = supabase_admin.table("chat_messages").select("*").eq("session_id", session_id).order("created_at", desc=False).execute()
    return response.data
""")

# ------------------------------------------
# 4. UPDATE API ROUTES
# ------------------------------------------
create_file("backend/app/api/routes/chat.py", """
from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.schemas.chat import ChatRequest, ChatResponse, ChatMessageResponse, CreateSessionRequest, SessionResponse
from app.services import chat_service, auth_service
from typing import List

router = APIRouter()
security = HTTPBearer()

async def get_current_user_id(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    user = await auth_service.get_current_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return user.id

@router.post("/sessions", response_model=SessionResponse)
async def create_session(request: CreateSessionRequest, user_id: str = Depends(get_current_user_id)):
    result = await chat_service.create_chat_session(user_id, request.title, request.document_ids)
    return result

@router.get("/sessions", response_model=List[SessionResponse])
async def list_sessions(user_id: str = Depends(get_current_user_id)):
    result = await chat_service.get_user_sessions(user_id)
    return result

@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str, user_id: str = Depends(get_current_user_id)):
    await chat_service.delete_chat_session(user_id, session_id)
    return {"status": "deleted"}

@router.post("/send", response_model=ChatResponse)
async def send_chat_message(request: ChatRequest, user_id: str = Depends(get_current_user_id)):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    result = await chat_service.get_chat_answer(user_id, request.session_id, request.question)
    return ChatResponse(**result)

@router.get("/history/{session_id}", response_model=List[ChatMessageResponse])
async def get_history(session_id: str, user_id: str = Depends(get_current_user_id)):
    result = await chat_service.get_chat_history(session_id)
    return result
""")

# ------------------------------------------
# 5. MOBILE APP - Chat List Tab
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
      sessionTitle: session.title 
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
      <TouchableOpacity 
        style={styles.newChatButton} 
        onPress={() => navigation.navigate('NewChat')}
      >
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
                <Text style={styles.sessionTitle}>{item.title}</Text>
                <Text style={styles.sessionMeta}>{item.document_ids.length} PDF(s) linked</Text>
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
  newChatButton: {
    backgroundColor: lightColors.primary,
    margin: 16,
    height: 50,
    borderRadius: 12,
    justifyContent: 'center',
    alignItems: 'center',
  },
  newChatButtonText: { color: '#FFF', fontSize: 16, fontWeight: '600' },
  emptyState: { flex: 1, justifyContent: 'center', alignItems: 'center' },
  emptyTitle: { fontSize: 20, fontWeight: 'bold', color: lightColors.textPrimary, marginBottom: 8 },
  emptySubtitle: { fontSize: 14, color: lightColors.textSecondary },
  sessionCard: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    backgroundColor: lightColors.backgroundSecondary,
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
  },
  sessionInfo: { flex: 1 },
  sessionTitle: { fontSize: 16, fontWeight: '600', color: lightColors.textPrimary, marginBottom: 4 },
  sessionMeta: { fontSize: 12, color: lightColors.textSecondary },
  deleteButton: { padding: 8 },
  deleteButtonText: { fontSize: 18 },
});
""")

# ------------------------------------------
# 6. MOBILE APP - New Chat Modal
# ------------------------------------------
create_file("mobile/src/screens/Chat/NewChatScreen.tsx", """
import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, FlatList, TouchableOpacity, Alert } from 'react-native';
import { lightColors } from '../../theme';
import apiClient from '../../services/api';
import { useNavigation } from '@react-navigation/native';

export default function NewChatScreen() {
  const [documents, setDocuments] = useState<any[]>([]);
  const [selectedDocs, setSelectedDocs] = useState<string[]>([]);
  const navigation = useNavigation<any>();

  useEffect(() => {
    fetchDocuments();
  }, []);

  const fetchDocuments = async () => {
    try {
      const response = await apiClient.get('/api/documents/');
      // Only show documents that are ready
      const readyDocs = (response.data.documents || []).filter((d: any) => d.status === 'ready');
      setDocuments(readyDocs);
    } catch (error) {
      console.error('Failed to fetch documents', error);
    }
  };

  const toggleSelectDoc = (id: string) => {
    setSelectedDocs(prev => 
      prev.includes(id) ? prev.filter(docId => docId !== id) : [...prev, id]
    );
  };

  const startChat = async () => {
    if (selectedDocs.length === 0) {
      Alert.alert('Select PDF', 'Please select at least one PDF to start chatting.');
      return;
    }

    try {
      // Create the session
      const title = documents.find(d => d.id === selectedDocs[0])?.filename || 'New Chat';
      const response = await apiClient.post('/api/chat/sessions', {
        title: title,
        document_ids: selectedDocs
      });

      // Navigate directly to the new chat
      navigation.replace('ChatDetail', {
        sessionId: response.data.id,
        sessionTitle: response.data.title
      });
    } catch (error) {
      Alert.alert('Error', 'Failed to create chat session.');
    }
  };

  return (
    <View style={styles.container}>
      <Text style={styles.instructions}>Select one or more PDFs to include in this chat:</Text>

      <FlatList
        data={documents}
        keyExtractor={(item) => item.id}
        renderItem={({ item }) => (
          <TouchableOpacity 
            style={[styles.docCard, selectedDocs.includes(item.id) && styles.docCardSelected]} 
            onPress={() => toggleSelectDoc(item.id)}
          >
            <Text style={styles.docTitle}>{item.filename}</Text>
            {selectedDocs.includes(item.id) && <Text style={styles.checkmark}>✓</Text>}
          </TouchableOpacity>
        )}
      />

      <TouchableOpacity 
        style={[styles.startButton, selectedDocs.length === 0 && styles.disabledButton]} 
        onPress={startChat}
        disabled={selectedDocs.length === 0}
      >
        <Text style={styles.startButtonText}>Start Chat ({selectedDocs.length} PDFs)</Text>
      </TouchableOpacity>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: lightColors.background, padding: 16 },
  instructions: { fontSize: 16, color: lightColors.textSecondary, marginBottom: 16 },
  docCard: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    backgroundColor: lightColors.backgroundSecondary,
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
    borderWidth: 2,
    borderColor: 'transparent',
  },
  docCardSelected: {
    borderColor: lightColors.primary,
    backgroundColor: lightColors.primary + '10',
  },
  docTitle: { fontSize: 16, fontWeight: '500', color: lightColors.textPrimary, flex: 1 },
  checkmark: { fontSize: 20, color: lightColors.primary, fontWeight: 'bold' },
  startButton: {
    backgroundColor: lightColors.primary,
    height: 50,
    borderRadius: 12,
    justifyContent: 'center',
    alignItems: 'center',
    marginTop: 16,
  },
  disabledButton: { backgroundColor: lightColors.textTertiary },
  startButtonText: { color: '#FFF', fontSize: 16, fontWeight: '600' },
});
""")

# ------------------------------------------
# 7. MOBILE APP - Chat Detail (Updated)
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
  const { sessionId, sessionTitle } = route.params || {};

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
          placeholder="Ask about your PDFs..."
          placeholderTextColor={lightColors.textTertiary}
          value={inputText}
          onChangeText={setInputText}
          editable={!sending}
          multiline
        />
        <TouchableOpacity style={[styles.sendButton, sending && styles.disabledButton]} onPress={handleSend} disabled={sending}>
          <Text style={styles.sendButtonText}>↑</Text>
        </TouchableOpacity>
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: lightColors.background },
  loadingContainer: { flex: 1, justifyContent: 'center', alignItems: 'center', backgroundColor: lightColors.background },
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

# ------------------------------------------
# 8. UPDATE NAVIGATION
# ------------------------------------------
create_file("mobile/src/navigation/AppNavigator.tsx", """
import React from 'react';
import { NavigationContainer } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { lightColors } from '../theme';
import { useAuth } from '../hooks/useAuth';

import LoginScreen from '../screens/Auth/LoginScreen';
import RegisterScreen from '../screens/Auth/RegisterScreen';
import HomeScreen from '../screens/Home/HomeScreen';
import UploadScreen from '../screens/Upload/UploadScreen';
import ChatListScreen from '../screens/Chat/ChatListScreen';
import ChatDetailScreen from '../screens/Chat/ChatDetailScreen';
import NewChatScreen from '../screens/Chat/NewChatScreen';

export type AuthStackParamList = {
  Login: undefined;
  Register: undefined;
};

export type ChatStackParamList = {
  ChatList: undefined;
  ChatDetail: { sessionId: string; sessionTitle: string };
  NewChat: undefined;
};

export type MainTabParamList = {
  Home: undefined;
  Upload: undefined;
  ChatStack: undefined;
};

const AuthStack = createNativeStackNavigator<AuthStackParamList>();
const MainTab = createBottomTabNavigator<MainTabParamList>();
const ChatStack = createNativeStackNavigator<ChatStackParamList>();

function ChatNavigator() {
  return (
    <ChatStack.Navigator screenOptions={{ headerShown: false }}>
      <ChatStack.Screen name="ChatList" component={ChatListScreen} />
      <ChatStack.Screen name="ChatDetail" component={ChatDetailScreen} options={({ route }) => ({ headerShown: true, headerTitle: (route.params as any)?.sessionTitle || 'Chat' })} />
      <ChatStack.Screen name="NewChat" component={NewChatScreen} options={{ headerShown: true, headerTitle: 'New Chat' }} />
    </ChatStack.Navigator>
  );
}

function AuthNavigator() {
  return (
    <AuthStack.Navigator screenOptions={{ headerShown: false }}>
      <AuthStack.Screen name="Login" component={LoginScreen} />
      <AuthStack.Screen name="Register" component={RegisterScreen} />
    </AuthStack.Navigator>
  );
}

function MainNavigator() {
  return (
    <MainTab.Navigator
      screenOptions={{
        headerShown: true,
        tabBarActiveTintColor: lightColors.primary,
        tabBarInactiveTintColor: lightColors.textSecondary,
        tabBarStyle: { paddingBottom: 5, height: 60 },
        headerTitleStyle: { fontWeight: 'bold' },
      }}
    >
      <MainTab.Screen name="Home" component={HomeScreen} options={{ tabBarLabel: 'Documents', headerTitle: 'My PDFs' }} />
      <MainTab.Screen name="Upload" component={UploadScreen} options={{ tabBarLabel: 'Upload', headerTitle: 'Upload PDF' }} />
      <MainTab.Screen name="ChatStack" component={ChatNavigator} options={{ tabBarLabel: 'Chats', headerShown: false }} />
    </MainTab.Navigator>
  );
}

export default function AppNavigator() {
  const { user, isLoading } = useAuth();
  if (isLoading) return null;
  return (
    <NavigationContainer>
      {user ? <MainNavigator /> : <AuthNavigator />}
    </NavigationContainer>
  );
}
""")

print("\n🚀 Professional Chat Sessions Update Complete!")