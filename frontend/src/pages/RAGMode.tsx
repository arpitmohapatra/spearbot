import { useState, useEffect } from 'react'
import { FileText, Trash2, ChevronLeft, ChevronRight } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { ChatInterface } from '@/components/ChatInterface'
import { DocumentSelector } from '@/components/DocumentSelector'
import { ErrorDisplay } from '@/components/layout/ErrorDisplay'
import { useChatStore } from '@/stores/chatStore'
import { useDocumentStore } from '@/stores/documentStore'
import { useDocuments } from '@/hooks/useDocuments'
import { api } from '@/lib/api'
import { cn } from '@/lib/utils'

export function RAGMode() {
  const [error, setError] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [conversationId, setConversationId] = useState<string>()
  const [isDocumentPanelOpen, setIsDocumentPanelOpen] = useState(true)
  
  const { clearConversation, getConversation, addMessage } = useChatStore()
  const { documents: storeDocuments, selectedDocuments } = useDocumentStore()
  
  // Use the useDocuments hook to fetch documents
  const { 
    documents: fetchedDocuments, 
    isLoading: documentsLoading, 
    fetchDocuments 
  } = useDocuments({
    onError: (err) => setError(err.message)
  })

  // Fetch documents on component mount
  useEffect(() => {
    fetchDocuments()
  }, [fetchDocuments])

  // Use fetched documents as the primary source, fallback to store documents
  const documents = fetchedDocuments || storeDocuments || []
  
  // Safe access to documents and selectedDocuments with fallbacks
  const safeDocuments = documents || []
  const safeSelectedDocuments = selectedDocuments || []
  
  const conversation = getConversation('rag')
  const hasMessages = conversation.length > 0
  const readyDocuments = safeDocuments.filter(doc => doc.status === 'ready')
  const hasDocuments = readyDocuments.length > 0
  const hasSelectedDocuments = safeSelectedDocuments.length > 0

  // Remove auto-switching to give users full control over tabs

  const handleClearConversation = () => {
    clearConversation('rag')
    setConversationId(undefined)
    setError(null)
  }

  const handleSendMessage = async (message: string) => {
    if (!hasSelectedDocuments) {
      setError('Please select at least one document to chat with')
      return
    }

    try {
      setIsLoading(true)
      setError(null)
      
      // Add user message immediately
      const userMessage = {
        id: crypto.randomUUID(),
        role: 'user' as const,
        content: message,
        timestamp: new Date(),
        mode: 'rag' as const,
        metadata: { status: 'sent' }
      }
      addMessage('rag', userMessage)
      
      // Send to API with selected documents
      const response = await api.chat.rag(message, conversationId, safeSelectedDocuments)
      const responseData = response.data.data || response.data
      
      // Set conversation ID if not set
      if (!conversationId && responseData.conversation_id) {
        setConversationId(responseData.conversation_id)
      }
      
      // Extract and validate content - backend now handles no-content scenarios
      let content = ''
      if (responseData.message && typeof responseData.message === 'string') {
        content = responseData.message
      } else if (responseData.message && responseData.message.content) {
        content = String(responseData.message.content)
      } else if (responseData.content) {
        content = String(responseData.content)
      } else {
        content = "I'm sorry, I couldn't generate a response. Please try again or rephrase your question."
      }
      
      // Check if content is empty or just whitespace
      if (!content.trim()) {
        content = "I'm sorry, I couldn't generate a response. Please try again or rephrase your question."
      }
      
      // Add assistant response
      const assistantMessage = {
        id: crypto.randomUUID(),
        role: 'assistant' as const,
        content: content,
        timestamp: new Date(),
        mode: 'rag' as const,
        metadata: { 
          status: 'sent',
          sources: responseData.sources,
          processing_time: responseData.processing_time
        }
      }
      addMessage('rag', assistantMessage)
      
    } catch (error) {
      console.error('Failed to send message:', error)
      
      const errorMsg = error instanceof Error ? error.message : 'Failed to send message. Please try again.'
      setError(errorMsg)
      
      // Add error message
      const errorMessage = {
        id: crypto.randomUUID(),
        role: 'system' as const,
        content: `Error: ${errorMsg}`,
        timestamp: new Date(),
        mode: 'rag' as const,
        metadata: { status: 'error' }
      }
      addMessage('rag', errorMessage)
      
      throw error
    } finally {
      setIsLoading(false)
    }
  }

  // Remove the LLM configuration check for now to simplify debugging

  return (
    <div className="h-full flex flex-col overflow-hidden">
      {/* Header */}
      <div className="flex-shrink-0 pb-4">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold tracking-tight flex items-center gap-3">
              <FileText className="w-8 h-8" />
              RAG Mode
            </h1>
            <p className="text-muted-foreground mt-2">
              Chat with your documents using Retrieval-Augmented Generation
            </p>
          </div>
          <div className="flex items-center gap-2">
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
            <Button
              variant="outline"
              size="sm"
              onClick={() => setIsDocumentPanelOpen(!isDocumentPanelOpen)}
              className="flex items-center gap-2"
            >
              {isDocumentPanelOpen ? (
                <>
                  <ChevronLeft className="w-4 h-4" />
                  Hide Documents
                </>
              ) : (
                <>
                  <ChevronRight className="w-4 h-4" />
                  Show Documents
                </>
              )}
            </Button>
          </div>
        </div>
        
        {error && (
          <ErrorDisplay 
            error={error} 
            onDismiss={() => setError(null)}
            className="mt-4"
          />
        )}
      </div>

      {/* Main Content Area - Side by Side */}
      <div className="flex-1 flex gap-4 min-h-0 overflow-hidden">
        {/* Document Panel - Collapsible */}
        <div className={cn(
          "flex-shrink-0 transition-all duration-300 ease-in-out overflow-hidden",
          isDocumentPanelOpen ? "w-96" : "w-0"
        )}>
          <div className="w-96 h-full">
            <DocumentSelector 
              documents={safeDocuments}
              isLoading={documentsLoading}
              className="h-full"
            />
          </div>
        </div>

        {/* Chat Area */}
        <Card className="flex-1 min-h-0 overflow-hidden">
          <CardContent className="p-0 h-full">
            {!hasDocuments ? (
              <div className="h-full flex items-center justify-center p-6">
                <div className="text-center space-y-4">
                  <FileText className="w-16 h-16 text-muted-foreground mx-auto" />
                  <div>
                    <h3 className="text-lg font-medium">No Documents Available</h3>
                    <p className="text-muted-foreground mt-1">
                      Upload documents to start using RAG mode
                    </p>
                  </div>
                  {!isDocumentPanelOpen && (
                    <Button 
                      variant="outline"
                      onClick={() => setIsDocumentPanelOpen(true)}
                      className="mt-4"
                    >
                      Show Document Panel
                    </Button>
                  )}
                </div>
              </div>
            ) : !hasSelectedDocuments ? (
              <div className="h-full flex items-center justify-center p-6">
                <div className="text-center space-y-4">
                  <FileText className="w-12 h-12 text-muted-foreground mx-auto" />
                  <div>
                    <h3 className="text-lg font-medium">Select Documents to Chat</h3>
                    <p className="text-muted-foreground mt-1">
                      {isDocumentPanelOpen 
                        ? "Choose documents from the panel to start chatting"
                        : "Open the document panel to select documents"
                      }
                    </p>
                  </div>
                  {!isDocumentPanelOpen && (
                    <Button 
                      variant="outline"
                      onClick={() => setIsDocumentPanelOpen(true)}
                      className="mt-4"
                    >
                      Show Document Panel
                    </Button>
                  )}
                </div>
              </div>
            ) : (
              <div className="h-full flex flex-col">
                {/* Chat Header with Selection Info */}
                <div className="flex-shrink-0 px-6 py-3 border-b bg-muted/30">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2 text-sm text-muted-foreground">
                      <FileText className="w-4 h-4" />
                      <span>
                        Chatting with {safeSelectedDocuments.length} document{safeSelectedDocuments.length > 1 ? 's' : ''}
                      </span>
                    </div>
                    {!isDocumentPanelOpen && (
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => setIsDocumentPanelOpen(true)}
                        className="text-xs"
                      >
                        Change Selection
                      </Button>
                    )}
                  </div>
                </div>
                
                {/* Chat Interface */}
                <div className="flex-1 min-h-0">
                  <ChatInterface
                    mode="rag"
                    onSendMessage={handleSendMessage}
                    isLoading={isLoading}
                    placeholder={`Ask questions about your ${safeSelectedDocuments.length} selected document${safeSelectedDocuments.length > 1 ? 's' : ''}...`}
                    className="h-full"
                  />
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}