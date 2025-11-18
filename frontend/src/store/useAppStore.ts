import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { QueryHistoryItem } from '../types';

interface AppState {
  // Selected team
  selectedTeam: string | null;
  setSelectedTeam: (team: string | null) => void;

  // Query history
  queryHistory: QueryHistoryItem[];
  addToHistory: (item: QueryHistoryItem) => void;
  clearHistory: () => void;

  // UI preferences
  darkMode: boolean;
  toggleDarkMode: () => void;

  sidebarCollapsed: boolean;
  toggleSidebar: () => void;

  // Current query state
  currentQuery: string;
  setCurrentQuery: (query: string) => void;

  // Loading state
  isLoading: boolean;
  setIsLoading: (loading: boolean) => void;
}

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      // Selected team
      selectedTeam: null,
      setSelectedTeam: (team) => set({ selectedTeam: team }),

      // Query history
      queryHistory: [],
      addToHistory: (item) =>
        set((state) => ({
          queryHistory: [item, ...state.queryHistory].slice(0, 50), // Keep last 50
        })),
      clearHistory: () => set({ queryHistory: [] }),

      // UI preferences
      darkMode: false,
      toggleDarkMode: () => set((state) => ({ darkMode: !state.darkMode })),

      sidebarCollapsed: false,
      toggleSidebar: () =>
        set((state) => ({ sidebarCollapsed: !state.sidebarCollapsed })),

      // Current query
      currentQuery: '',
      setCurrentQuery: (query) => set({ currentQuery: query }),

      // Loading state
      isLoading: false,
      setIsLoading: (loading) => set({ isLoading: loading }),
    }),
    {
      name: 'spinach-kb-storage', // Local storage key
      partialize: (state) => ({
        selectedTeam: state.selectedTeam,
        queryHistory: state.queryHistory,
        darkMode: state.darkMode,
        sidebarCollapsed: state.sidebarCollapsed,
      }),
    }
  )
);
