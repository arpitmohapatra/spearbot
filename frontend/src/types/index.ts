// Chat types
export interface Message {
  id: string
  role: 'user' | 'assistant' | 'system'
  content: string
  timestamp: Date
  mode: 'ask' | 'rag' | 'agent'
  metadata?: Record<string, any>
}

export interface ChatResponse {
  message: Message
  sources?: DocumentChunk[]
  tools_used?: string[]
  processing_time: number
}

// Document types
export interface DocumentMetadata {
  id: string
  filename: string
  file_type: string
  size: number
  upload_date: Date
  chunk_count: number
  status: 'processing' | 'ready' | 'error'
}

export interface DocumentChunk {
  id: string
  document_id: string
  content: string
  metadata: Record<string, any>
  embedding?: number[]
}

// Configuration types
export interface LLMConfig {
  provider: string
  api_key: string
  endpoint: string
  model_name: string
  temperature: number
  max_tokens: number
  timeout: number
}

export interface MCPServerConfig {
  name: string
  type: 'http' | 'command'
  url?: string
  command?: string
  args?: string[]
  env?: Record<string, string>
  enabled: boolean
}

export interface MCPConfig {
  servers: Record<string, MCPServerConfig>
}

// Agent mode types
export interface MCPTool {
  name: string
  description: string
  parameters: Record<string, any>
  server_name: string
}

export interface ToolExecution {
  tool_name: string
  success: boolean
  execution_time: number
  result?: any
  error?: string
}

export interface AgentTaskProgress {
  step: string
  status: 'pending' | 'running' | 'completed' | 'failed'
  tool_calls?: ToolExecution[]
  timestamp: Date
}

// UI State types
export type ChatMode = 'ask' | 'rag' | 'agent'

export interface AppState {
  currentMode: ChatMode
  isLoading: boolean
  error: string | null
}

export interface ChatState {
  conversations: Record<ChatMode, Message[]>
  isTyping: boolean
  currentInput: string
}

export interface DocumentState {
  documents: DocumentMetadata[]
  selectedDocuments: string[]
  uploadProgress: number
  isUploading: boolean
}

export interface ConfigState {
  llmConfig: LLMConfig | null
  mcpConfig: MCPConfig | null
  isConfigured: boolean
}