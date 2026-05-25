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
  
  // FIX: Manage isLocked as a state variable, fetched from the database
  const [isLocked, setIsLocked] = useState(false); 
  
  const flatListRef = useRef<FlatList>(null);

  useEffect(() => {
    if (sessionId) fetchHistory();
  }, [sessionId]);

  const fetchHistory = async () => {
    try {
      const response = await apiClient.get(`/api/chat/history/${sessionId}`);
      
      // Backend now returns { messages: [], is_locked: boolean }
      const data = response.data;
      setMessages(data.messages || []);
      setIsLocked(data.is_locked || false); // Dynamically set the lock status!
      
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
      
      {/* Locked Banner at the top */}
      {isLocked && (
        <View style={styles.lockedBanner}>
          <Text style={styles.lockedText}>🔒 Source PDF deleted - Read only mode</Text>
        </View>
      )}

      {/* Chat History - Always scrollable/readable */}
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

      {/* Conditional Footer: If locked, show Read Only message. If not, show Input. */}
      {isLocked ? (
        <View style={styles.readOnlyFooter}>
          <Text style={styles.readOnlyText}>This chat is locked. You can read and copy, but cannot ask new questions.</Text>
        </View>
      ) : (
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
          <TouchableOpacity 
            style={[styles.sendButton, sending && styles.disabledButton]} 
            onPress={handleSend} 
            disabled={sending}
          >
            <Text style={styles.sendButtonText}>↑</Text>
          </TouchableOpacity>
        </View>
      )}
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: lightColors.background },
  loadingContainer: { flex: 1, justifyContent: 'center', alignItems: 'center', backgroundColor: lightColors.background },
  lockedBanner: { backgroundColor: '#FFF3CD', padding: 12, alignItems: 'center', borderBottomWidth: 1, borderBottomColor: '#FFEEBA' },
  lockedText: { color: '#856404', fontWeight: '600', fontSize: 14 },
  messageList: { padding: 16 },
  messageBubble: { maxWidth: '80%', padding: 12, borderRadius: 16, marginBottom: 12 },
  userBubble: { alignSelf: 'flex-end', backgroundColor: lightColors.userBubble, borderBottomRightRadius: 4 },
  assistantBubble: { alignSelf: 'flex-start', backgroundColor: lightColors.assistantBubble, borderBottomLeftRadius: 4 },
  messageText: { fontSize: 16, lineHeight: 22 },
  userText: { color: lightColors.userBubbleText },
  assistantText: { color: lightColors.assistantBubbleText },
  readOnlyFooter: { 
    padding: 16, 
    backgroundColor: lightColors.backgroundSecondary, 
    alignItems: 'center',
    borderTopWidth: 1,
    borderTopColor: lightColors.borderLight
  },
  readOnlyText: { 
    color: lightColors.textSecondary, 
    fontSize: 14, 
    fontStyle: 'italic' 
  },
  inputContainer: { flexDirection: 'row', padding: 12, borderTopWidth: 1, borderTopColor: lightColors.borderLight, backgroundColor: lightColors.background, alignItems: 'center' },
  input: { flex: 1, backgroundColor: lightColors.inputBackground, borderRadius: 20, paddingHorizontal: 16, paddingVertical: 10, fontSize: 16, maxHeight: 100, color: lightColors.textPrimary },
  sendButton: { marginLeft: 8, width: 40, height: 40, borderRadius: 20, backgroundColor: lightColors.primary, justifyContent: 'center', alignItems: 'center' },
  disabledButton: { backgroundColor: lightColors.textTertiary },
  sendButtonText: { color: '#FFFFFF', fontSize: 20, fontWeight: 'bold' },
});