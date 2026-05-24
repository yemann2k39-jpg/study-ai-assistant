import os

def create_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ Created: {path}")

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
      
      {/* ADDED: Document ID display for easy copying to Chat screen */}
      <Text style={styles.docId} selectable={true}>ID: {item.id}</Text>
      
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
    color: lightColors.textSecondary,
  },
});
""")

print("\n✅ Home Screen updated to show Document IDs!")