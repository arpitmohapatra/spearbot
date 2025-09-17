import { create } from 'zustand'
import { LLMConfig, MCPConfig } from '@/types'
import { api } from '@/lib/api'

interface ConfigState {
  // LLM Configuration
  llmConfig: LLMConfig | null
  isLLMConfigured: boolean
  isLoadingLLM: boolean
  isTestingLLM: boolean
  llmTestResult: { success: boolean; message: string } | null
  
  // MCP Configuration
  mcpConfig: MCPConfig | null
  isMCPConfigured: boolean
  isLoadingMCP: boolean
  
  // Actions
  loadLLMConfig: () => Promise<void>
  saveLLMConfig: (config: LLMConfig) => Promise<void>
  testLLMConfig: (config: LLMConfig) => Promise<boolean>
  loadMCPConfig: () => Promise<void>
  saveMCPConfig: (config: MCPConfig) => Promise<void>
  resetLLMTestResult: () => void
}

export const useConfigStore = create<ConfigState>((set) => ({
  // Initial state
  llmConfig: null,
  isLLMConfigured: false,
  isLoadingLLM: false,
  isTestingLLM: false,
  llmTestResult: null,
  mcpConfig: null,
  isMCPConfigured: false,
  isLoadingMCP: false,

  // LLM Configuration actions
  loadLLMConfig: async () => {
    set({ isLoadingLLM: true })
    try {
      const response = await api.config.llm.get()
      const config = response.data.data?.config
      set({
        llmConfig: config,
        isLLMConfigured: !!config,
        isLoadingLLM: false,
      })
    } catch (error) {
      console.error('Failed to load LLM config:', error)
      set({
        llmConfig: null,
        isLLMConfigured: false,
        isLoadingLLM: false,
      })
    }
  },

  saveLLMConfig: async (config: LLMConfig) => {
    set({ isLoadingLLM: true })
    try {
      await api.config.llm.update(config)
      set({
        llmConfig: config,
        isLLMConfigured: true,
        isLoadingLLM: false,
        llmTestResult: { success: true, message: 'Configuration saved successfully' },
      })
    } catch (error: any) {
      console.error('Failed to save LLM config:', error)
      set({
        isLoadingLLM: false,
        llmTestResult: { success: false, message: error.message || 'Failed to save configuration' },
      })
      throw error
    }
  },

  testLLMConfig: async (config: LLMConfig) => {
    set({ isTestingLLM: true, llmTestResult: null })
    try {
      const response = await api.config.llm.test(config)
      const success = response.data.success
      const message = response.data.message || 'Connection test successful'
      
      set({
        isTestingLLM: false,
        llmTestResult: { success, message },
      })
      
      return success
    } catch (error: any) {
      console.error('LLM config test failed:', error)
      const message = error.message || 'Connection test failed'
      set({
        isTestingLLM: false,
        llmTestResult: { success: false, message },
      })
      return false
    }
  },

  resetLLMTestResult: () => {
    set({ llmTestResult: null })
  },

  // MCP Configuration actions
  loadMCPConfig: async () => {
    set({ isLoadingMCP: true })
    try {
      const response = await api.config.mcp.get()
      const config = response.data.data?.config
      set({
        mcpConfig: config,
        isMCPConfigured: !!config && Object.keys(config.servers || {}).length > 0,
        isLoadingMCP: false,
      })
    } catch (error) {
      console.error('Failed to load MCP config:', error)
      set({
        mcpConfig: null,
        isMCPConfigured: false,
        isLoadingMCP: false,
      })
    }
  },

  saveMCPConfig: async (config: MCPConfig) => {
    set({ isLoadingMCP: true })
    try {
      await api.config.mcp.update(config)
      set({
        mcpConfig: config,
        isMCPConfigured: Object.keys(config.servers || {}).length > 0,
        isLoadingMCP: false,
      })
    } catch (error: any) {
      console.error('Failed to save MCP config:', error)
      set({ isLoadingMCP: false })
      throw error
    }
  },
}))