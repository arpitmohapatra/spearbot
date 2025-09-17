import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { AlertTriangle, X, AlertCircle } from 'lucide-react'
import { cn } from '@/lib/utils'

interface ErrorDisplayProps {
  error: string
  onDismiss?: () => void
  variant?: 'error' | 'warning'
  className?: string
}

export function ErrorDisplay({ 
  error, 
  onDismiss, 
  variant = 'error',
  className 
}: ErrorDisplayProps) {
  const isError = variant === 'error'
  
  return (
    <Alert 
      variant={isError ? 'destructive' : 'default'} 
      className={cn(className)}
    >
      {isError ? (
        <AlertTriangle className="h-4 w-4" />
      ) : (
        <AlertCircle className="h-4 w-4" />
      )}
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <AlertTitle>
            {isError ? 'Error' : 'Warning'}
          </AlertTitle>
          <AlertDescription>
            {error}
          </AlertDescription>
        </div>
        {onDismiss && (
          <Button
            variant="ghost"
            size="sm"
            onClick={onDismiss}
            className="h-6 w-6 p-0 ml-4"
          >
            <X className="h-4 w-4" />
          </Button>
        )}
      </div>
    </Alert>
  )
}