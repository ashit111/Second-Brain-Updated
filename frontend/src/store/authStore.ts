import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { UserResponse } from '../services/authService';

interface AuthState {
  user: UserResponse | null;
  token: string | null;
  isAuthenticated: boolean;
  selectedInstanceId: number | null; // For Super Admin instance context switching
  login: (userData: UserResponse) => void;
  logout: () => void;
  updateToken: (token: string) => void;
  setSelectedInstance: (instanceId: number | null) => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      token: null,
      isAuthenticated: false,
      selectedInstanceId: null,

      login: (userData: UserResponse) => {
        // Store token in localStorage for API calls
        localStorage.setItem('spinach_access_token', userData.access_token);
        if (userData.refresh_token) {
          localStorage.setItem('spinach_refresh_token', userData.refresh_token);
        }

        set({
          user: userData,
          token: userData.access_token,
          isAuthenticated: true,
        });
      },

      logout: () => {
        // Clear localStorage
        localStorage.removeItem('spinach_access_token');
        localStorage.removeItem('spinach_refresh_token');

        set({
          user: null,
          token: null,
          isAuthenticated: false,
          selectedInstanceId: null,
        });
      },

      updateToken: (token: string) => {
        set({ token });
      },

      setSelectedInstance: (instanceId: number | null) => {
        set({ selectedInstanceId: instanceId });
      },
    }),
    {
      name: 'auth-storage',
    }
  )
);
