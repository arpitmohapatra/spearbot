import { BrowserRouter as Router, Routes, Route } from 'react-router-dom'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
import { AppLayout } from '@/components/layout/AppLayout'
import { AskMode } from '@/pages/AskMode'
import { RAGMode } from '@/pages/RAGMode'
import { AgentMode } from '@/pages/AgentMode'
import { Settings } from '@/pages/Settings'
import { Documents } from '@/pages/Documents'

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <Router>
        <Routes>
          <Route path="/" element={<AppLayout />}>
            <Route index element={<AskMode />} />
            <Route path="rag" element={<RAGMode />} />
            <Route path="agent" element={<AgentMode />} />
            <Route path="documents" element={<Documents />} />
            <Route path="settings" element={<Settings />} />
          </Route>
        </Routes>
      </Router>
    </QueryClientProvider>
  )
}

export default App