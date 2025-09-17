import { useOffline } from '@/hooks/useOffline'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { WifiOff, Wifi } from 'lucide-react'

export function OfflineIndicator() {
  const { isOffline, offlineDuration } = useOffline()

  if (!isOffline) {
    return null
  }

  const formatDuration = (ms: number) => {
    const seconds = Math.floor(ms / 1000)
    const minutes = Math.floor(seconds / 60)
    const hours = Math.floor(minutes / 60)

    if (hours > 0) {
      return `${hours}h ${minutes % 60}m`
    } else if (minutes > 0) {
      return `${minutes}m ${seconds % 60}s`
    } else {
      return `${seconds}s`
    }
  }

  return (
    <Alert className="border-orange-200 bg-orange-50 text-orange-800 dark:border-orange-800 dark:bg-orange-950 dark:text-orange-200">
      <WifiOff className="h-4 w-4" />
      <AlertDescription>
        You are currently offline
        {offlineDuration > 0 && (
          <span className="ml-1">
            for {formatDuration(offlineDuration)}
          </span>
        )}
        . Some features may not work until connection is restored.
      </AlertDescription>
    </Alert>
  )
}

export function ConnectionStatus() {
  const { isOffline } = useOffline()

  return (
    <div className="flex items-center gap-2 text-sm text-muted-foreground">
      {isOffline ? (
        <>
          <WifiOff className="h-3 w-3 text-orange-500" />
          <span>Offline</span>
        </>
      ) : (
        <>
          <Wifi className="h-3 w-3 text-green-500" />
          <span>Online</span>
        </>
      )}
    </div>
  )
}