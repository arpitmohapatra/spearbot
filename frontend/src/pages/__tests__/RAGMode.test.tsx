import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { RAGMode } from '../RAGMode'
import { useChatStore } from '@/stores/chatStore'
import { useConfigStore } from '@/stores/configStore'
import { useDocumentStore } from '@/stores/documentStore'

// Mock the stores
vi.mock('@/stores/chatStore')
vi.mock('@/stores/configStore')
vi.mock('@/stores/documentStore')
vi.mock('@/hooks/useChat')
vi.mock('@/hooks/useDocuments')

// Mock the API
vi.mock('@/lib/api', () => ({
  api: {
    chat: {
      rag: vi.fn()
    },
    documents: {
      list: vi.fn(),
      upload: vi.fn(),
      delete: vi.fn()
    }
  }
}))

const mockUseChatStore = vi.mocked(useChatStore)
const mockUseConfigStore = vi.mocked(useConfigStore)
const mockUseDocumentStore = vi.mocked(useDocumentStore)

// Mock hooks
vi.mock('@/hooks/useChat', () => ({
  useChat: () => ({
    sendMessage: vi.fn(),
    isLoading: false,
    error: null,
    reset: vi.fn()
  })
}))

vi.mock('@/hooks/useDocuments', () => ({
  useDocuments: () => ({
    documents: [],
    isLoading: false,
    error: null,
    fetchDocuments: vi.fn(),
    uploadDocuments: vi.fn(),
    deleteDocument: vi.fn(),
    isUploading: false,
    isDeleting: false
  })
}))

describe('RAGMode', () => {
  let queryClient: QueryClient

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false },
        mutations: { retry: false }
      }
    })

    // Reset mocks
    vi.clearAllMocks()
  })

  const renderWithProviders = (component: React.ReactElement) => {
    return render(
      <QueryClientProvider client={queryClient}>
        {component}
      </QueryClientProvider>
    )
  }

  it('shows configuration required message when LLM is not configured', () => {
    mockUseConfigStore.mockReturnValue({
      isConfigured: false,
      llmConfig: null,
      mcpConfig: null,
      setLLMConfig: vi.fn(),
      setMCPConfig: vi.fn(),
      updateLLMConfig: vi.fn(),
      updateMCPConfig: vi.fn(),
      setConfigured: vi.fn(),
      reset: vi.fn()
    })

    mockUseChatStore.mockReturnValue({
      conversations: { ask: [], rag: [], agent: [] },
      isTyping: false,
      currentInput: '',
      addMessage: vi.fn(),
      clearConversation: vi.fn(),
      setTyping: vi.fn(),
      setCurrentInput: vi.fn(),
      getConversation: vi.fn(() => [])
    })

    mockUseDocumentStore.mockReturnValue({
      documents: [],
      selectedDocuments: [],
      uploadProgress: 0,
      isUploading: false,
      setDocuments: vi.fn(),
      addDocument: vi.fn(),
      removeDocument: vi.fn(),
      updateDocument: vi.fn(),
      setSelectedDocuments: vi.fn(),
      toggleDocumentSelection: vi.fn(),
      setUploadProgress: vi.fn(),
      setUploading: vi.fn()
    })

    renderWithProviders(<RAGMode />)

    expect(screen.getByText('LLM Not Configured')).toBeInTheDocument()
    expect(screen.getByText('Please configure your LLM settings before using RAG mode.')).toBeInTheDocument()
  })

  it('renders document management interface when configured', () => {
    mockUseConfigStore.mockReturnValue({
      isConfigured: true,
      llmConfig: {
        provider: 'azure_openai',
        api_key: 'test-key',
        endpoint: 'https://test.openai.azure.com',
        model_name: 'gpt-4',
        temperature: 0.7,
        max_tokens: 4000
      },
      mcpConfig: null,
      setLLMConfig: vi.fn(),
      setMCPConfig: vi.fn(),
      updateLLMConfig: vi.fn(),
      updateMCPConfig: vi.fn(),
      setConfigured: vi.fn(),
      reset: vi.fn()
    })

    mockUseChatStore.mockReturnValue({
      conversations: { ask: [], rag: [], agent: [] },
      isTyping: false,
      currentInput: '',
      addMessage: vi.fn(),
      clearConversation: vi.fn(),
      setTyping: vi.fn(),
      setCurrentInput: vi.fn(),
      getConversation: vi.fn(() => [])
    })

    mockUseDocumentStore.mockReturnValue({
      documents: [],
      selectedDocuments: [],
      uploadProgress: 0,
      isUploading: false,
      setDocuments: vi.fn(),
      addDocument: vi.fn(),
      removeDocument: vi.fn(),
      updateDocument: vi.fn(),
      setSelectedDocuments: vi.fn(),
      toggleDocumentSelection: vi.fn(),
      setUploadProgress: vi.fn(),
      setUploading: vi.fn()
    })

    renderWithProviders(<RAGMode />)

    expect(screen.getByText('RAG Mode')).toBeInTheDocument()
    expect(screen.getByText('Chat with your documents using Retrieval-Augmented Generation')).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: /documents/i })).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: /chat/i })).toBeInTheDocument()
  })

  it('shows no documents message when no documents are uploaded', () => {
    mockUseConfigStore.mockReturnValue({
      isConfigured: true,
      llmConfig: {
        provider: 'azure_openai',
        api_key: 'test-key',
        endpoint: 'https://test.openai.azure.com',
        model_name: 'gpt-4',
        temperature: 0.7,
        max_tokens: 4000
      },
      mcpConfig: null,
      setLLMConfig: vi.fn(),
      setMCPConfig: vi.fn(),
      updateLLMConfig: vi.fn(),
      updateMCPConfig: vi.fn(),
      setConfigured: vi.fn(),
      reset: vi.fn()
    })

    mockUseChatStore.mockReturnValue({
      conversations: { ask: [], rag: [], agent: [] },
      isTyping: false,
      currentInput: '',
      addMessage: vi.fn(),
      clearConversation: vi.fn(),
      setTyping: vi.fn(),
      setCurrentInput: vi.fn(),
      getConversation: vi.fn(() => [])
    })

    mockUseDocumentStore.mockReturnValue({
      documents: [],
      selectedDocuments: [],
      uploadProgress: 0,
      isUploading: false,
      setDocuments: vi.fn(),
      addDocument: vi.fn(),
      removeDocument: vi.fn(),
      updateDocument: vi.fn(),
      setSelectedDocuments: vi.fn(),
      toggleDocumentSelection: vi.fn(),
      setUploadProgress: vi.fn(),
      setUploading: vi.fn()
    })

    renderWithProviders(<RAGMode />)

    // Click on chat tab
    fireEvent.click(screen.getByRole('tab', { name: /chat/i }))

    expect(screen.getByText('No Documents Uploaded')).toBeInTheDocument()
    expect(screen.getByText('Upload documents in the Documents tab to start using RAG mode')).toBeInTheDocument()
  })

  it('shows document selection status when documents are available', () => {
    const mockDocuments = [
      {
        id: '1',
        filename: 'test.pdf',
        file_type: 'pdf',
        size: 1024,
        upload_date: new Date(),
        chunk_count: 5,
        status: 'ready' as const
      }
    ]

    mockUseConfigStore.mockReturnValue({
      isConfigured: true,
      llmConfig: {
        provider: 'azure_openai',
        api_key: 'test-key',
        endpoint: 'https://test.openai.azure.com',
        model_name: 'gpt-4',
        temperature: 0.7,
        max_tokens: 4000
      },
      mcpConfig: null,
      setLLMConfig: vi.fn(),
      setMCPConfig: vi.fn(),
      updateLLMConfig: vi.fn(),
      updateMCPConfig: vi.fn(),
      setConfigured: vi.fn(),
      reset: vi.fn()
    })

    mockUseChatStore.mockReturnValue({
      conversations: { ask: [], rag: [], agent: [] },
      isTyping: false,
      currentInput: '',
      addMessage: vi.fn(),
      clearConversation: vi.fn(),
      setTyping: vi.fn(),
      setCurrentInput: vi.fn(),
      getConversation: vi.fn(() => [])
    })

    mockUseDocumentStore.mockReturnValue({
      documents: mockDocuments,
      selectedDocuments: ['1'],
      uploadProgress: 0,
      isUploading: false,
      setDocuments: vi.fn(),
      addDocument: vi.fn(),
      removeDocument: vi.fn(),
      updateDocument: vi.fn(),
      setSelectedDocuments: vi.fn(),
      toggleDocumentSelection: vi.fn(),
      setUploadProgress: vi.fn(),
      setUploading: vi.fn()
    })

    renderWithProviders(<RAGMode />)

    expect(screen.getByText('1 document selected for chat')).toBeInTheDocument()
  })
})