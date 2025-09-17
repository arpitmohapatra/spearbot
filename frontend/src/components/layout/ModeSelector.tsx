import { useNavigate, useLocation } from 'react-router-dom'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { MessageCircle, FileText, Bot } from 'lucide-react'
import { useAppStore } from '@/stores/appStore'

export function ModeSelector() {
  const navigate = useNavigate()
  const location = useLocation()
  const { setCurrentMode } = useAppStore()

  // Determine current mode from path
  const getCurrentMode = () => {
    if (location.pathname.startsWith('/rag')) return 'rag'
    if (location.pathname.startsWith('/agent')) return 'agent'
    return 'ask'
  }

  const handleModeChange = (mode: string) => {
    const chatMode = mode as 'ask' | 'rag' | 'agent'
    setCurrentMode(chatMode)
    
    switch (mode) {
      case 'ask':
        navigate('/')
        break
      case 'rag':
        navigate('/rag')
        break
      case 'agent':
        navigate('/agent')
        break
    }
  }

  return (
    <div className="flex justify-center">
      <Tabs value={getCurrentMode()} onValueChange={handleModeChange}>
        <TabsList className="grid w-full grid-cols-3 max-w-md">
          <TabsTrigger value="ask" className="flex items-center space-x-1 sm:space-x-2">
            <MessageCircle className="h-4 w-4" />
            <span className="text-xs sm:text-sm">Ask</span>
          </TabsTrigger>
          <TabsTrigger value="rag" className="flex items-center space-x-1 sm:space-x-2">
            <FileText className="h-4 w-4" />
            <span className="text-xs sm:text-sm">RAG</span>
          </TabsTrigger>
          <TabsTrigger value="agent" className="flex items-center space-x-1 sm:space-x-2">
            <Bot className="h-4 w-4" />
            <span className="text-xs sm:text-sm">Agent</span>
          </TabsTrigger>
        </TabsList>
      </Tabs>
    </div>
  )
}