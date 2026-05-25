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