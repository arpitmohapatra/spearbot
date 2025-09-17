import React, { useState, useRef, useEffect } from 'react'
import { Send, User, Bot, Clock, CheckCircle, XCircle } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { Card, CardContent } from '@/components/ui/card'
import { LoadingSpinner } from '@/components/ui/loading'
import { Markdown } from '@/components/ui/markdown'
import { cn } from '@/lib/utils'
import { Message, ChatMode, DocumentChunk } from '@/types'
import { useChatStore } from '@/stores/chatStore'

interface ChatInterfaceProps {
  mode: ChatMode
  onSendMessage: (message: string) => Promise<void>
  isLoading?: boolean
  className?: string
  placeholder?: string
  disabled?: boolean
}

interface MessageItemProps {
  message: Message
  sources?: DocumentChunk[]
  toolsUsed?: string[]
}

function MessageItem({ message, sources, toolsUsed }: MessageItemProps) {
  const isUser = message.role === 'user'
  const isSystem = message.role === 'system'
  
  return (
    <div className={cn(
      'flex gap-3 p-4',
      isUser ? 'justify-end' : 'justify-start'
    )}>
      {!isUser && (
        <div className="flex-shrink-0">
          <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center">
            {isSystem ? (
              <Clock className="w-4 h-4 text-muted-foreground" />
            ) : (
              <Bot className="w-4 h-4 text-primary" />
            )}
          </div>
        </div>
      )}
      
      <div className={cn(
        'max-w-[80%] min-w-0 space-y-2',
        isUser && 'flex flex-col items-end'
      )}>
        <Card className={cn(
          'shadow-sm overflow-hidden',
          isUser 
            ? 'bg-primary text-primary-foreground' 
            : isSystem 
              ? 'bg-muted/50 border-muted' 
              : 'bg-background'
        )}>
          <CardContent className="p-3 overflow-hidden">
            {isUser || isSystem ? (
              <div className="whitespace-pre-wrap text-sm leading-relaxed break-words">
                {(() => {
                  let content = typeof message.content === 'string' ? message.content : String(message.content)
                  // Handle the case where content is literally "[object Object]"
                  if (content === '[object Object]') {
                    content = "I'm sorry, there was an issue with the response. Please try again."
                  }
                  return content
                })()}
              </div>
            ) : (
              <div className="overflow-hidden">
                <Markdown 
                  content={(() => {
                    let content = typeof message.content === 'string' ? message.content : String(message.content)
                    // Handle the case where content is literally "[object Object]"
                    if (content === '[object Object]') {
                      content = "I'm sorry, there was an issue with the response. Please try again."
                    }
                    return content
                  })()} 
                  className="text-sm"
                />
              </div>
            )}
            
            {/* Show sources for RAG mode */}
            {sources && sources.length > 0 && (
              <div className="mt-3 pt-3 border-t border-border/50">
                <div className="text-xs font-medium text-muted-foreground mb-2">
                  Sources:
                </div>
                <div className="space-y-1">
                  {sources.map((source, index) => (
                    <div key={source.id} className="text-xs text-muted-foreground">
                      {index + 1}. {source.metadata.filename || 'Unknown document'}
                    </div>
                  ))}
                </div>
              </div>
            )}
            
            {/* Show tools used for Agent mode */}
            {toolsUsed && toolsUsed.length > 0 && (
              <div className="mt-3 pt-3 border-t border-border/50">
                <div className="text-xs font-medium text-muted-foreground mb-2">
                  Tools used:
                </div>
                <div className="flex flex-wrap gap-1">
                  {toolsUsed.map((tool, index) => (
                    <span 
                      key={index}
                      className="inline-flex items-center px-2 py-1 rounded-md bg-muted text-xs"
                    >
                      {tool}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </CardContent>
        </Card>
        
        <div className="flex items-center gap-2 text-xs text-muted-foreground">
          <span>{new Date(message.timestamp).toLocaleTimeString()}</span>
          {message.metadata?.status && (
            <div className="flex items-center gap-1">
              {message.metadata.status === 'sent' && <CheckCircle className="w-3 h-3" />}
              {message.metadata.status === 'error' && <XCircle className="w-3 h-3 text-destructive" />}
              {message.metadata.status === 'sending' && <LoadingSpinner size="sm" />}
            </div>
          )}
        </div>
      </div>
      
      {isUser && (
        <div className="flex-shrink-0">
          <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center">
            <User className="w-4 h-4 text-primary" />
          </div>
        </div>
      )}
    </div>
  )
}

function TypingIndicator() {
  return (
    <div className="flex gap-3 p-4">
      <div className="flex-shrink-0">
        <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center">
          <Bot className="w-4 h-4 text-primary" />
        </div>
      </div>
      <Card className="bg-background shadow-sm">
        <CardContent className="p-3">
          <div className="flex items-center gap-1">
            <div className="flex space-x-1">
              <div className="w-2 h-2 bg-muted-foreground rounded-full animate-bounce [animation-delay:-0.3s]"></div>
              <div className="w-2 h-2 bg-muted-foreground rounded-full animate-bounce [animation-delay:-0.15s]"></div>
              <div className="w-2 h-2 bg-muted-foreground rounded-full animate-bounce"></div>
            </div>
            <span className="text-xs text-muted-foreground ml-2">Thinking...</span>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

export function ChatInterface({ 
  mode, 
  onSendMessage, 
  isLoading = false, 
  className,
  placeholder = "Type your message...",
  disabled = false
}: ChatInterfaceProps) {
  const [input, setInput] = useState('')
  const [isSending, setIsSending] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  
  const { conversations, isTyping } = useChatStore()
  const messages = conversations[mode] || []

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    if (messagesEndRef.current && typeof messagesEndRef.current.scrollIntoView === 'function') {
      messagesEndRef.current.scrollIntoView({ behavior: 'smooth' })
    }
  }, [messages, isTyping])

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
      textareaRef.current.style.height = `${textareaRef.current.scrollHeight}px`
    }
  }, [input])

  const handleSend = async () => {
    if (!input.trim() || isSending || disabled) return

    const messageText = input.trim()
    setInput('')
    setIsSending(true)

    try {
      await onSendMessage(messageText)
    } catch (error) {
      console.error('Failed to send message:', error)
      // Restore input on error
      setInput(messageText)
    } finally {
      setIsSending(false)
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const canSend = input.trim() && !isSending && !disabled && !isLoading

  return (
    <div className={cn('flex flex-col h-full overflow-hidden', className)}>
      {/* Messages area */}
      <div className="flex-1 overflow-hidden">
        <div className="h-full overflow-y-auto">
          {messages.length === 0 ? (
            <div className="flex items-center justify-center h-full min-h-[400px] p-4">
              <div className="text-center space-y-2">
                <Bot className="w-12 h-12 text-muted-foreground mx-auto" />
                <p className="text-muted-foreground">
                  Start a conversation in {mode} mode
                </p>
              </div>
            </div>
          ) : (
            <div className="space-y-0 min-h-full">
              {messages.map((message) => (
                <MessageItem
                  key={message.id}
                  message={message}
                  sources={message.metadata?.sources}
                  toolsUsed={message.metadata?.tools_used}
                />
              ))}
              {isTyping && <TypingIndicator />}
              <div ref={messagesEndRef} />
            </div>
          )}
        </div>
      </div>

      {/* Input area */}
      <div className="border-t bg-background p-4 flex-shrink-0">
        <div className="flex gap-2 items-end">
          <div className="flex-1">
            <Textarea
              ref={textareaRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={placeholder}
              disabled={disabled || isSending}
              className="min-h-[44px] max-h-32 resize-none"
              rows={1}
            />
          </div>
          <Button
            onClick={handleSend}
            disabled={!canSend}
            size="icon"
            className="h-11 w-11 flex-shrink-0"
          >
            {isSending ? (
              <LoadingSpinner size="sm" />
            ) : (
              <Send className="w-4 h-4" />
            )}
          </Button>
        </div>
        
        {isLoading && (
          <div className="flex items-center gap-2 mt-2 text-sm text-muted-foreground">
            <LoadingSpinner size="sm" />
            <span>Processing your request...</span>
          </div>
        )}
      </div>
    </div>
  )
}