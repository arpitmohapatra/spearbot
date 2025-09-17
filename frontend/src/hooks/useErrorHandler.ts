import { useCallback } from 'react'
import { toast } from 'sonner'
import { useAppStore } from '@/stores/appStore'

interface ErrorHandlerOptions {
  showToast?: boolean
  showInStore?: boolean
  logError?: boolean
  fallbackMessage?: string
}

export function useErrorHandler() {
  const { setError } = useAppStore()

  const handleError = useCallback((
    error: any,
    options: ErrorHandlerOptions = {}
  ) => {
    const {
      showToast = true,
      showInStore = false,
      logError = true,
      fallbackMessage = 'An unexpected error occurred'
    } = options

    // Extract error message
    let errorMessage = fallbackMessage
    let errorCode: string | undefined

    if (error) {
      if (typeof error === 'string') {
        errorMessage = error
      } else if (error.message) {
        errorMessage = error.message
        errorCode = error.error_code
      } else if (error.response?.data?.message) {
        errorMessage = error.response.data.message
        errorCode = error.response.data.error_code
      }
    }

    // Log error for debugging
    if (logError) {
      console.error('Error handled:', {
        message: errorMessage,
        code: errorCode,
        originalError: error
      })
    }

    // Show toast notification
    if (showToast) {
      toast.error(errorMessage, {
        description: errorCode ? `Error Code: ${errorCode}` : undefined,
        duration: 5000,
      })
    }

    // Store error in app state
    if (showInStore) {
      setError(errorMessage)
    }

    return { message: errorMessage, code: errorCode }
  }, [setError])

  const handleSuccess = useCallback((
    message: string,
    options: { description?: string; duration?: number } = {}
  ) => {
    toast.success(message, {
      description: options.description,
      duration: options.duration || 3000,
    })
  }, [])

  const handleInfo = useCallback((
    message: string,
    options: { description?: string; duration?: number } = {}
  ) => {
    toast.info(message, {
      description: options.description,
      duration: options.duration || 3000,
    })
  }, [])

  const handleWarning = useCallback((
    message: string,
    options: { description?: string; duration?: number } = {}
  ) => {
    toast.warning(message, {
      description: options.description,
      duration: options.duration || 4000,
    })
  }, [])

  return {
    handleError,
    handleSuccess,
    handleInfo,
    handleWarning
  }
}