import { useState, useCallback } from 'react'
import { useErrorHandler } from './useErrorHandler'

interface RetryOptions {
  maxAttempts?: number
  delay?: number
  backoff?: boolean
  onRetry?: (attempt: number) => void
  onMaxAttemptsReached?: () => void
}

interface RetryState {
  isRetrying: boolean
  attempt: number
  canRetry: boolean
}

export function useRetry<T extends (...args: any[]) => Promise<any>>(
  asyncFunction: T,
  options: RetryOptions = {}
) {
  const {
    maxAttempts = 3,
    delay = 1000,
    backoff = true,
    onRetry,
    onMaxAttemptsReached
  } = options

  const [retryState, setRetryState] = useState<RetryState>({
    isRetrying: false,
    attempt: 0,
    canRetry: true
  })

  const { handleError, handleInfo } = useErrorHandler()

  const executeWithRetry = useCallback(async (...args: Parameters<T>): Promise<Awaited<ReturnType<T>>> => {
    let currentAttempt = 0
    
    while (currentAttempt < maxAttempts) {
      try {
        setRetryState({
          isRetrying: currentAttempt > 0,
          attempt: currentAttempt + 1,
          canRetry: currentAttempt < maxAttempts - 1
        })

        const result = await asyncFunction(...args)
        
        // Reset state on success
        setRetryState({
          isRetrying: false,
          attempt: 0,
          canRetry: true
        })
        
        return result
      } catch (error) {
        currentAttempt++
        
        if (currentAttempt >= maxAttempts) {
          // Max attempts reached
          setRetryState({
            isRetrying: false,
            attempt: currentAttempt,
            canRetry: false
          })
          
          onMaxAttemptsReached?.()
          handleError(error, {
            fallbackMessage: `Operation failed after ${maxAttempts} attempts`
          })
          throw error
        }
        
        // Calculate delay with optional backoff
        const currentDelay = backoff ? delay * Math.pow(2, currentAttempt - 1) : delay
        
        // Notify about retry
        onRetry?.(currentAttempt)
        handleInfo(`Retrying... (Attempt ${currentAttempt + 1}/${maxAttempts})`, {
          duration: 2000
        })
        
        // Wait before retry
        await new Promise(resolve => setTimeout(resolve, currentDelay))
      }
    }
    
    throw new Error('Unexpected retry loop exit')
  }, [asyncFunction, maxAttempts, delay, backoff, onRetry, onMaxAttemptsReached, handleError, handleInfo])

  const reset = useCallback(() => {
    setRetryState({
      isRetrying: false,
      attempt: 0,
      canRetry: true
    })
  }, [])

  return {
    executeWithRetry,
    retryState,
    reset
  }
}