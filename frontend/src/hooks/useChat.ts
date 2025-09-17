import { useState, useCallback } from 'react'
import { useMutation } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { useChatStore } from '@/stores/chatStore'
import { useDocumentStore } from '@/stores/documentStore'
import { useErrorHandler } from './useErrorHandler'
import { useOffline } from './useOffline'
import { useRetry } from './useRetry'
import { Message, ChatMode, ChatResponse } from '@/types'

interface UseChatOptions {
  mode: ChatMode
  onSuccess?: (response: ChatResponse) => void
  onError?: (error: any) => void
}

export function useChat({ mode, onSuccess, onError }: UseChatOptions) {
  const [isLoading, setIsLoading] = useState(false)
  
  const { 
    addMessage, 
    setTyping 
  } = useChatStore()
  
  const { selectedDocuments } = useDocumentStore()
  const { handleError } = useErrorHandler()
  const { canMakeRequests, showOfflineMessage } = useOffline()

  // Create user message
  const createUserMessage = useCallback((content: string): Message => ({
    id: crypto.randomUUID(),
    role: 'user',
    content,
    timestamp: new Date(),
    mode,
    metadata: { status: 'sending' }
  }), [mode])

  // Create assistant message from response
  const createAssistantMessage = useCallback((response: ChatResponse): Message => ({
    id: crypto.randomUUID(),
    role: 'assistant',
    content: response.message.content,
    timestamp: new Date(),
    mode,
    metadata: {
      status: 'sent',
      sources: response.sources,
      tools_used: response.tools_used,
      processing_time: response.processing_time
    }
  }), [mode])

  // Create chat function with retry logic
  const chatFunction = useCallback(async ({ message, conversationId }: { message: string; conversationId?: string }) => {
    if (!canMakeRequests()) {
      showOfflineMessage('send messages')
      throw new Error('Cannot send messages while offline')
    }

    let response
    
    switch (mode) {
      case 'ask':
        response = await api.chat.ask(message, conversationId)
        break
      case 'rag':
        response = await api.chat.rag(message, conversationId, selectedDocuments)
        break
      case 'agent':
        response = await api.chat.agent(message, conversationId)
        break
      default:
        throw new Error(`Unsupported chat mode: ${mode}`)
    }

    return response.data.data as ChatResponse
  }, [mode, selectedDocuments, canMakeRequests, showOfflineMessage])

  // Use retry hook for chat function
  const { executeWithRetry, retryState } = useRetry(chatFunction, {
    maxAttempts: 3,
    delay: 1000,
    backoff: true,
    onRetry: (attempt) => {
      console.log(`Retrying chat request, attempt ${attempt}`)
    }
  })

  // Chat mutation for different modes
  const chatMutation = useMutation({
    mutationFn: async ({ message, conversationId }: { message: string; conversationId?: string }) => {
      setIsLoading(true)
      setTyping(true)

      try {
        return await executeWithRetry({ message, conversationId })
      } finally {
        setIsLoading(false)
        setTyping(false)
      }
    },
    onSuccess: (response: ChatResponse) => {
      // Create and add assistant message
      const assistantMessage = createAssistantMessage(response)
      addMessage(mode, assistantMessage)
      
      onSuccess?.(response)
    },
    onError: (error: any) => {
      console.error(`Chat error in ${mode} mode:`, error)
      
      // Use error handler for consistent error handling
      handleError(error, { 
        fallbackMessage: 'Failed to send message. Please try again.',
        showToast: true 
      })
      
      // Add error message to conversation
      const errorMessage: Message = {
        id: crypto.randomUUID(),
        role: 'system',
        content: `Error: ${error.message || 'Failed to send message. Please try again.'}`,
        timestamp: new Date(),
        mode,
        metadata: { status: 'error', correlation_id: error.correlation_id }
      }
      addMessage(mode, errorMessage)
      
      onError?.(error)
    }
  })

  // Send message function
  const sendMessage = useCallback(async (content: string, conversationId?: string) => {
    if (!content.trim()) return

    // Create and add user message immediately
    const userMessage = createUserMessage(content)
    addMessage(mode, userMessage)
    
    // Send to API
    await chatMutation.mutateAsync({ 
      message: content, 
      conversationId 
    })
  }, [mode, addMessage, createUserMessage, chatMutation])

  return {
    sendMessage,
    isLoading: isLoading || chatMutation.isPending,
    error: chatMutation.error,
    reset: chatMutation.reset,
    retryState
  }
}