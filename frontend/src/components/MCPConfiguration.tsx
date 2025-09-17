import { useState, useEffect } from 'react'
import { useConfigStore } from '@/stores/configStore'
import { MCPConfig, MCPServerConfig } from '@/types'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Checkbox } from '@/components/ui/checkbox'
import { 
  Plus, 
  Trash2, 
  Save, 
  Loader2, 
  CheckCircle, 
  XCircle, 
  Server,
  Globe,
  Terminal,
  Settings
} from 'lucide-react'

export function MCPConfiguration() {
  const {
    mcpConfig,
    isMCPConfigured,
    isLoadingMCP,
    loadMCPConfig,
    saveMCPConfig,
  } = useConfigStore()

  const [formData, setFormData] = useState<MCPConfig>({
    servers: {}
  })

  const [hasChanges, setHasChanges] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)

  // Load configuration on mount
  useEffect(() => {
    loadMCPConfig()
  }, [loadMCPConfig])

  // Update form when config loads
  useEffect(() => {
    if (mcpConfig) {
      setFormData(mcpConfig)
      setHasChanges(false)
    }
  }, [mcpConfig])

  // Track changes
  useEffect(() => {
    if (mcpConfig) {
      const hasChanged = JSON.stringify(formData) !== JSON.stringify(mcpConfig)
      setHasChanges(hasChanged)
    }
  }, [formData, mcpConfig])

  const addServer = () => {
    const serverName = `server-${Date.now()}`
    const newServer: MCPServerConfig = {
      name: serverName,
      type: 'http',
      url: '',
      enabled: true
    }

    setFormData(prev => ({
      ...prev,
      servers: {
        ...prev.servers,
        [serverName]: newServer
      }
    }))
    setError(null)
    setSuccess(null)
  }

  const removeServer = (serverName: string) => {
    setFormData(prev => {
      const newServers = { ...prev.servers }
      delete newServers[serverName]
      return {
        ...prev,
        servers: newServers
      }
    })
    setError(null)
    setSuccess(null)
  }

  const updateServer = (serverName: string, updates: Partial<MCPServerConfig>) => {
    setFormData(prev => ({
      ...prev,
      servers: {
        ...prev.servers,
        [serverName]: {
          ...prev.servers[serverName],
          ...updates
        }
      }
    }))
    setError(null)
    setSuccess(null)
  }

  const updateServerName = (oldName: string, newName: string) => {
    if (oldName === newName) return
    
    setFormData(prev => {
      const newServers = { ...prev.servers }
      const serverConfig = { ...newServers[oldName], name: newName }
      delete newServers[oldName]
      newServers[newName] = serverConfig
      
      return {
        ...prev,
        servers: newServers
      }
    })
    setError(null)
    setSuccess(null)
  }

  const addEnvironmentVariable = (serverName: string) => {
    updateServer(serverName, {
      env: {
        ...formData.servers[serverName].env,
        '': ''
      }
    })
  }

  const updateEnvironmentVariable = (serverName: string, oldKey: string, newKey: string, value: string) => {
    const server = formData.servers[serverName]
    const newEnv = { ...server.env }
    
    if (oldKey !== newKey) {
      delete newEnv[oldKey]
    }
    newEnv[newKey] = value
    
    updateServer(serverName, { env: newEnv })
  }

  const removeEnvironmentVariable = (serverName: string, key: string) => {
    const server = formData.servers[serverName]
    const newEnv = { ...server.env }
    delete newEnv[key]
    
    updateServer(serverName, { env: newEnv })
  }

  const addArgument = (serverName: string) => {
    const server = formData.servers[serverName]
    updateServer(serverName, {
      args: [...(server.args || []), '']
    })
  }

  const updateArgument = (serverName: string, index: number, value: string) => {
    const server = formData.servers[serverName]
    const newArgs = [...(server.args || [])]
    newArgs[index] = value
    
    updateServer(serverName, { args: newArgs })
  }

  const removeArgument = (serverName: string, index: number) => {
    const server = formData.servers[serverName]
    const newArgs = [...(server.args || [])]
    newArgs.splice(index, 1)
    
    updateServer(serverName, { args: newArgs })
  }

  const handleSave = async () => {
    try {
      setError(null)
      await saveMCPConfig(formData)
      setSuccess('MCP configuration saved successfully')
      setHasChanges(false)
    } catch (err: any) {
      setError(err.message || 'Failed to save MCP configuration')
    }
  }

  const serverNames = Object.keys(formData.servers)
  const enabledServers = serverNames.filter(name => formData.servers[name].enabled)

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Server className="w-5 h-5" />
          MCP Server Configuration
          {isMCPConfigured && (
            <Badge variant="secondary" className="text-xs">
              {enabledServers.length} Active
            </Badge>
          )}
        </CardTitle>
        <CardDescription>
          Configure Model Context Protocol servers for Agent mode capabilities
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Status Messages */}
        {error && (
          <Alert className="border-red-200 bg-red-50">
            <XCircle className="h-4 w-4 text-red-600" />
            <AlertDescription className="text-red-800">
              {error}
            </AlertDescription>
          </Alert>
        )}

        {success && (
          <Alert className="border-green-200 bg-green-50">
            <CheckCircle className="h-4 w-4 text-green-600" />
            <AlertDescription className="text-green-800">
              {success}
            </AlertDescription>
          </Alert>
        )}

        {/* Server List */}
        <div className="space-y-4">
          {serverNames.length === 0 ? (
            <div className="text-center py-8 space-y-4">
              <Settings className="w-12 h-12 text-muted-foreground mx-auto" />
              <div>
                <h3 className="text-lg font-medium">No MCP Servers Configured</h3>
                <p className="text-muted-foreground mt-1">
                  Add MCP servers to enable Agent mode capabilities
                </p>
              </div>
            </div>
          ) : (
            serverNames.map((serverName) => {
              const server = formData.servers[serverName]
              return (
                <Card key={serverName} className="border-l-4 border-l-blue-500">
                  <CardHeader className="pb-3">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        {server.type === 'http' ? (
                          <Globe className="w-5 h-5 text-blue-600" />
                        ) : (
                          <Terminal className="w-5 h-5 text-green-600" />
                        )}
                        <div className="flex items-center gap-2">
                          <Input
                            value={server.name}
                            onChange={(e) => updateServerName(serverName, e.target.value)}
                            className="font-medium"
                            placeholder="Server name"
                          />
                          <Badge variant={server.enabled ? "default" : "secondary"}>
                            {server.enabled ? "Enabled" : "Disabled"}
                          </Badge>
                        </div>
                      </div>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => removeServer(serverName)}
                        className="text-red-600 hover:text-red-700 hover:bg-red-50"
                      >
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    {/* Server Type */}
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Server Type</label>
                      <div className="flex gap-4">
                        <label className="flex items-center gap-2">
                          <input
                            type="radio"
                            name={`type-${serverName}`}
                            checked={server.type === 'http'}
                            onChange={() => updateServer(serverName, { type: 'http', command: undefined, args: undefined })}
                          />
                          <Globe className="w-4 h-4" />
                          HTTP Server
                        </label>
                        <label className="flex items-center gap-2">
                          <input
                            type="radio"
                            name={`type-${serverName}`}
                            checked={server.type === 'command'}
                            onChange={() => updateServer(serverName, { type: 'command', url: undefined })}
                          />
                          <Terminal className="w-4 h-4" />
                          Command
                        </label>
                      </div>
                    </div>

                    {/* HTTP Server Configuration */}
                    {server.type === 'http' && (
                      <div className="space-y-2">
                        <label className="text-sm font-medium">Server URL</label>
                        <Input
                          value={server.url || ''}
                          onChange={(e) => updateServer(serverName, { url: e.target.value })}
                          placeholder="http://localhost:3001"
                          type="url"
                        />
                      </div>
                    )}

                    {/* Command Configuration */}
                    {server.type === 'command' && (
                      <>
                        <div className="space-y-2">
                          <label className="text-sm font-medium">Command</label>
                          <Input
                            value={server.command || ''}
                            onChange={(e) => updateServer(serverName, { command: e.target.value })}
                            placeholder="uvx"
                          />
                        </div>

                        {/* Arguments */}
                        <div className="space-y-2">
                          <div className="flex items-center justify-between">
                            <label className="text-sm font-medium">Arguments</label>
                            <Button
                              type="button"
                              variant="outline"
                              size="sm"
                              onClick={() => addArgument(serverName)}
                            >
                              <Plus className="w-4 h-4 mr-1" />
                              Add Argument
                            </Button>
                          </div>
                          {server.args?.map((arg, index) => (
                            <div key={index} className="flex gap-2">
                              <Input
                                value={arg}
                                onChange={(e) => updateArgument(serverName, index, e.target.value)}
                                placeholder="argument"
                              />
                              <Button
                                type="button"
                                variant="ghost"
                                size="sm"
                                onClick={() => removeArgument(serverName, index)}
                                className="text-red-600"
                              >
                                <Trash2 className="w-4 h-4" />
                              </Button>
                            </div>
                          ))}
                        </div>
                      </>
                    )}

                    {/* Environment Variables */}
                    <div className="space-y-2">
                      <div className="flex items-center justify-between">
                        <label className="text-sm font-medium">Environment Variables</label>
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          onClick={() => addEnvironmentVariable(serverName)}
                        >
                          <Plus className="w-4 h-4 mr-1" />
                          Add Variable
                        </Button>
                      </div>
                      {Object.entries(server.env || {}).map(([key, value]) => (
                        <div key={key} className="flex gap-2">
                          <Input
                            value={key}
                            onChange={(e) => updateEnvironmentVariable(serverName, key, e.target.value, value)}
                            placeholder="VARIABLE_NAME"
                            className="flex-1"
                          />
                          <Input
                            value={value}
                            onChange={(e) => updateEnvironmentVariable(serverName, key, key, e.target.value)}
                            placeholder="value"
                            className="flex-1"
                          />
                          <Button
                            type="button"
                            variant="ghost"
                            size="sm"
                            onClick={() => removeEnvironmentVariable(serverName, key)}
                            className="text-red-600"
                          >
                            <Trash2 className="w-4 h-4" />
                          </Button>
                        </div>
                      ))}
                    </div>

                    {/* Enabled Toggle */}
                    <div className="flex items-center space-x-2">
                      <Checkbox
                        id={`enabled-${serverName}`}
                        checked={server.enabled}
                        onCheckedChange={(checked) => updateServer(serverName, { enabled: !!checked })}
                      />
                      <label
                        htmlFor={`enabled-${serverName}`}
                        className="text-sm font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70"
                      >
                        Enable this server
                      </label>
                    </div>
                  </CardContent>
                </Card>
              )
            })
          )}
        </div>

        {/* Action Buttons */}
        <div className="flex gap-2 pt-4">
          <Button
            onClick={addServer}
            variant="outline"
            className="flex items-center gap-2"
          >
            <Plus className="w-4 h-4" />
            Add Server
          </Button>
          
          <Button
            onClick={handleSave}
            disabled={!hasChanges || isLoadingMCP}
            className="flex items-center gap-2"
          >
            {isLoadingMCP ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Save className="w-4 h-4" />
            )}
            Save Configuration
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}