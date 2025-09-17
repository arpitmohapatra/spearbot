import { LLMConfig } from '@/types'

// Provider-specific validation rules
export interface ProviderValidationRules {
  requiredFields: (keyof LLMConfig)[]
  optionalFields: (keyof LLMConfig)[]
  autoFillDefaults: Partial<LLMConfig>
}

export const PROVIDER_VALIDATION_RULES: Record<string, ProviderValidationRules> = {
  openai: {
    requiredFields: ['api_key'],
    optionalFields: ['endpoint', 'model_name', 'temperature', 'max_tokens', 'timeout'],
    autoFillDefaults: {
      endpoint: 'https://api.openai.com/v1',
      model_name: 'gpt-4'
    }
  },
  azure_openai: {
    requiredFields: ['api_key', 'endpoint', 'model_name'],
    optionalFields: ['temperature', 'max_tokens', 'timeout'],
    autoFillDefaults: {}
  },
  anthropic: {
    requiredFields: ['api_key'],
    optionalFields: ['endpoint', 'model_name', 'temperature', 'max_tokens', 'timeout'],
    autoFillDefaults: {
      endpoint: 'https://api.anthropic.com',
      model_name: 'claude-3-sonnet-20240229'
    }
  },
  openai_compatible: {
    requiredFields: ['api_key', 'endpoint', 'model_name'],
    optionalFields: ['temperature', 'max_tokens', 'timeout'],
    autoFillDefaults: {
      model_name: 'gpt-3.5-turbo'
    }
  },
  other: {
    requiredFields: ['api_key', 'endpoint', 'model_name'],
    optionalFields: ['temperature', 'max_tokens', 'timeout'],
    autoFillDefaults: {}
  }
}

/**
 * Deep comparison utility that handles nested objects and ignores property ordering
 */
export function deepEqual(obj1: any, obj2: any): boolean {
  if (obj1 === obj2) {
    return true
  }

  if (obj1 == null || obj2 == null) {
    return obj1 === obj2
  }

  if (typeof obj1 !== typeof obj2) {
    return false
  }

  if (typeof obj1 !== 'object') {
    return obj1 === obj2
  }

  if (Array.isArray(obj1) !== Array.isArray(obj2)) {
    return false
  }

  const keys1 = Object.keys(obj1)
  const keys2 = Object.keys(obj2)

  if (keys1.length !== keys2.length) {
    return false
  }

  for (const key of keys1) {
    if (!keys2.includes(key)) {
      return false
    }
    if (!deepEqual(obj1[key], obj2[key])) {
      return false
    }
  }

  return true
}

/**
 * Check if a configuration has all required fields for its provider
 */
export function isValidConfiguration(config: Partial<LLMConfig>): boolean {
  if (!config.provider) {
    return false
  }

  const rules = PROVIDER_VALIDATION_RULES[config.provider]
  if (!rules) {
    // For unknown providers, require basic fields
    return !!(config.api_key?.trim() && config.endpoint?.trim() && config.model_name?.trim())
  }

  // Check all required fields are present and not empty
  for (const field of rules.requiredFields) {
    const value = config[field]
    if (!value || (typeof value === 'string' && !value.trim())) {
      return false
    }
  }

  return true
}

/**
 * Check if configuration has changed from original
 */
export function hasConfigurationChanged(original: LLMConfig | null, current: LLMConfig): boolean {
  if (!original) {
    return true
  }
  return !deepEqual(original, current)
}

/**
 * Get validation errors for a configuration
 */
export interface ValidationResult {
  isValid: boolean
  errors: Record<string, string>
  missingFields: string[]
}

export function validateConfiguration(config: Partial<LLMConfig>): ValidationResult {
  const errors: Record<string, string> = {}
  const missingFields: string[] = []

  if (!config.provider) {
    errors.provider = 'Provider is required'
    return { isValid: false, errors, missingFields: ['provider'] }
  }

  const rules = PROVIDER_VALIDATION_RULES[config.provider]
  if (!rules) {
    // For unknown providers, use basic validation
    if (!config.api_key?.trim()) {
      errors.api_key = 'API key is required'
      missingFields.push('api_key')
    }
    if (!config.endpoint?.trim()) {
      errors.endpoint = 'Endpoint is required'
      missingFields.push('endpoint')
    }
    if (!config.model_name?.trim()) {
      errors.model_name = 'Model name is required'
      missingFields.push('model_name')
    }
  } else {
    // Check required fields for the specific provider
    for (const field of rules.requiredFields) {
      const value = config[field]
      if (!value || (typeof value === 'string' && !value.trim())) {
        const fieldName = field === 'model_name' && config.provider === 'azure_openai' 
          ? 'deployment name' 
          : field.replace('_', ' ')
        errors[field] = `${fieldName.charAt(0).toUpperCase() + fieldName.slice(1)} is required`
        missingFields.push(field)
      }
    }
  }

  return {
    isValid: Object.keys(errors).length === 0,
    errors,
    missingFields
  }
}

/**
 * Apply provider-specific defaults to configuration
 */
export function applyProviderDefaults(config: Partial<LLMConfig>): LLMConfig {
  if (!config.provider) {
    throw new Error('Provider must be specified')
  }

  const rules = PROVIDER_VALIDATION_RULES[config.provider]
  const defaults = rules?.autoFillDefaults || {}

  return {
    provider: config.provider,
    api_key: config.api_key || '',
    endpoint: config.endpoint || defaults.endpoint || '',
    model_name: config.model_name || defaults.model_name || '',
    temperature: config.temperature ?? defaults.temperature ?? 0.7,
    max_tokens: config.max_tokens ?? defaults.max_tokens ?? 4000,
    timeout: config.timeout ?? defaults.timeout ?? 30,
  }
}