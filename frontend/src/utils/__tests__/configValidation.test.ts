import { 
  deepEqual, 
  isValidConfiguration, 
  hasConfigurationChanged, 
  validateConfiguration,
  applyProviderDefaults,
  PROVIDER_VALIDATION_RULES 
} from '../configValidation'
import { LLMConfig } from '@/types'

describe('configValidation', () => {
  describe('deepEqual', () => {
    it('should return true for identical objects', () => {
      const obj1 = { a: 1, b: 'test' }
      const obj2 = { a: 1, b: 'test' }
      expect(deepEqual(obj1, obj2)).toBe(true)
    })

    it('should return true for objects with different property order', () => {
      const obj1 = { a: 1, b: 'test' }
      const obj2 = { b: 'test', a: 1 }
      expect(deepEqual(obj1, obj2)).toBe(true)
    })

    it('should return false for different objects', () => {
      const obj1 = { a: 1, b: 'test' }
      const obj2 = { a: 2, b: 'test' }
      expect(deepEqual(obj1, obj2)).toBe(false)
    })

    it('should handle null and undefined', () => {
      expect(deepEqual(null, null)).toBe(true)
      expect(deepEqual(undefined, undefined)).toBe(true)
      expect(deepEqual(null, undefined)).toBe(false)
    })
  })

  describe('isValidConfiguration', () => {
    it('should validate OpenAI configuration with only API key', () => {
      const config = {
        provider: 'openai',
        api_key: 'sk-test123',
        endpoint: 'https://api.openai.com/v1',
        model_name: 'gpt-4',
        temperature: 0.7,
        max_tokens: 4000,
        timeout: 30
      }
      expect(isValidConfiguration(config)).toBe(true)
    })

    it('should reject OpenAI configuration without API key', () => {
      const config = {
        provider: 'openai',
        api_key: '',
        endpoint: 'https://api.openai.com/v1',
        model_name: 'gpt-4',
        temperature: 0.7,
        max_tokens: 4000,
        timeout: 30
      }
      expect(isValidConfiguration(config)).toBe(false)
    })

    it('should validate Azure OpenAI configuration with required fields', () => {
      const config = {
        provider: 'azure_openai',
        api_key: 'test-key',
        endpoint: 'https://test.openai.azure.com',
        model_name: 'gpt-35-turbo',
        temperature: 0.7,
        max_tokens: 4000,
        timeout: 30
      }
      expect(isValidConfiguration(config)).toBe(true)
    })

    it('should reject Azure OpenAI configuration without endpoint', () => {
      const config = {
        provider: 'azure_openai',
        api_key: 'test-key',
        endpoint: '',
        model_name: 'gpt-35-turbo',
        temperature: 0.7,
        max_tokens: 4000,
        timeout: 30
      }
      expect(isValidConfiguration(config)).toBe(false)
    })

    it('should validate Anthropic configuration with only API key', () => {
      const config = {
        provider: 'anthropic',
        api_key: 'sk-ant-test123',
        endpoint: 'https://api.anthropic.com',
        model_name: 'claude-3-sonnet-20240229',
        temperature: 0.7,
        max_tokens: 4000,
        timeout: 30
      }
      expect(isValidConfiguration(config)).toBe(true)
    })
  })

  describe('hasConfigurationChanged', () => {
    const originalConfig: LLMConfig = {
      provider: 'openai',
      api_key: 'sk-test',
      endpoint: 'https://api.openai.com/v1',
      model_name: 'gpt-4',
      temperature: 0.7,
      max_tokens: 4000,
      timeout: 30
    }

    it('should detect changes in configuration', () => {
      const modifiedConfig = { ...originalConfig, temperature: 0.8 }
      expect(hasConfigurationChanged(originalConfig, modifiedConfig)).toBe(true)
    })

    it('should return false for identical configurations', () => {
      const sameConfig = { ...originalConfig }
      expect(hasConfigurationChanged(originalConfig, sameConfig)).toBe(false)
    })

    it('should return true when original is null', () => {
      expect(hasConfigurationChanged(null, originalConfig)).toBe(true)
    })
  })

  describe('validateConfiguration', () => {
    it('should return validation errors for missing required fields', () => {
      const config = {
        provider: 'azure_openai',
        api_key: '',
        endpoint: '',
        model_name: ''
      }
      const result = validateConfiguration(config)
      expect(result.isValid).toBe(false)
      expect(result.missingFields).toContain('api_key')
      expect(result.missingFields).toContain('endpoint')
      expect(result.missingFields).toContain('model_name')
    })

    it('should return valid for complete configuration', () => {
      const config = {
        provider: 'openai',
        api_key: 'sk-test123',
        endpoint: 'https://api.openai.com/v1',
        model_name: 'gpt-4',
        temperature: 0.7,
        max_tokens: 4000,
        timeout: 30
      }
      const result = validateConfiguration(config)
      expect(result.isValid).toBe(true)
      expect(result.missingFields).toHaveLength(0)
    })
  })

  describe('applyProviderDefaults', () => {
    it('should apply OpenAI defaults', () => {
      const config = { provider: 'openai', api_key: 'sk-test' }
      const result = applyProviderDefaults(config)
      expect(result.endpoint).toBe('https://api.openai.com/v1')
      expect(result.model_name).toBe('gpt-4')
    })

    it('should apply Anthropic defaults', () => {
      const config = { provider: 'anthropic', api_key: 'sk-ant-test' }
      const result = applyProviderDefaults(config)
      expect(result.endpoint).toBe('https://api.anthropic.com')
      expect(result.model_name).toBe('claude-3-sonnet-20240229')
    })

    it('should not override existing values', () => {
      const config = { 
        provider: 'openai', 
        api_key: 'sk-test',
        endpoint: 'https://custom.endpoint.com',
        model_name: 'custom-model'
      }
      const result = applyProviderDefaults(config)
      expect(result.endpoint).toBe('https://custom.endpoint.com')
      expect(result.model_name).toBe('custom-model')
    })
  })
})