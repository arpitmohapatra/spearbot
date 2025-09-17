import { useState } from 'react'
import { MessageSquare, Trash2, Settings } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { ChatInterface } from '@/components/ChatInterface'
import { useChatStore } from '@/stores/chatStore'
import { api } from '@/lib/api'

export function AskMode() {
  const [isLoading, setIsLoading] = useState(false)
  const [conversationId, setConversationId] = useState<string>()
  
  const { clearConversation, getConversation, addMessage } = useChatStore()
  
  const conversation = getConversation('ask')
  const hasMessages = conversation.length > 0

  const handleSendMessage = async (message: string) => {
    try {
      setIsLoading(true)
      
      // Add user message immediately
      const userMessage = {
        id: crypto.randomUUID(),
        role: 'user' as const,
        content: message,
        timestamp: new Date(),
        mode: 'ask' as const,
        metadata: { status: 'sent' }
      }
      addMessage('ask', userMessage)
      
      // Send to API
      const response = await api.chat.ask(message, conversationId)
      const responseData = response.data
      
      // Set conversation ID if not set
      if (!conversationId && responseData.conversation_id) {
        setConversationId(responseData.conversation_id)
      }
      
      // Extract and validate content
      let content = ''
      if (responseData.message && typeof responseData.message === 'string') {
        content = responseData.message
      } else if (responseData.message && responseData.message.content) {
        content = String(responseData.message.content)
      } else if (responseData.content) {
        content = String(responseData.content)
      } else if (responseData.message && typeof responseData.message === 'object') {
        // If message is an object but no content found
        content = "I'm sorry, I couldn't process your question properly. Please try rephrasing your question or ask something else."
      } else {
        content = "I'm sorry, I couldn't generate a response. Please try again or rephrase your question."
      }
      
      // Check if content is empty or just whitespace
      if (!content.trim()) {
        content = "I don't have enough information to answer your question. Could you please provide more context or ask a different question?"
      }

      // Add assistant response
      const assistantMessage = {
        id: crypto.randomUUID(),
        role: 'assistant' as const,
        content: content,
        timestamp: new Date(),
        mode: 'ask' as const,
        metadata: { 
          status: 'sent',
          processing_time: responseData.processing_time
        }
      }
      addMessage('ask', assistantMessage)
      
    } catch (error) {
      console.error('Failed to send message:', error)
      
      // Add error message
      const errorMessage = {
        id: crypto.randomUUID(),
        role: 'system' as const,
        content: `Error: ${error instanceof Error ? error.message : 'Failed to send message. Please try again.'}`,
        timestamp: new Date(),
        mode: 'ask' as const,
        metadata: { status: 'error' }
      }
      addMessage('ask', errorMessage)
      
      throw error
    } finally {
      setIsLoading(false)
    }
  }

  const handleClearConversation = () => {
    clearConversation('ask')
    setConversationId(undefined)
  }

  return (
    <div className="h-full flex flex-col">
      <Card className="flex-1 flex flex-col min-h-0">
        <CardHeader className="flex-shrink-0">
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="flex items-center gap-2">
                <MessageSquare className="w-5 h-5" />
                Ask Mode
              </CardTitle>
              <CardDescription>
                Direct chat with your configured LLM
              </CardDescription>
            </div>
            {hasMessages && (
              <Button
                variant="outline"
                size="sm"
                onClick={handleClearConversation}
                className="flex items-center gap-2"
              >
                <Trash2 className="w-4 h-4" />
                Clear Chat
              </Button>
            )}
          </div>
        </CardHeader>
        
        <CardContent className="flex-1 flex flex-col p-0 min-h-0">
          <ChatInterface
            mode="ask"
            onSendMessage={handleSendMessage}
            isLoading={isLoading}
            placeholder="Ask me anything..."
            className="flex-1 min-h-0"
          />
        </CardContent>
      </Card>
    </div>
  )
}