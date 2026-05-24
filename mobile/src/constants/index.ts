// ============================================
// App Constants — mobile/src/constants/index.ts
// ============================================

// API route paths — single source of truth
// If we change a backend route, we only update it here
export const API_ROUTES = {
  AUTH: {
    LOGIN: "/api/auth/login",
    REGISTER: "/api/auth/register",
    ME: "/api/auth/me",
    LOGOUT: "/api/auth/logout",
  },
  DOCUMENTS: {
    UPLOAD: "/api/documents/upload",
    LIST: "/api/documents",
    DETAIL: (id: string) => `/api/documents/${id}`,
    DELETE: (id: string) => `/api/documents/${id}`,
  },
  CHAT: {
    SEND: "/api/chat/send",
    HISTORY: (documentId: string) => `/api/chat/history/${documentId}`,
  },
  HEALTH: "/health",
} as const;

// Supported file types for upload
export const SUPPORTED_FILE_TYPES = {
  PDF: "application/pdf",
} as const;

// Maximum file size: 20MB
export const MAX_FILE_SIZE = 20 * 1024 * 1024;