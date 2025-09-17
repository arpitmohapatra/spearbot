import { useMutation, useQuery, useQueryClient, UseQueryOptions } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { useErrorHandler } from './useErrorHandler'
import { useOffline } from './useOffline'
import { ChatMode, LLMConfig, MCPConfig } from '@/types'

// Generic useApi hook
export const useApi = <T = any>(
  queryKey: any[],
  queryFn: () => Promise<any>,
  options?: Omit<UseQueryOptions<any, any, T>, 'queryKey' | 'queryFn'>
) => {
  return useQuery({
    queryKey,
    queryFn,
    ...options,
  })
}

// Query keys
export const queryKeys = {
  health: ['health'],
  documents: ['documents'],
  llmConfig: ['config', 'llm'],
  mcpConfig: ['config', 'mcp'],
  agentTools: ['agent', 'tools'],
}

// Health check
export const useHealthCheck = () => {
  return useQuery({
    queryKey: queryKeys.health,
    queryFn: () => api.health(),
    refetchInterval: 30000, // Check every 30 seconds
  })
}

// Documents
export const useDocuments = () => {
  return useQuery({
    queryKey: queryKeys.documents,
    queryFn: () => api.documents.list(),
  })
}

export const useUploadDocument = () => {
  const queryClient = useQueryClient()
  const { handleError, handleSuccess } = useErrorHandler()
  const { canMakeRequests, showOfflineMessage } = useOffline()

  return useMutation({
    mutationFn: (file: File) => {
      if (!canMakeRequests()) {
        showOfflineMessage('upload documents')
        throw new Error('Cannot upload while offline')
      }
      return api.documents.upload(file)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.documents })
      handleSuccess('Document uploaded successfully')
    },
    onError: (error: any) => {
      handleError(error, { fallbackMessage: 'Failed to upload document' })
    },
  })
}

export const useDeleteDocument = () => {
  const queryClient = useQueryClient()
  const { handleError, handleSuccess } = useErrorHandler()
  const { canMakeRequests, showOfflineMessage } = useOffline()

  return useMutation({
    mutationFn: (docId: string) => {
      if (!canMakeRequests()) {
        showOfflineMessage('delete documents')
        throw new Error('Cannot delete while offline')
      }
      return api.documents.delete(docId)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.documents })
      handleSuccess('Document deleted successfully')
    },
    onError: (error: any) => {
      handleError(error, { fallbackMessage: 'Failed to delete document' })
    },
  })
}

// Chat
export const useChatMutation = (mode: ChatMode) => {
  const { handleError } = useErrorHandler()
  const { canMakeRequests, showOfflineMessage } = useOffline()

  return useMutation({
    mutationFn: async ({ message, conversationId, docIds }: { 
      message: string
      conversationId?: string
      docIds?: string[]
    }) => {
      if (!canMakeRequests()) {
        showOfflineMessage('send messages')
        throw new Error('Cannot send messages while offline')
      }
      
      switch (mode) {
        case 'ask':
          return api.chat.ask(message, conversationId)
        case 'rag':
          return api.chat.rag(message, conversationId, docIds || [])
        case 'agent':
          return api.chat.agent(message, conversationId)
        default:
          throw new Error('Invalid chat mode')
      }
    },
    onError: (error: any) => {
      handleError(error, { fallbackMessage: 'Failed to send message' })
    },
  })
}

// Configuration
export const useLLMConfig = () => {
  return useQuery({
    queryKey: queryKeys.llmConfig,
    queryFn: () => api.config.llm.get(),
  })
}

export const useUpdateLLMConfig = () => {
  const queryClient = useQueryClient()
  const { handleError, handleSuccess } = useErrorHandler()
  const { canMakeRequests, showOfflineMessage } = useOffline()

  return useMutation({
    mutationFn: (config: LLMConfig) => {
      if (!canMakeRequests()) {
        showOfflineMessage('update LLM configuration')
        throw new Error('Cannot update configuration while offline')
      }
      return api.config.llm.update(config)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.llmConfig })
      handleSuccess('LLM configuration updated successfully')
    },
    onError: (error: any) => {
      handleError(error, { fallbackMessage: 'Failed to update LLM configuration' })
    },
  })
}

export const useMCPConfig = () => {
  return useQuery({
    queryKey: queryKeys.mcpConfig,
    queryFn: () => api.config.mcp.get(),
  })
}

export const useUpdateMCPConfig = () => {
  const queryClient = useQueryClient()
  const { handleError, handleSuccess } = useErrorHandler()
  const { canMakeRequests, showOfflineMessage } = useOffline()

  return useMutation({
    mutationFn: (config: MCPConfig) => {
      if (!canMakeRequests()) {
        showOfflineMessage('update MCP configuration')
        throw new Error('Cannot update configuration while offline')
      }
      return api.config.mcp.update(config)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.mcpConfig })
      handleSuccess('MCP configuration updated successfully')
    },
    onError: (error: any) => {
      handleError(error, { fallbackMessage: 'Failed to update MCP configuration' })
    },
  })
}