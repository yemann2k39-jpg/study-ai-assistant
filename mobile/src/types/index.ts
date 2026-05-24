// ============================================
// Type Definitions — mobile/src/types/index.ts
// ============================================
// Central place for all shared TypeScript types.
// We define these early so every screen and service
// can reference them consistently.

// ------------------------------------------
// Auth Types
// ------------------------------------------
export interface User {
  id: string;
  email: string;
  created_at: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface RegisterCredentials {
  email: string;
  password: string;
  confirm_password: string;
}

// ------------------------------------------
// Document Types
// ------------------------------------------
export interface Document {
  id: string;
  user_id: string;
  filename: string;
  file_size: number;
  page_count: number;
  status: DocumentStatus;
  created_at: string;
  updated_at: string;
}

export enum DocumentStatus {
  UPLOADING = "uploading",
  PROCESSING = "processing",
  READY = "ready",
  FAILED = "failed",
}

// ------------------------------------------
// Chat Types
// ------------------------------------------
export interface ChatMessage {
  id: string;
  role: MessageRole;
  content: string;
  document_id: string;
  created_at: string;
}

export enum MessageRole {
  USER = "user",
  ASSISTANT = "assistant",
}

export interface ChatRequest {
  document_id: string;
  question: string;
}

export interface ChatResponse {
  answer: string;
  sources: string[];
  document_id: string;
}

// ------------------------------------------
// API Response Types
// ------------------------------------------
export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  error?: string;
  message?: string;
}