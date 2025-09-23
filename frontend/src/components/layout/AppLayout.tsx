import { Outlet, useLocation } from 'react-router-dom'
import { Navigation } from './Navigation'
import { ModeSelector } from './ModeSelector'

export function AppLayout() {
  const location = useLocation()
  
  // Show ModeSelector only on main chat pages (home/ask, rag, agent)
  // Don't show on documents, settings, or other utility pages
  const shouldShowModeSelector = location.pathname === '/' || 
                                location.pathname.startsWith('/rag') || 
                                location.pathname.startsWith('/agent')

  return (
    <div className="h-screen bg-background flex flex-col">
      <Navigation />
      <main className="flex-1 container mx-auto px-4 flex flex-col min-h-0">
        {shouldShowModeSelector && (
          <div className="py-6 flex-shrink-0">
            <ModeSelector />
          </div>
        )}
        <div className="flex-1 pb-6 min-h-0">
          <Outlet />
        </div>
      </main>
    </div>
  )
}