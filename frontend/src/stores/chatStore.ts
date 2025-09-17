import { create } from 'zustand'
import { devtools, persist } from 'zustand/middleware'
import { ChatState, Message, ChatMode } from '@/types'

interface ChatStore extends ChatState {
  addMessage: (mode: ChatMode, message: Message) => void
  clearConversation: (mode: ChatMode) => void
  setTyping: (typing: boolean) => void
  setCurrentInput: (input: string) => void
  getConversation: (mode: ChatMode) => Message[]
}

export const useChatStore = create<ChatStore>()(
  devtools(
    persist(
      (set, get) => ({
        // Initial state
        conversations: {
          ask: [],
          rag: [],
          agent: [],
        },
        isTyping: false,
        currentInput: '',

        // Actions
        addMessage: (mode, message) =>
          set(
            (state) => ({
              ...state,
              conversations: {
                ...state.conversations,
                [mode]: [...state.conversations[mode], message],
              },
            }),
            false,
            'addMessage'
          ),

        clearConversation: (mode) =>
          set(
            (state) => ({
              ...state,
              conversations: {
                ...state.conversations,
                [mode]: [],
              },
            }),
            false,
            'clearConversation'
          ),

        setTyping: (typing) =>
          set((state) => ({ ...state, isTyping: typing }), false, 'setTyping'),

        setCurrentInput: (input) =>
          set((state) => ({ ...state, currentInput: input }), false, 'setCurrentInput'),

        getConversation: (mode) => get().conversations[mode],
      }),
      {
        name: 'chat-store',
        partialize: (state) => ({ conversations: state.conversations }),
      }
    ),
    {
      name: 'chat-store',
    }
  )
)