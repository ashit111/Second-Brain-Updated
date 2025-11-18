import axios from 'axios';
import type { AxiosInstance, InternalAxiosRequestConfig } from 'axios';
import { useAuthStore } from '../store/authStore';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// Create axios instance
const api: AxiosInstance = axios.create({
  baseURL: `${API_URL}/api/v1`,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor - add auth token and organization context
api.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const { token, selectedInstanceId } = useAuthStore.getState();
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    // Add X-Organization-ID header for Super Admin instance context switching
    if (selectedInstanceId && config.headers) {
      config.headers['X-Organization-ID'] = selectedInstanceId.toString();
      console.log('[API] Request with X-Organization-ID:', selectedInstanceId, 'URL:', config.url);
    } else {
      console.log('[API] Request without X-Organization-ID, URL:', config.url);
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor - handle 401 errors
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    // If error is 401 and we haven't tried to refresh token yet
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;

      try {
        const { user } = useAuthStore.getState();
        if (user?.refresh_token) {
          // Try to refresh token
          const response = await axios.post(`${API_URL}/api/v1/auth/refresh`, {
            refresh_token: user.refresh_token,
          });

          const newToken = response.data.access_token;
          useAuthStore.getState().updateToken(newToken);

          // Retry original request with new token
          originalRequest.headers.Authorization = `Bearer ${newToken}`;
          return api(originalRequest);
        }
      } catch (refreshError) {
        // Refresh failed, logout user
        useAuthStore.getState().logout();
        window.location.href = '/login';
        return Promise.reject(refreshError);
      }
    }

    return Promise.reject(error);
  }
);

// Knowledge Bot API Service
export const apiService = {
  getTeams: async () => {
    const response = await api.get('/teams');
    return response.data;
  },

  query: async (request: any) => {
    const response = await api.post('/query', request, {
      timeout: 120000, // 2 minutes timeout for long queries
    });
    return response.data;
  },

  submitFeedback: async (feedback: any) => {
    const response = await api.post('/feedback', feedback);
    return response.data;
  },
};

export default api;
