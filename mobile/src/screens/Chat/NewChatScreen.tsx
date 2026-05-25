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