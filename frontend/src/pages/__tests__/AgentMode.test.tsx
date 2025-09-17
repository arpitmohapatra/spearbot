import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { vi, describe, it, expect, beforeEach } from 'vitest'
import { AgentMode } from '../AgentMode'
import { api } from '@/lib/api'

// Mock the API
vi.mock('@/lib/api', () => ({
  api: {
    agent: {
      getTools: vi.fn(),
      validateTools: vi.fn(),
    },
    chat: {
      agent: vi.fn(),
    },
  },
}))

// Mock the stores
vi.mock('@/stores/chatStore', () => ({
  useChatStore: () => ({
    sendMessage: vi.fn(),
    isLoading: false,
    conversations: { agent: [] },
    isTyping: false,
  }),
}))

// Mock the ChatInterface component
vi.mock('@/components/ChatInterface', () => ({
  ChatInterface: ({ onSendMessage, placeholder }: any) => (
    <div data-testid="chat-interface">
      <input
        data-testid="chat-input"
        placeholder={placeholder}
        onChange={(e) => {
          if (e.target.value === 'test message') {
            onSendMessage('test message')
          }
        }}
      />
    </div>
  ),
}))

const createTestQueryClient = () =>
  new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
    },
  })

const renderWithQueryClient = (component: React.ReactElement) => {
  const queryClient = createTestQueryClient()
  return render(
    <QueryClientProvider client={queryClient}>
      {component}
    </QueryClientProvider>
  )
}

describe('AgentMode', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders agent mode interface', () => {
    // Mock successful tools response
    vi.mocked(api.agent.getTools).mockResolvedValue({
      data: [
        {
          name: 'calculator',
          description: 'Perform calculations',
          parameters: { expression: { type: 'string' } },
          server_name: 'math_server',
        },
      ],
    })

    renderWithQueryClient(<AgentMode />)

    expect(screen.getByText('Agent Mode')).toBeInTheDocument()
    expect(screen.getByText('Autonomous task execution with MCP integration')).toBeInTheDocument()
    expect(screen.getByTestId('chat-interface')).toBeInTheDocument()
  })

  it('displays available tools', async () => {
    const mockTools = [
      {
        name: 'calculator',
        description: 'Perform mathematical calculations',
        parameters: { expression: { type: 'string' } },
        server_name: 'math_server',
      },
      {
        name: 'file_reader',
        description: 'Read file contents',
        parameters: { file_path: { type: 'string' } },
        server_name: 'file_server',
      },
    ]

    vi.mocked(api.agent.getTools).mockResolvedValue({ data: mockTools })

    renderWithQueryClient(<AgentMode />)

    await waitFor(() => {
      expect(screen.getByText('calculator')).toBeInTheDocument()
      expect(screen.getByText('file_reader')).toBeInTheDocument()
    })

    expect(screen.getByText('Perform mathematical calculations')).toBeInTheDocument()
    expect(screen.getByText('Read file contents')).toBeInTheDocument()
  })

  it('allows tool selection', async () => {
    const mockTools = [
      {
        name: 'calculator',
        description: 'Perform calculations',
        parameters: {},
        server_name: 'math_server',
      },
    ]

    vi.mocked(api.agent.getTools).mockResolvedValue({ data: mockTools })
    vi.mocked(api.agent.validateTools).mockResolvedValue({ data: { calculator: true } })

    renderWithQueryClient(<AgentMode />)

    await waitFor(() => {
      expect(screen.getByText('calculator')).toBeInTheDocument()
    })

    // Find and click the checkbox for the calculator tool
    const checkbox = screen.getByRole('checkbox')
    fireEvent.click(checkbox)

    expect(checkbox).toBeChecked()
  })

  it('displays tool execution results', async () => {
    const mockTools = [
      {
        name: 'calculator',
        description: 'Perform calculations',
        parameters: {},
        server_name: 'math_server',
      },
    ]

    vi.mocked(api.agent.getTools).mockResolvedValue({ data: mockTools })
    
    // Mock chat response with tool executions
    vi.mocked(api.chat.agent).mockResolvedValue({
      data: {
        message: {
          content: 'The result is 4',
          metadata: {
            tool_results: [
              {
                tool_name: 'calculator',
                success: true,
                execution_time: 0.5,
                result: { answer: 4 },
              },
            ],
          },
        },
        conversation_id: 'test-conv-id',
      },
    })

    renderWithQueryClient(<AgentMode />)

    await waitFor(() => {
      expect(screen.getByTestId('chat-interface')).toBeInTheDocument()
    })

    // Simulate sending a message
    const chatInput = screen.getByTestId('chat-input')
    fireEvent.change(chatInput, { target: { value: 'test message' } })

    await waitFor(() => {
      expect(screen.getByText('Tool Executions')).toBeInTheDocument()
      expect(screen.getByText('calculator')).toBeInTheDocument()
      expect(screen.getByText('0.50s')).toBeInTheDocument()
    })
  })

  it('handles tool loading error', async () => {
    vi.mocked(api.agent.getTools).mockRejectedValue(new Error('Failed to load tools'))

    renderWithQueryClient(<AgentMode />)

    await waitFor(() => {
      expect(screen.getByText('Failed to load tools')).toBeInTheDocument()
      expect(screen.getByText('Retry')).toBeInTheDocument()
    })
  })

  it('shows empty state when no tools available', async () => {
    vi.mocked(api.agent.getTools).mockResolvedValue({ data: [] })

    renderWithQueryClient(<AgentMode />)

    await waitFor(() => {
      expect(screen.getByText('No tools available')).toBeInTheDocument()
      expect(screen.getByText('Configure MCP servers in settings')).toBeInTheDocument()
    })
  })

  it('allows changing max tool calls setting', async () => {
    vi.mocked(api.agent.getTools).mockResolvedValue({ data: [] })

    renderWithQueryClient(<AgentMode />)

    // Switch to settings tab
    const settingsTab = screen.getByText('Settings')
    fireEvent.click(settingsTab)

    await waitFor(() => {
      expect(screen.getByText('Max Tool Calls')).toBeInTheDocument()
    })

    const select = screen.getByDisplayValue('5')
    fireEvent.change(select, { target: { value: '10' } })

    expect(select).toHaveValue('10')
  })

  it('allows starting new conversation', async () => {
    vi.mocked(api.agent.getTools).mockResolvedValue({ data: [] })

    renderWithQueryClient(<AgentMode />)

    // Switch to settings tab
    const settingsTab = screen.getByText('Settings')
    fireEvent.click(settingsTab)

    await waitFor(() => {
      expect(screen.getByText('New Conversation')).toBeInTheDocument()
    })

    const newConversationButton = screen.getByText('New Conversation')
    fireEvent.click(newConversationButton)

    // Should reset conversation state
    expect(screen.getByText('New conversation')).toBeInTheDocument()
  })

  it('displays correct placeholder text', () => {
    vi.mocked(api.agent.getTools).mockResolvedValue({ data: [] })

    renderWithQueryClient(<AgentMode />)

    const chatInput = screen.getByTestId('chat-input')
    expect(chatInput).toHaveAttribute('placeholder', 'Describe the task you want me to complete...')
  })
})