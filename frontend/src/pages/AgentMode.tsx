import { useState } from 'react'
import { Settings, Wrench, CheckCircle, XCircle, Zap } from 'lucide-react'
import { ChatInterface } from '@/components/ChatInterface'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { LoadingSpinner } from '@/components/ui/loading'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Checkbox } from '@/components/ui/checkbox'
import { useChatStore } from '@/stores/chatStore'
import { useApi } from '@/hooks/useApi'
import { api } from '@/lib/api'
import { MCPTool, ToolExecution } from '@/types'
import { cn } from '@/lib/utils'

interface ToolCardProps {
  tool: MCPTool
  isSelected: boolean
  onToggle: (toolName: string) => void
  isAvailable: boolean
}

function ToolCard({ tool, isSelected, onToggle, isAvailable }: ToolCardProps) {
  return (
    <Card className={cn(
      'cursor-pointer transition-colors',
      isSelected ? 'ring-2 ring-primary' : '',
      !isAvailable ? 'opacity-50' : ''
    )}>
      <CardContent className="p-4">
        <div className="flex items-start gap-3">
          <Checkbox
            checked={isSelected}
            onCheckedChange={() => onToggle(tool.name)}
            disabled={!isAvailable}
          />
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-1">
              <Wrench className="w-4 h-4 text-primary" />
              <h4 className="font-medium text-sm truncate">{tool.name}</h4>
              <Badge variant={isAvailable ? "default" : "secondary"} className="text-xs">
                {tool.server_name}
              </Badge>
            </div>
            <p className="text-xs text-muted-foreground mb-2 line-clamp-2">
              {tool.description}
            </p>
            {Object.keys(tool.parameters).length > 0 && (
              <div className="text-xs text-muted-foreground">
                Parameters: {Object.keys(tool.parameters).join(', ')}
              </div>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

interface ToolExecutionIndicatorProps {
  executions: ToolExecution[]
}

function ToolExecutionIndicator({ executions }: ToolExecutionIndicatorProps) {
  if (executions.length === 0) return null

  return (
    <Card className="mb-4">
      <CardHeader className="pb-3">
        <CardTitle className="text-sm flex items-center gap-2">
          <Zap className="w-4 h-4" />
          Tool Executions
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-2">
        {executions.map((execution, index) => (
          <div key={index} className="flex items-center gap-3 p-2 rounded-md bg-muted/50">
            <div className="flex-shrink-0">
              {execution.success ? (
                <CheckCircle className="w-4 h-4 text-green-500" />
              ) : (
                <XCircle className="w-4 h-4 text-red-500" />
              )}
            </div>
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2">
                <span className="font-medium text-sm">{execution.tool_name}</span>
                <Badge variant="outline" className="text-xs">
                  {execution.execution_time.toFixed(2)}s
                </Badge>
              </div>
              {execution.error && (
                <p className="text-xs text-red-500 mt-1">{execution.error}</p>
              )}
            </div>
          </div>
        ))}
      </CardContent>
    </Card>
  )
}

export function AgentMode() {
  const [selectedTools, setSelectedTools] = useState<string[]>([])
  const [maxToolCalls, setMaxToolCalls] = useState(5)
  const [conversationId, setConversationId] = useState<string>()
  const [toolExecutions, setToolExecutions] = useState<ToolExecution[]>([])
  
  const { addMessage } = useChatStore()
  
  // Fetch available tools
  const { 
    data: toolsData, 
    isLoading: toolsLoading, 
    error: toolsError,
    refetch: refetchTools 
  } = useApi(
    ['agent-tools'],
    () => api.agent.getTools(),
    {
      select: (response) => response.data as MCPTool[],
      staleTime: 30000, // 30 seconds
    }
  )

  // Validate tool availability
  const { 
    data: toolValidation,
    refetch: validateTools 
  } = useApi(
    ['agent-tools-validation', selectedTools],
    () => selectedTools.length > 0 ? api.agent.validateTools(selectedTools) : Promise.resolve({ data: {} }),
    {
      select: (response) => response.data as Record<string, boolean>,
      enabled: selectedTools.length > 0,
    }
  )

  const availableTools = toolsData || []
  const toolAvailability = toolValidation || {}

  const handleToolToggle = (toolName: string) => {
    setSelectedTools(prev => 
      prev.includes(toolName) 
        ? prev.filter(t => t !== toolName)
        : [...prev, toolName]
    )
  }

  const [isLoading, setIsLoading] = useState(false)

  const handleSendMessage = async (message: string) => {
    try {
      setIsLoading(true)
      // Clear previous tool executions
      setToolExecutions([])
      
      const response = await api.chat.agent(
        message, 
        conversationId, 
        selectedTools.length > 0 ? selectedTools : undefined,
        maxToolCalls
      )
      
      // Extract tool executions from response metadata
      const responseData = response.data
      if (responseData.message?.metadata?.tool_results) {
        setToolExecutions(responseData.message.metadata.tool_results)
      }
      
      // Set conversation ID if not set
      if (!conversationId && responseData.conversation_id) {
        setConversationId(responseData.conversation_id)
      }
      
      // Update chat store with user message
      const userMessage = {
        id: crypto.randomUUID(),
        role: 'user' as const,
        content: message,
        timestamp: new Date(),
        mode: 'agent' as const,
        metadata: { status: 'sent' }
      }
      addMessage('agent', userMessage)
      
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
        content = "I encountered an issue while processing your request. The tools may not have returned the expected information. Please try rephrasing your question or try a different approach."
      } else {
        content = "I'm sorry, I couldn't generate a response. Please try again or rephrase your question."
      }
      
      // Check if content is empty or just whitespace
      if (!content.trim()) {
        content = "I couldn't complete your request. The available tools may not have the necessary information or capabilities for this task."
      }

      // Add assistant response
      const assistantMessage = {
        id: crypto.randomUUID(),
        role: 'assistant' as const,
        content: content,
        timestamp: new Date(),
        mode: 'agent' as const,
        metadata: { 
          status: 'sent',
          tool_results: responseData.message?.metadata?.tool_results 
        }
      }
      addMessage('agent', assistantMessage)
      
    } catch (error) {
      console.error('Failed to send agent message:', error)
      throw error
    } finally {
      setIsLoading(false)
    }
  }

  const handleSelectAllTools = () => {
    if (selectedTools.length === availableTools.length) {
      setSelectedTools([])
    } else {
      setSelectedTools(availableTools.map(tool => tool.name))
    }
  }

  const handleRefreshTools = () => {
    refetchTools()
    if (selectedTools.length > 0) {
      validateTools()
    }
  }

  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="border-b bg-background p-4 flex-shrink-0">
        <h1 className="text-2xl font-bold">Agent Mode</h1>
        <p className="text-muted-foreground">Autonomous task execution with MCP integration</p>
      </div>
      
      {/* Main Content */}
      <div className="flex-1 grid grid-cols-1 lg:grid-cols-4 gap-6 p-6 min-h-0">
        {/* Chat Interface */}
        <div className="lg:col-span-3 flex flex-col min-h-0">
          <ToolExecutionIndicator executions={toolExecutions} />
          
          <div className="flex-1 min-h-0">
            <ChatInterface
              mode="agent"
              onSendMessage={handleSendMessage}
              isLoading={isLoading}
              placeholder="Describe the task you want me to complete..."
              className="flex-1 min-h-0"
            />
          </div>
        </div>

        {/* Tools Panel */}
        <div className="lg:col-span-1 min-h-0">
          <Tabs defaultValue="tools" className="h-full flex flex-col">
            <TabsList className="grid w-full grid-cols-2 flex-shrink-0">
              <TabsTrigger value="tools">Tools</TabsTrigger>
              <TabsTrigger value="settings">Settings</TabsTrigger>
            </TabsList>
            
            <TabsContent value="tools" className="flex-1 flex flex-col space-y-4 min-h-0">
              <Card>
                <CardHeader className="pb-3">
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-sm">Available Tools</CardTitle>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={handleRefreshTools}
                      disabled={toolsLoading}
                    >
                      {toolsLoading ? (
                        <LoadingSpinner size="sm" />
                      ) : (
                        <Settings className="w-4 h-4" />
                      )}
                    </Button>
                  </div>
                </CardHeader>
                <CardContent className="space-y-3">
                  {toolsError ? (
                    <div className="text-center py-4">
                      <XCircle className="w-8 h-8 text-red-500 mx-auto mb-2" />
                      <p className="text-sm text-muted-foreground">
                        Failed to load tools
                      </p>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={handleRefreshTools}
                        className="mt-2"
                      >
                        Retry
                      </Button>
                    </div>
                  ) : toolsLoading ? (
                    <div className="text-center py-4">
                      <LoadingSpinner />
                      <p className="text-sm text-muted-foreground mt-2">
                        Loading tools...
                      </p>
                    </div>
                  ) : availableTools.length === 0 ? (
                    <div className="text-center py-4">
                      <Wrench className="w-8 h-8 text-muted-foreground mx-auto mb-2" />
                      <p className="text-sm text-muted-foreground">
                        No tools available
                      </p>
                      <p className="text-xs text-muted-foreground mt-1">
                        Configure MCP servers in settings
                      </p>
                    </div>
                  ) : (
                    <>
                      <div className="flex items-center justify-between">
                        <span className="text-sm text-muted-foreground">
                          {selectedTools.length} of {availableTools.length} selected
                        </span>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={handleSelectAllTools}
                        >
                          {selectedTools.length === availableTools.length ? 'None' : 'All'}
                        </Button>
                      </div>
                      
                      <div className="space-y-2 max-h-96 overflow-y-auto">
                        {availableTools.map((tool) => (
                          <ToolCard
                            key={tool.name}
                            tool={tool}
                            isSelected={selectedTools.includes(tool.name)}
                            onToggle={handleToolToggle}
                            isAvailable={toolAvailability[tool.name] !== false}
                          />
                        ))}
                      </div>
                    </>
                  )}
                </CardContent>
              </Card>
            </TabsContent>
            
            <TabsContent value="settings" className="flex-1 space-y-4">
              <Card>
                <CardHeader className="pb-3">
                  <CardTitle className="text-sm">Agent Settings</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div>
                    <label className="text-sm font-medium">Max Tool Calls</label>
                    <p className="text-xs text-muted-foreground mb-2">
                      Maximum number of tools the agent can use per task
                    </p>
                    <select
                      value={maxToolCalls}
                      onChange={(e) => setMaxToolCalls(Number(e.target.value))}
                      className="w-full p-2 border rounded-md text-sm"
                    >
                      <option value={1}>1</option>
                      <option value={3}>3</option>
                      <option value={5}>5</option>
                      <option value={10}>10</option>
                    </select>
                  </div>
                  
                  <div>
                    <label className="text-sm font-medium">Conversation</label>
                    <p className="text-xs text-muted-foreground mb-2">
                      Current conversation ID
                    </p>
                    <div className="p-2 bg-muted rounded-md text-xs font-mono">
                      {conversationId || 'New conversation'}
                    </div>
                  </div>
                  
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      setConversationId(undefined)
                      setToolExecutions([])
                    }}
                    className="w-full"
                  >
                    New Conversation
                  </Button>
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>
        </div>
      </div>
    </div>
  )
}