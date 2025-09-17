import { render, screen } from '@testing-library/react'
import { ChatInterface } from '../../ChatInterface'
import { useChatStore } from '@/stores/chatStore'

// Mock the chat store
jest.mock('@/stores/chatStore')
const mockUseChatStore = useChatStore as jest.MockedFunction<typeof useChatStore>

describe('ChatInterface Overflow Handling', () => {
  beforeEach(() => {
    mockUseChatStore.mockReturnValue({
      conversations: {
        ask: [
          {
            id: '1',
            role: 'assistant',
            content: `# Very Long Response

This is a very long response with lots of content that should test overflow handling.

\`\`\`javascript
// This is a very long line of code that should scroll horizontally instead of breaking the layout
const veryLongVariableName = "This is a very long string that might cause overflow issues if not handled properly";
console.log(veryLongVariableName);
\`\`\`

| Column 1 | Column 2 | Column 3 | Column 4 | Column 5 |
|----------|----------|----------|----------|----------|
| Very long content that might overflow | More content | Even more | And more | Last column |

This is a paragraph with a very long URL that should break properly: https://example.com/very/long/path/that/might/cause/overflow/issues/in/the/chat/interface

- List item with very long content that should wrap properly without breaking the layout
- Another item with more content
- And another one with even more content to test wrapping`,
            timestamp: new Date(),
            mode: 'ask',
            metadata: {}
          }
        ],
        rag: [],
        agent: []
      },
      isTyping: false
    })
  })

  it('renders long content without breaking layout', () => {
    const mockSendMessage = jest.fn()
    
    render(
      <div style={{ height: '400px', width: '600px' }}>
        <ChatInterface
          mode="ask"
          onSendMessage={mockSendMessage}
          className="flex-1 min-h-0"
        />
      </div>
    )

    // Check that the content is rendered
    expect(screen.getByText('Very Long Response')).toBeInTheDocument()
    expect(screen.getByText('javascript')).toBeInTheDocument()
    
    // Check that the container has proper overflow classes
    const messagesArea = document.querySelector('.chat-scroll')
    expect(messagesArea).toHaveClass('overflow-y-auto')
    expect(messagesArea).toHaveClass('min-h-0')
  })

  it('handles empty state properly', () => {
    mockUseChatStore.mockReturnValue({
      conversations: { ask: [], rag: [], agent: [] },
      isTyping: false
    })

    const mockSendMessage = jest.fn()
    
    render(
      <ChatInterface
        mode="ask"
        onSendMessage={mockSendMessage}
        className="flex-1 min-h-0"
      />
    )

    expect(screen.getByText('Start a conversation in ask mode')).toBeInTheDocument()
  })
})