import { Outlet } from 'react-router-dom'
import { Navigation } from './Navigation'
import { ModeSelector } from './ModeSelector'

export function AppLayout() {
  return (
    <div className="h-screen bg-background flex flex-col">
      <Navigation />
      <main className="flex-1 container mx-auto px-4 flex flex-col min-h-0">
        <div className="py-6 flex-shrink-0">
          <ModeSelector />
        </div>
        <div className="flex-1 pb-6 min-h-0">
          <Outlet />
        </div>
      </main>
    </div>
  )
}