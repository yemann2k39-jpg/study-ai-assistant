import os

# ============================================
# Chat History & Navigation Update
# ============================================

def create_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ Created: {path}")

# ------------------------------------------
# 1. UPDATE NAVIGATION (Allow passing Document ID)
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
import ChatScreen from '../screens/Chat/ChatScreen';

export type AuthStackParamList = {
  Login: undefined;
  Register: undefined;
};

export type MainTabParamList = {
  Home: undefined;
  Upload: undefined;
  Chat: {
    documentId: string;
    documentName: string;
  };
};

const AuthStack = createNativeStackNavigator<AuthStackParamList>();
const MainTab = createBottomTabNavigator<MainTabParamList>();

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
      <MainTab.Screen 
        name="Home" 
        component={HomeScreen} 
        options={{ tabBarLabel: 'Home', headerTitle: 'My Documents' }}
      />
      <MainTab.Screen 
        name="Upload" 
        component={UploadScreen} 
        options={{ tabBarLabel: 'Upload', headerTitle: 'Upload PDF' }}
      />
      <MainTab.Screen 
        name="Chat" 
        component={ChatScreen} 
        options={({ route }) => ({ 
          tabBarLabel: 'Chat', 
          headerTitle: (route.params as any)?.documentName || 'Study Chat' 
        })}
      />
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

# ------------------------------------------
# 2. UPDATE HOME SCREEN (Clickable Documents)
# ------------------------------------------
create_file("mobile/src/screens/Home/HomeScreen.tsx", """
import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, FlatList, TouchableOpacity } from 'react-native';
import { lightColors } from '../../theme';
import apiClient from '../../services/api';
import { useAuth } from '../../hooks/useAuth';
import { useNavigation } from '@react-navigation/native';

export default function HomeScreen() {
  const [documents, setDocuments] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const { logout } = useAuth();
  const navigation = useNavigation<any>(); // Needed to navigate to Chat tab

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

  const openChat = (item: any) => {
    // Navigate to the Chat tab and pass the document details
    navigation.navigate('Chat', { 
      documentId: item.id, 
      documentName: item.filename 
    });
  };

  const renderItem = ({ item }: { item: any }) => (
    <TouchableOpacity style={styles.docCard} onPress={() => openChat(item)}>
      <Text style={styles.docTitle}>{item.filename}</Text>
      <Text style={styles.docId} selectable={true}>ID: {item.id}</Text>
      
      <View style={styles.docMeta}>
        <Text style={[
          styles.docStatus, 
          { color: item.status === 'ready' ? lightColors.success : lightColors.warning }
        ]}>
          {item.status.toUpperCase()}
        </Text>
        <Text style={styles.docPages}>Tap to Chat 💬</Text>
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
    marginBottom: 4,
  },
  docId: {
    fontSize: 11,
    color: lightColors.textTertiary,
    marginBottom: 8,
  },
  docMeta: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  docStatus: {
    fontSize: 12,
    fontWeight: '600',
  },
  docPages: {
    fontSize: 12,
    color: lightColors.primary,
    fontWeight: '600',
  },
});
""")

# ------------------------------------------
# 3. UPDATE CHAT SCREEN (Auto-Load History)
# ------------------------------------------
create_file("mobile/src/screens/Chat/ChatScreen.tsx", """
import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, FlatList, TextInput, TouchableOpacity, KeyboardAvoidingView, Platform, ActivityIndicator } from 'react-native';
import { lightColors } from '../../theme';
import { MessageRole } from '../../types';
import apiClient from '../../services/api';
import { useRoute } from '@react-navigation/native';

export default function ChatScreen() {
  const route = useRoute<any>();
  const { documentId, documentName } = route.params || {};

  const [inputText, setInputText] = useState('');
  const [messages, setMessages] = useState<any[]>([]);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [sending, setSending] = useState(false);

  // Fetch chat history from Supabase when the screen loads
  useEffect(() => {
    if (documentId) {
      fetchHistory();
    } else {
      setMessages([
        { id: '1', role: MessageRole.ASSISTANT, content: 'Please select a document from the Home tab to start chatting.' }
      ]);
      setLoadingHistory(false);
    }
  }, [documentId]);

  const fetchHistory = async () => {
    try {
      const response = await apiClient.get(`/api/chat/history/${documentId}`);
      const dbMessages = response.data.map((msg: any) => ({
        id: msg.id,
        role: msg.role,
        content: msg.content
      }));
      setMessages(dbMessages);
    } catch (error) {
      console.error('Failed to load history', error);
      setMessages([
        { id: '1', role: MessageRole.ASSISTANT, content: 'Could not load chat history. Try again.' }
      ]);
    } finally {
      setLoadingHistory(false);
    }
  };

  const handleSend = async () => {
    if (!inputText.trim() || !documentId) return;

    const userMessage = { id: Date.now().toString(), role: MessageRole.USER, content: inputText };
    setMessages(prev => [...prev, userMessage]);
    setInputText('');
    setSending(true);

    try {
      const response = await apiClient.post('/api/chat/send', {
        document_id: documentId,
        question: userMessage.content,
      });

      const aiMessage = { 
        id: (Date.now() + 1).toString(), 
        role: MessageRole.ASSISTANT, 
        content: response.data.answer 
      };
      setMessages(prev => [...prev, aiMessage]);
    } catch (err) {
      const aiMessage = { 
        id: (Date.now() + 1).toString(), 
        role: MessageRole.ASSISTANT, 
        content: 'Error getting response. Please try again.' 
      };
      setMessages(prev => [...prev, aiMessage]);
    } finally {
      setSending(false);
    }
  };

  if (loadingHistory) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color={lightColors.primary} />
        <Text style={styles.loadingText}>Loading chat history...</Text>
      </View>
    );
  }

  return (
    <KeyboardAvoidingView 
      style={styles.container} 
      behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
      keyboardVerticalOffset={90}
    >
      <FlatList
        data={messages}
        keyExtractor={(item) => item.id}
        renderItem={({ item }) => (
          <View style={[
            styles.messageBubble, 
            item.role === MessageRole.USER ? styles.userBubble : styles.assistantBubble
          ]}>
            <Text style={[
              styles.messageText,
              item.role === MessageRole.USER ? styles.userText : styles.assistantText
            ]}>
              {item.content}
            </Text>
          </View>
        )}
        contentContainerStyle={styles.messageList}
        // Automatically scroll to bottom when new messages arrive
        onContentSizeChange={() => this.flatList?.scrollToEnd()}
        onLayout={() => this.flatList?.scrollToEnd()}
        ref={(ref) => { this.flatList = ref; }}
      />

      <View style={styles.inputContainer}>
        <TextInput
          style={styles.input}
          placeholder={documentId ? "Ask about your document..." : "Select a document first"}
          placeholderTextColor={lightColors.textTertiary}
          value={inputText}
          onChangeText={setInputText}
          editable={!sending && !!documentId}
          multiline
        />
        <TouchableOpacity 
          style={[styles.sendButton, (sending || !documentId) && styles.disabledButton]} 
          onPress={handleSend} 
          disabled={sending || !documentId}
        >
          <Text style={styles.sendButtonText}>↑</Text>
        </TouchableOpacity>
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: lightColors.background,
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: lightColors.background,
  },
  loadingText: {
    marginTop: 12,
    color: lightColors.textSecondary,
    fontSize: 16,
  },
  messageList: {
    padding: 16,
  },
  messageBubble: {
    maxWidth: '80%',
    padding: 12,
    borderRadius: 16,
    marginBottom: 12,
  },
  userBubble: {
    alignSelf: 'flex-end',
    backgroundColor: lightColors.userBubble,
    borderBottomRightRadius: 4,
  },
  assistantBubble: {
    alignSelf: 'flex-start',
    backgroundColor: lightColors.assistantBubble,
    borderBottomLeftRadius: 4,
  },
  messageText: {
    fontSize: 16,
    lineHeight: 22,
  },
  userText: {
    color: lightColors.userBubbleText,
  },
  assistantText: {
    color: lightColors.assistantBubbleText,
  },
  inputContainer: {
    flexDirection: 'row',
    padding: 12,
    borderTopWidth: 1,
    borderTopColor: lightColors.borderLight,
    backgroundColor: lightColors.background,
    alignItems: 'center',
  },
  input: {
    flex: 1,
    backgroundColor: lightColors.inputBackground,
    borderRadius: 20,
    paddingHorizontal: 16,
    paddingVertical: 10,
    fontSize: 16,
    maxHeight: 100,
    color: lightColors.textPrimary,
  },
  sendButton: {
    marginLeft: 8,
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: lightColors.primary,
    justifyContent: 'center',
    alignItems: 'center',
  },
  disabledButton: {
    backgroundColor: lightColors.textTertiary,
  },
  sendButtonText: {
    color: '#FFFFFF',
    fontSize: 20,
    fontWeight: 'bold',
  },
});
""")

print("\n🚀 Chat History & Navigation Update Complete!")
print("➡️ Next: Restart Expo and test tapping a document from Home!")