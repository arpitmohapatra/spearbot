import { useRouteError, isRouteErrorResponse } from 'react-router-dom'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { AlertTriangle, Home, RefreshCw } from 'lucide-react'

export function ErrorPage() {
  const error = useRouteError()

  let errorMessage = 'An unexpected error occurred'
  let errorDetails: string | undefined

  if (isRouteErrorResponse(error)) {
    errorMessage = error.statusText || `Error ${error.status}`
    errorDetails = error.data?.message
  } else if (error instanceof Error) {
    errorMessage = error.message
    errorDetails = error.stack
  } else if (typeof error === 'string') {
    errorMessage = error
  }

  const handleReload = () => {
    window.location.reload()
  }

  const handleGoHome = () => {
    window.location.href = '/'
  }

  return (
    <div className="min-h-screen bg-background flex items-center justify-center p-4">
      <Card className="w-full max-w-lg">
        <CardHeader className="text-center">
          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-destructive/10">
            <AlertTriangle className="h-8 w-8 text-destructive" />
          </div>
          <CardTitle className="text-2xl">Oops! Something went wrong</CardTitle>
          <CardDescription className="text-base">
            We encountered an unexpected error. This might be a temporary issue.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="rounded-md bg-muted p-4">
            <h4 className="font-medium text-sm mb-2">Error Details:</h4>
            <p className="text-sm font-mono text-muted-foreground break-words">
              {errorMessage}
            </p>
            {errorDetails && (
              <details className="mt-2">
                <summary className="text-sm cursor-pointer hover:text-foreground">
                  Technical Details
                </summary>
                <pre className="text-xs mt-2 p-2 bg-background rounded border overflow-auto max-h-32">
                  {errorDetails}
                </pre>
              </details>
            )}
          </div>
          
          <div className="flex flex-col sm:flex-row gap-3">
            <Button onClick={handleReload} className="flex-1">
              <RefreshCw className="h-4 w-4 mr-2" />
              Try Again
            </Button>
            <Button onClick={handleGoHome} variant="outline" className="flex-1">
              <Home className="h-4 w-4 mr-2" />
              Go Home
            </Button>
          </div>
          
          <div className="text-center">
            <p className="text-sm text-muted-foreground">
              If this problem persists, please contact support.
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}