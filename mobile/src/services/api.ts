// ============================================
// API Service — mobile/src/services/api.ts
// ============================================
// Central HTTP client for all backend communication.
// We configure axios once here with base URL and
// auth interceptors, then reuse it everywhere.

import axios, { AxiosInstance, AxiosError } from "axios";

// Read the backend URL from environment variables
const API_BASE_URL = process.env.EXPO_PUBLIC_API_URL || "http://localhost:8000";

// ------------------------------------------
// Create axios instance with default config
// ------------------------------------------
const apiClient: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000, // 30 second timeout
  headers: {
    "Content-Type": "application/json",
  },
});

// ------------------------------------------
// Request interceptor — attach auth token
// ------------------------------------------
// WHY: Every request to our API needs the user's JWT token.
// Instead of manually adding it to every call, we intercept
// all outgoing requests and attach it automatically.
apiClient.interceptors.request.use(
  async (config) => {
    // We'll implement SecureStore token retrieval in Step 2
    // For now, this is the placeholder structure
    const token = null; // TODO: Get from SecureStore
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// ------------------------------------------
// Response interceptor — handle errors globally
// ------------------------------------------
apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    // Global error handling
    if (error.response?.status === 401) {
      // Token expired or invalid — we'll handle logout in Step 2
      console.warn("Unauthorized — token may be expired");
    }
    return Promise.reject(error);
  }
);

export default apiClient;