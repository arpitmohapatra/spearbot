import { useState, useEffect, useMemo } from 'react'
import { useConfigStore } from '@/stores/configStore'
import { LLMConfig } from '@/types'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Eye, EyeOff, TestTube, Save, Loader2, CheckCircle, XCircle } from 'lucide-react'
import { 
  hasConfigurationChanged, 
  validateConfiguration,
  PROVIDER_VALIDATION_RULES 
} from '@/utils/configValidation'

export function LLMConfiguration() {
  const {
    llmConfig,
    isLoadingLLM,
    isTestingLLM,
    llmTestResult,
    loadLLMConfig,
    saveLLMConfig,
    testLLMConfig,
    resetLLMTestResult,
  } = useConfigStore()

  const [formData, setFormData] = useState<LLMConfig>({
    provider: 'azure_openai',
    api_key: '',
    endpoint: '',
    model_name: 'gpt-3.5-turbo',
    temperature: 0.7,
    max_tokens: 4000,
    timeout: 30,
  })

  const [showApiKey, setShowApiKey] = useState(false)

  // Load configuration on mount
  useEffect(() => {
    loadLLMConfig()
  }, [loadLLMConfig])

  // Update form when config loads
  useEffect(() => {
    if (llmConfig) {
      setFormData(llmConfig)
    }
  }, [llmConfig])

  // Compute validation and change state
  const validation = useMemo(() => {
    return validateConfiguration(formData)
  }, [formData])

  const isFormValid = validation.isValid

  const hasChanges = useMemo(() => {
    return hasConfigurationChanged(llmConfig, formData)
  }, [llmConfig, formData])

  const handleInputChange = (field: keyof LLMConfig, value: string | number) => {
    setFormData(prev => {
      const newData = { ...prev, [field]: value }
      
      // Apply provider-specific defaults when provider changes
      if (field === 'provider' && typeof value === 'string') {
        const rules = PROVIDER_VALIDATION_RULES[value]
        if (rules?.autoFillDefaults) {
          Object.entries(rules.autoFillDefaults).forEach(([key, defaultValue]) => {
            if (defaultValue !== undefined && (!prev[key as keyof LLMConfig] || prev[key as keyof LLMConfig] === '')) {
              (newData as any)[key] = defaultValue
            }
          })
        }
        
        // Adjust temperature limits based on provider
        if (value === 'anthropic') {
          newData.temperature = Math.min(newData.temperature, 1)
        } else {
          newData.temperature = Math.min(newData.temperature, 2)
        }
      }
      
      return newData
    })
    resetLLMTestResult()
  }

  const handleTest = async () => {
    await testLLMConfig(formData)
  }

  const handleSave = async () => {
    try {
      await saveLLMConfig(formData)
    } catch (error) {
      // Error is handled in the store
    }
  }

  // Compute save button state
  const canSave = useMemo(() => {
    return isFormValid && hasChanges && !isLoadingLLM && !isTestingLLM
  }, [isFormValid, hasChanges, isLoadingLLM, isTestingLLM])

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          LLM Configuration
          {llmConfig && (
            <Badge variant="secondary" className="text-xs">
              Configured
            </Badge>
          )}
        </CardTitle>
        <CardDescription>
          Configure your OpenAI-compatible LLM connection settings
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Provider */}
        <div className="space-y-2">
          <label className="text-sm font-medium">Provider</label>
          <Select
            value={formData.provider}
            onValueChange={(value) => handleInputChange('provider', value)}
          >
            <SelectTrigger>
              <SelectValue placeholder="Select a provider" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="openai">
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 bg-green-500 rounded-full flex items-center justify-center">
                    <span className="text-white text-xs font-bold">O</span>
                  </div>
                  OpenAI
                </div>
              </SelectItem>
              <SelectItem value="azure_openai">
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 bg-blue-500 rounded-full flex items-center justify-center">
                    <span className="text-white text-xs font-bold">A</span>
                  </div>
                  Azure OpenAI
                </div>
              </SelectItem>
              <SelectItem value="anthropic">
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 bg-orange-500 rounded-full flex items-center justify-center">
                    <span className="text-white text-xs font-bold">C</span>
                  </div>
                  Anthropic (Claude)
                </div>
              </SelectItem>
              <SelectItem value="openai_compatible">
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 bg-gray-500 rounded-full flex items-center justify-center">
                    <span className="text-white text-xs font-bold">?</span>
                  </div>
                  OpenAI Compatible
                </div>
              </SelectItem>
              <SelectItem value="other">
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 bg-purple-500 rounded-full flex items-center justify-center">
                    <span className="text-white text-xs font-bold">+</span>
                  </div>
                  Other
                </div>
              </SelectItem>
            </SelectContent>
          </Select>
        </div>

        {/* API Endpoint */}
        <div className="space-y-2">
          <label className="text-sm font-medium">
            {formData.provider === 'azure_openai' ? 'Azure Endpoint' : 
             formData.provider === 'anthropic' ? 'Anthropic API Base URL' :
             formData.provider === 'openai' ? 'OpenAI API Base URL' :
             'API Endpoint'}
            {PROVIDER_VALIDATION_RULES[formData.provider]?.requiredFields.includes('endpoint') && (
              <span className="text-red-500 ml-1">*</span>
            )}
          </label>
          <Input
            value={formData.endpoint}
            onChange={(e) => handleInputChange('endpoint', e.target.value)}
            placeholder={
              formData.provider === 'azure_openai' ? 'https://your-resource.openai.azure.com/' :
              formData.provider === 'anthropic' ? 'https://api.anthropic.com' :
              formData.provider === 'openai' ? 'https://api.openai.com/v1' :
              'https://your-api-endpoint.com'
            }
            type="url"
            className={validation.errors.endpoint ? 'border-red-500' : ''}
          />
          {validation.errors.endpoint && (
            <p className="text-xs text-red-600">{validation.errors.endpoint}</p>
          )}
          {!validation.errors.endpoint && formData.provider === 'azure_openai' && (
            <p className="text-xs text-muted-foreground">
              Your Azure OpenAI resource endpoint (without /openai/deployments/...)
            </p>
          )}
          {!validation.errors.endpoint && formData.provider === 'anthropic' && (
            <p className="text-xs text-muted-foreground">
              Usually https://api.anthropic.com for Anthropic's API
            </p>
          )}
          {!validation.errors.endpoint && formData.provider === 'openai' && (
            <p className="text-xs text-muted-foreground">
              Usually https://api.openai.com/v1 for OpenAI's API
            </p>
          )}
        </div>

        {/* API Key */}
        <div className="space-y-2">
          <label className="text-sm font-medium">
            {formData.provider === 'anthropic' ? 'Anthropic API Key' : 'API Key'}
            <span className="text-red-500 ml-1">*</span>
          </label>
          <div className="relative">
            <Input
              type={showApiKey ? 'text' : 'password'}
              value={formData.api_key}
              onChange={(e) => handleInputChange('api_key', e.target.value)}
              placeholder={
                formData.provider === 'azure_openai' ? 'Enter your Azure OpenAI API key' :
                formData.provider === 'anthropic' ? 'sk-ant-api03-...' :
                formData.provider === 'openai' ? 'sk-...' :
                'Enter your API key'
              }
              className={`pr-10 ${validation.errors.api_key ? 'border-red-500' : ''}`}
            />
            <Button
              type="button"
              variant="ghost"
              size="sm"
              className="absolute right-0 top-0 h-full px-3"
              onClick={() => setShowApiKey(!showApiKey)}
            >
              {showApiKey ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
            </Button>
          </div>
          {validation.errors.api_key && (
            <p className="text-xs text-red-600">{validation.errors.api_key}</p>
          )}
          {!validation.errors.api_key && formData.provider === 'azure_openai' && (
            <p className="text-xs text-muted-foreground">
              Found in Azure Portal → Your OpenAI Resource → Keys and Endpoint
            </p>
          )}
          {!validation.errors.api_key && formData.provider === 'anthropic' && (
            <p className="text-xs text-muted-foreground">
              Get your API key from the Anthropic Console at console.anthropic.com
            </p>
          )}
          {!validation.errors.api_key && formData.provider === 'openai' && (
            <p className="text-xs text-muted-foreground">
              Get your API key from platform.openai.com/api-keys
            </p>
          )}
        </div>

        {/* Model Name */}
        <div className="space-y-2">
          <label className="text-sm font-medium">
            {formData.provider === 'azure_openai' ? 'Deployment Name' : 'Model Name'}
            {PROVIDER_VALIDATION_RULES[formData.provider]?.requiredFields.includes('model_name') && (
              <span className="text-red-500 ml-1">*</span>
            )}
          </label>
          <Input
            value={formData.model_name}
            onChange={(e) => handleInputChange('model_name', e.target.value)}
            placeholder={
              formData.provider === 'azure_openai' ? 'your-deployment-name' :
              formData.provider === 'anthropic' ? 'claude-3-sonnet-20240229' :
              formData.provider === 'openai' ? 'gpt-4' :
              'model-name'
            }
            className={validation.errors.model_name ? 'border-red-500' : ''}
          />
          {validation.errors.model_name && (
            <p className="text-xs text-red-600">{validation.errors.model_name}</p>
          )}
          {!validation.errors.model_name && formData.provider === 'azure_openai' && (
            <p className="text-xs text-muted-foreground">
              The deployment name you created in Azure OpenAI Studio
            </p>
          )}
          {!validation.errors.model_name && formData.provider === 'anthropic' && (
            <div className="text-xs text-muted-foreground">
              <p>Popular models:</p>
              <ul className="list-disc list-inside mt-1 space-y-1">
                <li>claude-3-opus-20240229 (Most capable)</li>
                <li>claude-3-sonnet-20240229 (Balanced)</li>
                <li>claude-3-haiku-20240307 (Fast)</li>
              </ul>
            </div>
          )}
          {!validation.errors.model_name && formData.provider === 'openai' && (
            <div className="text-xs text-muted-foreground">
              <p>Popular models:</p>
              <ul className="list-disc list-inside mt-1 space-y-1">
                <li>gpt-4 (Most capable)</li>
                <li>gpt-3.5-turbo (Fast and cost-effective)</li>
                <li>gpt-4-turbo (Latest GPT-4 with larger context)</li>
              </ul>
            </div>
          )}
        </div>

        {/* Temperature */}
        <div className="space-y-2">
          <label className="text-sm font-medium">
            Temperature ({formData.temperature})
          </label>
          <Input
            type="range"
            min="0"
            max={formData.provider === 'anthropic' ? "1" : "2"}
            step="0.1"
            value={formData.temperature}
            onChange={(e) => handleInputChange('temperature', parseFloat(e.target.value))}
            className="w-full"
          />
          <div className="flex justify-between text-xs text-muted-foreground">
            <span>Focused (0)</span>
            {formData.provider === 'anthropic' ? (
              <span>Creative (1)</span>
            ) : (
              <>
                <span>Balanced (1)</span>
                <span>Creative (2)</span>
              </>
            )}
          </div>
        </div>

        {/* Max Tokens */}
        <div className="space-y-2">
          <label className="text-sm font-medium">Max Tokens</label>
          <Input
            type="number"
            min="1"
            max="32000"
            value={formData.max_tokens}
            onChange={(e) => handleInputChange('max_tokens', parseInt(e.target.value) || 4000)}
          />
        </div>

        {/* Timeout */}
        <div className="space-y-2">
          <label className="text-sm font-medium">Timeout (seconds)</label>
          <Input
            type="number"
            min="5"
            max="300"
            value={formData.timeout}
            onChange={(e) => handleInputChange('timeout', parseInt(e.target.value) || 30)}
          />
        </div>

        {/* Validation Status */}
        {!isFormValid && validation.missingFields.length > 0 && (
          <Alert className="border-yellow-200 bg-yellow-50">
            <AlertDescription className="text-yellow-800">
              Please fill in the required fields: {validation.missingFields.join(', ')}
            </AlertDescription>
          </Alert>
        )}

        {/* Test Result */}
        {llmTestResult && (
          <Alert className={llmTestResult.success ? 'border-green-200 bg-green-50' : 'border-red-200 bg-red-50'}>
            <div className="flex items-center gap-2">
              {llmTestResult.success ? (
                <CheckCircle className="h-4 w-4 text-green-600" />
              ) : (
                <XCircle className="h-4 w-4 text-red-600" />
              )}
              <AlertDescription className={llmTestResult.success ? 'text-green-800' : 'text-red-800'}>
                {llmTestResult.message}
              </AlertDescription>
            </div>
          </Alert>
        )}

        {/* Action Buttons */}
        <div className="flex gap-2 pt-4">
          <Button
            onClick={handleTest}
            disabled={!isFormValid || isTestingLLM || isLoadingLLM}
            variant="outline"
            className="flex items-center gap-2"
          >
            {isTestingLLM ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <TestTube className="h-4 w-4" />
            )}
            Test Connection
          </Button>
          
          <Button
            onClick={handleSave}
            disabled={!canSave}
            className="flex items-center gap-2"
          >
            {isLoadingLLM ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Save className="h-4 w-4" />
            )}
            Save Configuration
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}