import os

# ============================================
# AI Study Assistant - Step 2 Auto-Generator
# ============================================

def create_file(path, content):
    """Creates a file with the given content, making directories as needed."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ Created: {path}")

# ------------------------------------------
# 1. REUSABLE COMPONENTS
# ------------------------------------------
create_file("mobile/src/components/common/Button.tsx", """
import React from 'react';
import { TouchableOpacity, Text, ActivityIndicator, StyleSheet, ViewStyle, TextStyle } from 'react-native';
import { lightColors } from '../../theme';

interface ButtonProps {
  title: string;
  onPress: () => void;
  loading?: boolean;
  disabled?: boolean;
  style?: ViewStyle;
  textStyle?: TextStyle;
}

export default function Button({ title, onPress, loading, disabled, style, textStyle }: ButtonProps) {
  return (
    <TouchableOpacity
      style={[styles.button, disabled && styles.disabled, style]}
      onPress={onPress}
      disabled={disabled || loading}
      activeOpacity={0.7}
    >
      {loading ? (
        <ActivityIndicator color="#FFFFFF" />
      ) : (
        <Text style={[styles.text, textStyle]}>{title}</Text>
      )}
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  button: {
    backgroundColor: lightColors.primary,
    height: 50,
    borderRadius: 12,
    justifyContent: 'center',
    alignItems: 'center',
    marginTop: 10,
  },
  disabled: {
    backgroundColor: lightColors.textTertiary,
  },
  text: {
    color: '#FFFFFF',
    fontSize: 16,
    fontWeight: '600',
  },
});
""")

create_file("mobile/src/components/common/Input.tsx", """
import React from 'react';
import { View, Text, TextInput, StyleSheet, ViewStyle } from 'react-native';
import { lightColors } from '../../theme';

interface InputProps {
  label: string;
  value: string;
  onChangeText: (text: string) => void;
  placeholder?: string;
  secureTextEntry?: boolean;
  error?: string;
  style?: ViewStyle;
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
  style,
  autoCapitalize = 'none',
  keyboardType = 'default',
}: InputProps) {
  return (
    <View style={[styles.container, style]}>
      <Text style={styles.label}>{label}</Text>
      <TextInput
        style={[styles.input, error && styles.inputError]}
        value={value}
        onChangeText={onChangeText}
        placeholder={placeholder}
        placeholderTextColor={lightColors.textTertiary}
        secureTextEntry={secureTextEntry}
        autoCapitalize={autoCapitalize}
        keyboardType={keyboardType}
      />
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
  input: {
    backgroundColor: lightColors.inputBackground,
    borderWidth: 1,
    borderColor: lightColors.inputBorder,
    borderRadius: 10,
    padding: 14,
    fontSize: 16,
    color: lightColors.textPrimary,
  },
  inputError: {
    borderColor: lightColors.error,
  },
  errorText: {
    color: lightColors.error,
    fontSize: 12,
    marginTop: 4,
  },
});
""")

# ------------------------------------------
# 2. NAVIGATION SETUP
# ------------------------------------------
create_file("mobile/src/navigation/AppNavigator.tsx", """
import React from 'react';
import { NavigationContainer } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { lightColors } from '../theme';

// Screens
import LoginScreen from '../screens/Auth/LoginScreen';
import RegisterScreen from '../screens/Auth/RegisterScreen';
import HomeScreen from '../screens/Home/HomeScreen';
import UploadScreen from '../screens/Upload/UploadScreen';
import ChatScreen from '../screens/Chat/ChatScreen';

// Types for navigation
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

// ------------------------------------------
// Auth Navigator (Not logged in yet)
// ------------------------------------------
function AuthNavigator() {
  return (
    <AuthStack.Navigator screenOptions={{ headerShown: false }}>
      <AuthStack.Screen name="Login" component={LoginScreen} />
      <AuthStack.Screen name="Register" component={RegisterScreen} />
    </AuthStack.Navigator>
  );
}

// ------------------------------------------
// Main Tab Navigator (Logged in)
// ------------------------------------------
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

// ------------------------------------------
// Root App Navigator
// ------------------------------------------
// We use a mock state here. In Step 6 (Supabase), 
// this will check for a real login token.
export default function AppNavigator() {
  // Change this to 'true' to see the Main App Tabs instead of Login
  const isAuthenticated = false; 

  return (
    <NavigationContainer>
      {isAuthenticated ? <MainNavigator /> : <AuthNavigator />}
    </NavigationContainer>
  );
}
""")

# ------------------------------------------
# 3. SCREENS
# ------------------------------------------
create_file("mobile/src/screens/Auth/LoginScreen.tsx", """
import React, { useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, Alert } from 'react-native';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { AuthStackParamList } from '../../navigation/AppNavigator';
import Input from '../../components/common/Input';
import Button from '../../components/common/Button';
import { lightColors } from '../../theme';

type LoginScreenNavigationProp = NativeStackNavigationProp<AuthStackParamList, 'Login'>;

interface Props {
  navigation: LoginScreenNavigationProp;
}

export default function LoginScreen({ navigation }: Props) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleLogin = async () => {
    if (!email || !password) {
      setError('Please fill in all fields');
      return;
    }
    setLoading(true);
    setError('');
    
    try {
      // TODO: Call backend API in Step 3
      // Simulating network request
      await new Promise(resolve => setTimeout(resolve, 1500));
      Alert.alert('Success', 'Logged in! (Mock)');
    } catch (err) {
      setError('Invalid email or password');
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={styles.container}>
      <Text style={styles.title}>Welcome Back</Text>
      <Text style={styles.subtitle}>Sign in to continue studying</Text>

      <View style={styles.form}>
        <Input
          label="Email"
          value={email}
          onChangeText={setEmail}
          placeholder="you@example.com"
          keyboardType="email-address"
          error={error && !email ? 'Email is required' : undefined}
        />
        <Input
          label="Password"
          value={password}
          onChangeText={setPassword}
          placeholder="Your password"
          secureTextEntry
          error={error && !password ? 'Password is required' : undefined}
        />
        
        {error && <Text style={styles.errorText}>{error}</Text>}

        <Button title="Sign In" onPress={handleLogin} loading={loading} />
      </View>

      <TouchableOpacity onPress={() => navigation.navigate('Register')}>
        <Text style={styles.footerText}>
          Don't have an account? <Text style={styles.link}>Sign Up</Text>
        </Text>
      </TouchableOpacity>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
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
import { View, Text, StyleSheet, TouchableOpacity, Alert } from 'react-native';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { AuthStackParamList } from '../../navigation/AppNavigator';
import Input from '../../components/common/Input';
import Button from '../../components/common/Button';
import { lightColors } from '../../theme';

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
      // TODO: Call backend API in Step 3
      await new Promise(resolve => setTimeout(resolve, 1500));
      Alert.alert('Success', 'Account created! (Mock)');
    } catch (err) {
      setError('Registration failed. Try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={styles.container}>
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
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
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

create_file("mobile/src/screens/Home/HomeScreen.tsx", """
import React from 'react';
import { View, Text, StyleSheet, FlatList } from 'react-native';
import { lightColors } from '../../theme';

// Mock data for UI design
const MOCK_DOCUMENTS = [
  { id: '1', title: 'Biology Chapter 5', status: 'Ready', pages: 42 },
  { id: '2', title: 'History Notes', status: 'Processing', pages: 15 },
];

export default function HomeScreen() {
  return (
    <View style={styles.container}>
      {MOCK_DOCUMENTS.length === 0 ? (
        <View style={styles.emptyState}>
          <Text style={styles.emptyTitle}>No Documents Yet</Text>
          <Text style={styles.emptySubtitle}>Upload a PDF to start studying!</Text>
        </View>
      ) : (
        <FlatList
          data={MOCK_DOCUMENTS}
          keyExtractor={(item) => item.id}
          renderItem={({ item }) => (
            <View style={styles.docCard}>
              <Text style={styles.docTitle}>{item.title}</Text>
              <View style={styles.docMeta}>
                <Text style={styles.docStatus}>{item.status}</Text>
                <Text style={styles.docPages}>{item.pages} pages</Text>
              </View>
            </View>
          )}
          contentContainerStyle={{ padding: 16 }}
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
    color: lightColors.primary,
    backgroundColor: lightColors.primaryLight + '20', // 20 is hex for 12% opacity
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 6,
    overflow: 'hidden',
  },
  docPages: {
    fontSize: 12,
    color: lightColors.textSecondary,
  },
});
""")

create_file("mobile/src/screens/Upload/UploadScreen.tsx", """
import React, { useState } from 'react';
import { View, Text, StyleSheet, Alert } from 'react-native';
import * as DocumentPicker from 'expo-document-picker';
import Button from '../../components/common/Button';
import { lightColors } from '../../theme';
import { SUPPORTED_FILE_TYPES, MAX_FILE_SIZE } from '../../constants';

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
        
        // Validate file size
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
      // TODO: Call backend API to upload in Step 4
      await new Promise(resolve => setTimeout(resolve, 2000));
      Alert.alert('Success', 'Document uploaded and processing! (Mock)');
      setSelectedFile(null);
    } catch (err) {
      Alert.alert('Error', 'Failed to upload document.');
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

create_file("mobile/src/screens/Chat/ChatScreen.tsx", """
import React, { useState } from 'react';
import { View, Text, StyleSheet, FlatList, TextInput, TouchableOpacity, KeyboardAvoidingView, Platform } from 'react-native';
import { lightColors } from '../../theme';
import { MessageRole } from '../../types';

// Mock messages for UI design
const MOCK_MESSAGES = [
  { id: '1', role: MessageRole.ASSISTANT, content: 'Hello! Upload a document and ask me anything about it.' },
  { id: '2', role: MessageRole.USER, content: 'What is the main topic of chapter 1?' },
  { id: '3', role: MessageRole.ASSISTANT, content: 'The main topic covers an introduction to molecular biology and the structure of DNA.' },
];

export default function ChatScreen() {
  const [inputText, setInputText] = useState('');

  const handleSend = () => {
    if (!inputText.trim()) return;
    // TODO: Send message to backend RAG system in Step 5
    console.log('Sending message:', inputText);
    setInputText('');
  };

  return (
    <KeyboardAvoidingView 
      style={styles.container} 
      behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
      keyboardVerticalOffset={90}
    >
      <FlatList
        data={MOCK_MESSAGES}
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
        // Inverts list so newest messages are at the bottom (like iMessage)
        inverted={false} 
      />

      <View style={styles.inputContainer}>
        <TextInput
          style={styles.input}
          placeholder="Ask about your document..."
          placeholderTextColor={lightColors.textTertiary}
          value={inputText}
          onChangeText={setInputText}
          multiline
        />
        <TouchableOpacity style={styles.sendButton} onPress={handleSend}>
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
  sendButtonText: {
    color: '#FFFFFF',
    fontSize: 20,
    fontWeight: 'bold',
  },
});
""")

# ------------------------------------------
# 4. UPDATE APP.TSX
# ------------------------------------------
create_file("mobile/App.tsx", """
import React from 'react';
import { StatusBar } from 'expo-status-bar';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import AppNavigator from './src/navigation/AppNavigator';

export default function App() {
  return (
    <SafeAreaProvider>
      <AppNavigator />
      <StatusBar style="auto" />
    </SafeAreaProvider>
  );
}
""")

print("\n🚀 Step 2 Mobile Foundation Generation Complete!")
print("➡️ Next: Start Expo with 'npx expo start --tunnel'")