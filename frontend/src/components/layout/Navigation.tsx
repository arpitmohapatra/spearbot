import { Link, useLocation } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { LoadingSpinner } from '@/components/ui/loading'
import { Settings, MessageSquare, Wifi, WifiOff, FileText } from 'lucide-react'
import { useHealthCheck } from '@/hooks/useApi'

export function Navigation() {
  const location = useLocation()
  const { isLoading: healthLoading, isError: healthError } = useHealthCheck()

  return (
    <nav className="sticky top-0 z-50 border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      <div className="container mx-auto px-4">
        <div className="flex h-16 items-center justify-between">
          <div className="flex items-center space-x-4">
            <Link to="/" className="flex items-center space-x-2 hover:opacity-80 transition-opacity">
              <MessageSquare className="h-6 w-6" />
              <span className="text-xl font-bold hidden sm:inline">LLM Chat Agent</span>
              <span className="text-xl font-bold sm:hidden">LCA</span>
            </Link>
          </div>
          
          <div className="flex items-center space-x-2 sm:space-x-4">
            {/* Connection status indicator */}
            <div className="flex items-center space-x-1 text-sm text-muted-foreground">
              {healthLoading ? (
                <LoadingSpinner size="sm" />
              ) : healthError ? (
                <WifiOff className="h-4 w-4 text-destructive" />
              ) : (
                <Wifi className="h-4 w-4 text-green-500" />
              )}
              <span className="hidden sm:inline">
                {healthLoading ? 'Connecting...' : healthError ? 'Offline' : 'Online'}
              </span>
            </div>
            
            <Button
              variant={location.pathname === '/documents' ? 'default' : 'ghost'}
              size="sm"
              asChild
            >
              <Link to="/documents">
                <FileText className="h-4 w-4 sm:mr-2" />
                <span className="hidden sm:inline">Documents</span>
              </Link>
            </Button>
            
            <Button
              variant={location.pathname === '/settings' ? 'default' : 'ghost'}
              size="sm"
              asChild
            >
              <Link to="/settings">
                <Settings className="h-4 w-4 sm:mr-2" />
                <span className="hidden sm:inline">Settings</span>
              </Link>
            </Button>
          </div>
        </div>
      </div>
    </nav>
  )
}