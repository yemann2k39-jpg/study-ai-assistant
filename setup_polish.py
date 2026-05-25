import os

# ============================================
# UI Polish & PDF Preview Update (FIXED)
# ============================================

def create_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ Created: {path}")

# ------------------------------------------
# 1. UPDATE DOCUMENT SERVICE (Save to Supabase Storage)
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

        # Upload PDF to Supabase Storage for Preview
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

async def get_user_documents(user_id: str):
    response = supabase_admin.table("documents").select("*").eq("user_id", user_id).order("created_at", desc=True).execute()
    return response.data
""")

# ------------------------------------------
# 2. UPDATE INPUT COMPONENT (Show/Hide Password)
# ------------------------------------------
create_file("mobile/src/components/common/Input.tsx", """
import React, { useState } from 'react';
import { View, Text, TextInput, StyleSheet, TouchableOpacity } from 'react-native';
import { lightColors } from '../../theme';

interface InputProps {
  label: string;
  value: string;
  onChangeText: (text: string) => void;
  placeholder?: string;
  secureTextEntry?: boolean;
  error?: string;
  autoCapitalize?: 'none' | 'sentences' | 'words' | 'characters';
  keyboardType?: 'default' | 'email-address' | 'numeric' | 'phone-pad';
}

export default function Input({
  label,
  value,
  onChangeText,
  placeholder,
  secureTextEntry,
  error,
  autoCapitalize = 'none',
  keyboardType = 'default',
}: InputProps) {
  const [isPasswordVisible, setIsPasswordVisible] = useState(false);

  return (
    <View style={styles.container}>
      <Text style={styles.label}>{label}</Text>
      <View style={styles.inputWrapper}>
        <TextInput
          style={[styles.input, error && styles.inputError]}
          value={value}
          onChangeText={onChangeText}
          placeholder={placeholder}
          placeholderTextColor={lightColors.textTertiary}
          secureTextEntry={secureTextEntry && !isPasswordVisible}
          autoCapitalize={autoCapitalize}
          keyboardType={keyboardType}
        />
        {secureTextEntry && (
          <TouchableOpacity 
            style={styles.eyeButton} 
            onPress={() => setIsPasswordVisible(!isPasswordVisible)}
          >
            <Text style={styles.eyeIcon}>{isPasswordVisible ? "🙈" : "👁️"}</Text>
          </TouchableOpacity>
        )}
      </View>
      {error && <Text style={styles.errorText}>{error}</Text>}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    marginBottom: 16,
  },
  label: {
    fontSize: 14,
    fontWeight: '600',
    color: lightColors.textPrimary,
    marginBottom: 6,
  },
  inputWrapper: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: lightColors.inputBackground,
    borderWidth: 1,
    borderColor: lightColors.inputBorder,
    borderRadius: 10,
  },
  input: {
    flex: 1,
    padding: 14,
    fontSize: 16,
    color: lightColors.textPrimary,
  },
  inputError: {
    borderColor: lightColors.error,
  },
  eyeButton: {
    padding: 14,
    justifyContent: 'center',
    alignItems: 'center',
  },
  eyeIcon: {
    fontSize: 18,
  },
  errorText: {
    color: lightColors.error,
    fontSize: 12,
    marginTop: 4,
  },
});
""")

# ------------------------------------------
# 3. UPDATE HOME SCREEN (PDF Preview, No Chat)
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
      Alert.alert('Error', 'Could not open the PDF. Make sure a PDF viewer is installed.');
    }
  };

  const renderItem = ({ item }: { item: any }) => (
    <TouchableOpacity 
      style={styles.docCard} 
      onPress={() => openPdf(item.file_url)}
      disabled={item.status !== 'ready'}
    >
      <Text style={styles.docTitle}>{item.filename}</Text>
      
      <View style={styles.docMeta}>
        <Text style={[
          styles.docStatus, 
          { color: item.status === 'ready' ? lightColors.success : lightColors.warning }
        ]}>
          {item.status.toUpperCase()}
        </Text>
        {item.status === 'ready' && (
          <Text style={styles.viewPdf}>View PDF 👁️</Text>
        )}
      </View>
    </TouchableOpacity>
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
  container: {
    flex: 1,
    backgroundColor: lightColors.backgroundSecondary,
  },
  logoutButton: {
    alignSelf: 'flex-end',
    padding: 16,
  },
  logoutText: {
    color: lightColors.error,
    fontWeight: '600',
  },
  emptyState: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  emptyTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: lightColors.textPrimary,
    marginBottom: 8,
  },
  emptySubtitle: {
    fontSize: 14,
    color: lightColors.textSecondary,
  },
  docCard: {
    backgroundColor: lightColors.background,
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: lightColors.borderLight,
  },
  docTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: lightColors.textPrimary,
    marginBottom: 8,
  },
  docMeta: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  docStatus: {
    fontSize: 12,
    fontWeight: '600',
  },
  viewPdf: {
    fontSize: 12,
    color: lightColors.primary,
    fontWeight: '600',
  },
});
""")

print("\n🚀 UI Polish & PDF Preview Update Complete!")