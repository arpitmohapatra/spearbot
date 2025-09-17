import { useState, useEffect } from 'react'
import { useErrorHandler } from './useErrorHandler'

interface OfflineState {
  isOffline: boolean
  wasOffline: boolean
  lastOnlineTime: Date | null
  offlineDuration: number
}

export function useOffline() {
  const [offlineState, setOfflineState] = useState<OfflineState>({
    isOffline: !navigator.onLine,
    wasOffline: false,
    lastOnlineTime: navigator.onLine ? new Date() : null,
    offlineDuration: 0
  })

  const { handleWarning, handleSuccess, handleInfo } = useErrorHandler()

  useEffect(() => {
    let offlineStartTime: Date | null = null
    let durationInterval: number | null = null

    const handleOnline = () => {
      const now = new Date()
      const wasOffline = offlineState.isOffline
      
      if (offlineStartTime) {
        const duration = now.getTime() - offlineStartTime.getTime()
        setOfflineState(prev => ({
          ...prev,
          isOffline: false,
          wasOffline: true,
          lastOnlineTime: now,
          offlineDuration: duration
        }))
        
        if (wasOffline) {
          handleSuccess('Connection restored', {
            description: `You were offline for ${Math.round(duration / 1000)} seconds`
          })
        }
        
        offlineStartTime = null
        if (durationInterval) {
          clearInterval(durationInterval)
          durationInterval = null
        }
      } else {
        setOfflineState(prev => ({
          ...prev,
          isOffline: false,
          lastOnlineTime: now
        }))
      }
    }

    const handleOffline = () => {
      offlineStartTime = new Date()
      
      setOfflineState(prev => ({
        ...prev,
        isOffline: true,
        wasOffline: false
      }))

      handleWarning('You are offline', {
        description: 'Some features may not work until connection is restored'
      })

      // Update offline duration every second
      durationInterval = window.setInterval(() => {
        if (offlineStartTime) {
          const duration = new Date().getTime() - offlineStartTime.getTime()
          setOfflineState(prev => ({
            ...prev,
            offlineDuration: duration
          }))
        }
      }, 1000)
    }

    // Set initial state
    if (!navigator.onLine && !offlineStartTime) {
      handleOffline()
    }

    // Add event listeners
    window.addEventListener('online', handleOnline)
    window.addEventListener('offline', handleOffline)

    // Cleanup
    return () => {
      window.removeEventListener('online', handleOnline)
      window.removeEventListener('offline', handleOffline)
      if (durationInterval) {
        clearInterval(durationInterval)
      }
    }
  }, [handleWarning, handleSuccess, handleInfo, offlineState.isOffline])

  // Utility function to check if we can make network requests
  const canMakeRequests = () => {
    return navigator.onLine && !offlineState.isOffline
  }

  // Function to show offline message for attempted actions
  const showOfflineMessage = (action: string = 'perform this action') => {
    handleWarning(`Cannot ${action} while offline`, {
      description: 'Please check your internet connection and try again'
    })
  }

  return {
    ...offlineState,
    canMakeRequests,
    showOfflineMessage
  }
}