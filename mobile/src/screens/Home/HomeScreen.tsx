import React, { useState, useEffect, useCallback } from 'react';
import { View, Text, StyleSheet, FlatList, TouchableOpacity, Linking, Alert } from 'react-native';
import { useFocusEffect } from '@react-navigation/native';
import { lightColors } from '../../theme';
import apiClient from '../../services/api';
import { useAuth } from '../../hooks/useAuth';

export default function HomeScreen() {
  const [documents, setDocuments] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const { logout } = useAuth();

  // Refresh the list every time the Home tab is opened/focused
  useFocusEffect(
    useCallback(() => {
      fetchDocuments();
    }, [])
  );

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