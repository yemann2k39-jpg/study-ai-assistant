import React, { useState, useEffect, useRef } from 'react';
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

  // FIX: Use useRef instead of 'this' for functional components
  const flatListRef = useRef<FlatList>(null);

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
        ref={flatListRef}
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
        onContentSizeChange={() => flatListRef.current?.scrollToEnd()}
        onLayout={() => flatListRef.current?.scrollToEnd()}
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