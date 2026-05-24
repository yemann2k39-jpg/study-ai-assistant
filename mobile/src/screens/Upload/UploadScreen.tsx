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