import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AskMode } from '../AskMode'
import { useChatStore } from '@/stores/chatStore'
import { useConfigStore } from '@/stores/configStore'

// Mock the stores
vi.mock('@/stores/chatStore')
vi.mock('@/stores/configStore')
vi.mock('@/hooks/useChat')

// Mock the API
vi.mock('@/lib/api', () => ({
  api: {
    chat: {
      ask: vi.fn()
    }
  }
}))

const mockUseChatStore = vi.mocked(useChatStore)
const mockUseConfigStore = vi.mocked(useConfigStore)

// Mock useChat hook
vi.mock('@/hooks/useChat', () => ({
  useChat: () => ({
    sendMessage: vi.fn(),
    isLoading: false,
    error: null,
    reset: vi.fn()
  })
}))

describe('AskMode', () => {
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

    renderWithProviders(<AskMode />)

    expect(screen.getByText('LLM Not Configured')).toBeInTheDocument()
    expect(screen.getByText('Please configure your LLM settings before using Ask mode.')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Configure LLM' })).toBeInTheDocument()
  })

  it('renders chat interface when LLM is configured', () => {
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

    renderWithProviders(<AskMode />)

    expect(screen.getByText('Ask Mode')).toBeInTheDocument()
    expect(screen.getByText('Direct chat with your configured LLM')).toBeInTheDocument()
    expect(screen.getByPlaceholderText('Ask me anything...')).toBeInTheDocument()
  })

  it('shows clear chat button when there are messages', () => {
    const mockMessages = [
      {
        id: '1',
        role: 'user' as const,
        content: 'Hello',
        timestamp: new Date(),
        mode: 'ask' as const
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

    const mockClearConversation = vi.fn()
    mockUseChatStore.mockReturnValue({
      conversations: { ask: mockMessages, rag: [], agent: [] },
      isTyping: false,
      currentInput: '',
      addMessage: vi.fn(),
      clearConversation: mockClearConversation,
      setTyping: vi.fn(),
      setCurrentInput: vi.fn(),
      getConversation: vi.fn(() => mockMessages)
    })

    renderWithProviders(<AskMode />)

    const clearButton = screen.getByRole('button', { name: /clear chat/i })
    expect(clearButton).toBeInTheDocument()

    fireEvent.click(clearButton)
    expect(mockClearConversation).toHaveBeenCalledWith('ask')
  })
})