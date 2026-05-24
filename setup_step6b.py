import os

# ============================================
# AI Study Assistant - Step 6B Auto-Generator
# ============================================

def create_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ Created: {path}")

# ------------------------------------------
# 1. AUTH CONTEXT (Global State Manager)
# ------------------------------------------
create_file("mobile/src/hooks/useAuth.tsx", """
import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import * as SecureStore from 'expo-secure-store';
import apiClient from '../services/api';

interface User {
  id: string;
  email: string;
}

interface AuthContextType {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Check if user is logged in on app start
  useEffect(() => {
    const loadToken = async () => {
      const savedToken = await SecureStore.getItemAsync('auth_token');
      const savedUser = await SecureStore.getItemAsync('auth_user');
      if (savedToken && savedUser) {
        setToken(savedToken);
        setUser(JSON.parse(savedUser));
      }
      setIsLoading(false);
    };
    loadToken();
  }, []);

  const login = async (email: string, password: string) => {
    const response = await apiClient.post('/api/auth/login', { email, password });
    const { access_token, user: userData } = response.data;
    
    await SecureStore.setItemAsync('auth_token', access_token);
    await SecureStore.setItemAsync('auth_user', JSON.stringify(userData));
    
    setToken(access_token);
    setUser(userData);
  };

  const register = async (email: string, password: string) => {
    const response = await apiClient.post('/api/auth/register', { email, password });
    const { access_token, user: userData } = response.data;
    
    if (access_token) {
      await SecureStore.setItemAsync('auth_token', access_token);
      await SecureStore.setItemAsync('auth_user', JSON.stringify(userData));
      setToken(access_token);
      setUser(userData);
    } else {
      throw new Error('Verification email sent. Please confirm your email to log in.');
    }
  };

  const logout = async () => {
    await SecureStore.deleteItemAsync('auth_token');
    await SecureStore.deleteItemAsync('auth_user');
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, token, isLoading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
""")

# ------------------------------------------
# 2. UPDATE API SERVICE (Attach token)
# ------------------------------------------
create_file("mobile/src/services/api.ts", """
import axios, { AxiosInstance, AxiosError } from "axios";
import * as SecureStore from "expo-secure-store";

const API_BASE_URL = process.env.EXPO_PUBLIC_API_URL || "http://localhost:8000";

const apiClient: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.request.use(
  async (config) => {
    const token = await SecureStore.getItemAsync("auth_token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      console.warn("Unauthorized — token may be expired");
    }
    return Promise.reject(error);
  }
);

export default apiClient;
""")

# ------------------------------------------
# 3. UPDATE NAVIGATION (Real Auth State)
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
  Chat: undefined;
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
        options={{ tabBarLabel: 'Chat', headerTitle: 'Study Chat' }}
      />
    </MainTab.Navigator>
  );
}

export default function AppNavigator() {
  const { user, isLoading } = useAuth();

  if (isLoading) return null; // Or a loading spinner

  return (
    <NavigationContainer>
      {user ? <MainNavigator /> : <AuthNavigator />}
    </NavigationContainer>
  );
}
""")

# ------------------------------------------
# 4. UPDATE APP.TSX (Wrap in Auth Provider)
# ------------------------------------------
create_file("mobile/App.tsx", """
import React from 'react';
import { StatusBar } from 'expo-status-bar';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import { AuthProvider } from './src/hooks/useAuth';
import AppNavigator from './src/navigation/AppNavigator';

export default function App() {
  return (
    <SafeAreaProvider>
      <AuthProvider>
        <AppNavigator />
        <StatusBar style="auto" />
      </AuthProvider>
    </SafeAreaProvider>
  );
}
""")

# ------------------------------------------
# 5. UPDATE AUTH SCREENS
# ------------------------------------------
create_file("mobile/src/screens/Auth/LoginScreen.tsx", """
import React, { useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, Alert, ScrollView } from 'react-native';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { AuthStackParamList } from '../../navigation/AppNavigator';
import Input from '../../components/common/Input';
import Button from '../../components/common/Button';
import { lightColors } from '../../theme';
import { useAuth } from '../../hooks/useAuth';

type LoginScreenNavigationProp = NativeStackNavigationProp<AuthStackParamList, 'Login'>;

interface Props {
  navigation: LoginScreenNavigationProp;
}

export default function LoginScreen({ navigation }: Props) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const { login } = useAuth();

  const handleLogin = async () => {
    if (!email || !password) {
      setError('Please fill in all fields');
      return;
    }
    setLoading(true);
    setError('');
    
    try {
      await login(email, password);
      // AuthContext will automatically navigate to MainNavigator
    } catch (err: any) {
      const msg = err.response?.data?.detail || 'Invalid email or password';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text style={styles.title}>Welcome Back</Text>
      <Text style={styles.subtitle}>Sign in to continue studying</Text>

      <View style={styles.form}>
        <Input
          label="Email"
          value={email}
          onChangeText={setEmail}
          placeholder="you@example.com"
          keyboardType="email-address"
        />
        <Input
          label="Password"
          value={password}
          onChangeText={setPassword}
          placeholder="Your password"
          secureTextEntry
        />
        
        {error ? <Text style={styles.errorText}>{error}</Text> : null}

        <Button title="Sign In" onPress={handleLogin} loading={loading} />
      </View>

      <TouchableOpacity onPress={() => navigation.navigate('Register')}>
        <Text style={styles.footerText}>
          Don't have an account? <Text style={styles.link}>Sign Up</Text>
        </Text>
      </TouchableOpacity>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flexGrow: 1,
    backgroundColor: lightColors.background,
    justifyContent: 'center',
    paddingHorizontal: 24,
  },
  title: {
    fontSize: 32,
    fontWeight: 'bold',
    color: lightColors.textPrimary,
    marginBottom: 8,
  },
  subtitle: {
    fontSize: 16,
    color: lightColors.textSecondary,
    marginBottom: 32,
  },
  form: {
    marginBottom: 24,
  },
  errorText: {
    color: lightColors.error,
    textAlign: 'center',
    marginTop: 8,
    marginBottom: 8,
    fontSize: 14,
  },
  footerText: {
    textAlign: 'center',
    color: lightColors.textSecondary,
    fontSize: 14,
  },
  link: {
    color: lightColors.primary,
    fontWeight: '600',
  },
});
""")

create_file("mobile/src/screens/Auth/RegisterScreen.tsx", """
import React, { useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, Alert, ScrollView } from 'react-native';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { AuthStackParamList } from '../../navigation/AppNavigator';
import Input from '../../components/common/Input';
import Button from '../../components/common/Button';
import { lightColors } from '../../theme';
import { useAuth } from '../../hooks/useAuth';

type RegisterScreenNavigationProp = NativeStackNavigationProp<AuthStackParamList, 'Register'>;

interface Props {
  navigation: RegisterScreenNavigationProp;
}

export default function RegisterScreen({ navigation }: Props) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const { register } = useAuth();

  const handleRegister = async () => {
    if (!email || !password || !confirmPassword) {
      setError('Please fill in all fields');
      return;
    }
    if (password !== confirmPassword) {
      setError('Passwords do not match');
      return;
    }
    setLoading(true);
    setError('');

    try {
      await register(email, password);
      Alert.alert('Success', 'Account created successfully!');
    } catch (err: any) {
      const msg = err.response?.data?.detail || 'Registration failed. Try again.';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text style={styles.title}>Create Account</Text>
      <Text style={styles.subtitle}>Start your AI study journey</Text>

      <View style={styles.form}>
        <Input
          label="Email"
          value={email}
          onChangeText={setEmail}
          placeholder="you@example.com"
          keyboardType="email-address"
        />
        <Input
          label="Password"
          value={password}
          onChangeText={setPassword}
          placeholder="Min. 6 characters"
          secureTextEntry
        />
        <Input
          label="Confirm Password"
          value={confirmPassword}
          onChangeText={setConfirmPassword}
          placeholder="Repeat password"
          secureTextEntry
          error={error ? error : undefined}
        />

        <Button title="Create Account" onPress={handleRegister} loading={loading} />
      </View>

      <TouchableOpacity onPress={() => navigation.navigate('Login')}>
        <Text style={styles.footerText}>
          Already have an account? <Text style={styles.link}>Sign In</Text>
        </Text>
      </TouchableOpacity>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flexGrow: 1,
    backgroundColor: lightColors.background,
    justifyContent: 'center',
    paddingHorizontal: 24,
  },
  title: {
    fontSize: 32,
    fontWeight: 'bold',
    color: lightColors.textPrimary,
    marginBottom: 8,
  },
  subtitle: {
    fontSize: 16,
    color: lightColors.textSecondary,
    marginBottom: 32,
  },
  form: {
    marginBottom: 24,
  },
  footerText: {
    textAlign: 'center',
    color: lightColors.textSecondary,
    fontSize: 14,
  },
  link: {
    color: lightColors.primary,
    fontWeight: '600',
  },
});
""")

# ------------------------------------------
# 6. UPDATE HOME SCREEN (Real Documents)
# ------------------------------------------
create_file("mobile/src/screens/Home/HomeScreen.tsx", """
import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, FlatList, TouchableOpacity } from 'react-native';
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

  const renderItem = ({ item }: { item: any }) => (
    <View style={styles.docCard}>
      <Text style={styles.docTitle}>{item.filename}</Text>
      <View style={styles.docMeta}>
        <Text style={[
          styles.docStatus, 
          { color: item.status === 'ready' ? lightColors.success : lightColors.warning }
        ]}>
          {item.status.toUpperCase()}
        </Text>
        <Text style={styles.docPages}>{item.page_count} chunks</Text>
      </View>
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
  },
  docStatus: {
    fontSize: 12,
    fontWeight: '600',
  },
  docPages: {
    fontSize: 12,
    color: lightColors.textSecondary,
  },
});
""")

# ------------------------------------------
# 7. UPDATE UPLOAD SCREEN (Real Upload)
# ------------------------------------------
create_file("mobile/src/screens/Upload/UploadScreen.tsx", """
import React, { useState } from 'react';
import { View, Text, StyleSheet, Alert } from 'react-native';
import * as DocumentPicker from 'expo-document-picker';
import Button from '../../components/common/Button';
import { lightColors } from '../../theme';
import { SUPPORTED_FILE_TYPES, MAX_FILE_SIZE } from '../../constants';
import apiClient from '../../services/api';

export default function UploadScreen() {
  const [selectedFile, setSelectedFile] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const pickDocument = async () => {
    try {
      const result = await DocumentPicker.getDocumentAsync({
        type: SUPPORTED_FILE_TYPES.PDF,
        copyToCacheDirectory: true,
      });

      if (!result.canceled && result.assets && result.assets.length > 0) {
        const file = result.assets[0];
        if (file.size && file.size > MAX_FILE_SIZE) {
          Alert.alert('File Too Large', 'Please upload a PDF smaller than 20MB.');
          return;
        }
        setSelectedFile(file);
      }
    } catch (err) {
      Alert.alert('Error', 'There was an error picking the document.');
    }
  };

  const handleUpload = async () => {
    if (!selectedFile) return;
    setLoading(true);

    try {
      const formData = new FormData();
      // React Native requires this specific format for file uploads
      formData.append('file', {
        uri: selectedFile.uri,
        name: selectedFile.name,
        type: 'application/pdf',
      } as any);

      await apiClient.post('/api/documents/upload', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });
      
      Alert.alert('Success', 'Document uploaded and processing!');
      setSelectedFile(null);
    } catch (err: any) {
      const msg = err.response?.data?.detail || 'Failed to upload document.';
      Alert.alert('Error', msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={styles.container}>
      <View style={styles.uploadArea}>
        <Text style={styles.uploadIcon}>📄</Text>
        <Text style={styles.uploadTitle}>Select a PDF</Text>
        <Text style={styles.uploadSubtitle}>Tap below to choose a file from your device</Text>
        
        <Button 
          title={selectedFile ? "Change File" : "Choose PDF"} 
          onPress={pickDocument} 
          style={styles.pickButton}
        />
      </View>

      {selectedFile && (
        <View style={styles.fileInfo}>
          <Text style={styles.fileName}>{selectedFile.name}</Text>
          <Text style={styles.fileSize}>
            {selectedFile.size ? `${(selectedFile.size / 1024 / 1024).toFixed(2)} MB` : 'Size unknown'}
          </Text>
          <Button 
            title="Upload Document" 
            onPress={handleUpload} 
            loading={loading} 
          />
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: lightColors.background,
    padding: 16,
  },
  uploadArea: {
    backgroundColor: lightColors.backgroundSecondary,
    borderWidth: 2,
    borderColor: lightColors.border,
    borderStyle: 'dashed',
    borderRadius: 16,
    padding: 32,
    alignItems: 'center',
    marginBottom: 24,
  },
  uploadIcon: {
    fontSize: 48,
    marginBottom: 12,
  },
  uploadTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: lightColors.textPrimary,
    marginBottom: 8,
  },
  uploadSubtitle: {
    fontSize: 14,
    color: lightColors.textSecondary,
    textAlign: 'center',
    marginBottom: 20,
  },
  pickButton: {
    width: '60%',
  },
  fileInfo: {
    backgroundColor: lightColors.backgroundSecondary,
    padding: 16,
    borderRadius: 12,
  },
  fileName: {
    fontSize: 16,
    fontWeight: '600',
    color: lightColors.textPrimary,
    marginBottom: 4,
  },
  fileSize: {
    fontSize: 14,
    color: lightColors.textSecondary,
    marginBottom: 16,
  },
});
""")

# ------------------------------------------
# 8. UPDATE CHAT SCREEN (Real Chat - simplified for now)
# ------------------------------------------
create_file("mobile/src/screens/Chat/ChatScreen.tsx", """
import React, { useState } from 'react';
import { View, Text, StyleSheet, FlatList, TextInput, TouchableOpacity, KeyboardAvoidingView, Platform } from 'react-native';
import { lightColors } from '../../theme';
import { MessageRole } from '../../types';
import apiClient from '../../services/api';

export default function ChatScreen() {
  const [inputText, setInputText] = useState('');
  const [messages, setMessages] = useState<any[]>([
    { id: '1', role: MessageRole.ASSISTANT, content: 'Hello! Upload a document, then paste its Document ID below to start chatting.' }
  ]);
  const [docId, setDocId] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSend = async () => {
    if (!inputText.trim()) return;
    if (!docId.trim()) {
      Alert.alert('Missing Document ID', 'Please enter the Document ID you want to chat with (get it from the Home tab).');
      return;
    }

    const userMessage = { id: Date.now().toString(), role: MessageRole.USER, content: inputText };
    setMessages(prev => [...prev, userMessage]);
    setInputText('');
    setLoading(true);

    try {
      const response = await apiClient.post('/api/chat/send', {
        document_id: docId,
        question: inputText,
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
        content: 'Error getting response. Make sure the Document ID is correct and the file is processed.' 
      };
      setMessages(prev => [...prev, aiMessage]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <KeyboardAvoidingView 
      style={styles.container} 
      behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
      keyboardVerticalOffset={90}
    >
      <View style={styles.idInputContainer}>
        <TextInput
          style={styles.idInput}
          placeholder="Enter Document ID (from Home tab)"
          placeholderTextColor={lightColors.textTertiary}
          value={docId}
          onChangeText={setDocId}
        />
      </View>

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
      />

      <View style={styles.inputContainer}>
        <TextInput
          style={styles.input}
          placeholder="Ask about your document..."
          placeholderTextColor={lightColors.textTertiary}
          value={inputText}
          onChangeText={setInputText}
          editable={!loading}
          multiline
        />
        <TouchableOpacity style={[styles.sendButton, loading && styles.disabledButton]} onPress={handleSend} disabled={loading}>
          <Text style={styles.sendButtonText}>↑</Text>
        </TouchableOpacity>
      </View>
    </KeyboardAvoidingView>
  );
}

// Need to import Alert for the chat screen
import { Alert };

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: lightColors.background,
  },
  idInputContainer: {
    padding: 12,
    borderBottomWidth: 1,
    borderBottomColor: lightColors.borderLight,
    backgroundColor: lightColors.backgroundSecondary,
  },
  idInput: {
    backgroundColor: lightColors.inputBackground,
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 8,
    fontSize: 14,
    color: lightColors.textPrimary,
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

print("\n🚀 Step 6B Mobile App Integration Complete!")
print("➡️ Next: Restart Expo and test on your phone!")