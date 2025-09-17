import { PageLayout } from '@/components/layout/PageLayout'
import { LLMConfiguration } from '@/components/LLMConfiguration'
import { MCPConfiguration } from '@/components/MCPConfiguration'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'

export function Settings() {
  return (
    <PageLayout
      title="Settings"
      description="Configure your LLM and MCP server settings"
    >
      <Tabs defaultValue="llm" className="w-full">
        <TabsList className="grid w-full grid-cols-2">
          <TabsTrigger value="llm">LLM Configuration</TabsTrigger>
          <TabsTrigger value="mcp">MCP Servers</TabsTrigger>
        </TabsList>
        
        <TabsContent value="llm" className="mt-6">
          <LLMConfiguration />
        </TabsContent>
        
        <TabsContent value="mcp" className="mt-6">
          <MCPConfiguration />
        </TabsContent>
      </Tabs>
    </PageLayout>
  )
}