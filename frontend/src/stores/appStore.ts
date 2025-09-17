import { create } from 'zustand'
import { devtools } from 'zustand/middleware'
import { AppState, ChatMode } from '@/types'

interface AppStore extends AppState {
  setCurrentMode: (mode: ChatMode) => void
  setLoading: (loading: boolean) => void
  setError: (error: string | null) => void
  clearError: () => void
}

export const useAppStore = create<AppStore>()(
  devtools(
    (set) => ({
      // Initial state
      currentMode: 'ask',
      isLoading: false,
      error: null,

      // Actions
      setCurrentMode: (mode) =>
        set((state) => ({ ...state, currentMode: mode }), false, 'setCurrentMode'),

      setLoading: (loading) =>
        set((state) => ({ ...state, isLoading: loading }), false, 'setLoading'),

      setError: (error) =>
        set((state) => ({ ...state, error }), false, 'setError'),

      clearError: () =>
        set((state) => ({ ...state, error: null }), false, 'clearError'),
    }),
    {
      name: 'app-store',
    }
  )
)