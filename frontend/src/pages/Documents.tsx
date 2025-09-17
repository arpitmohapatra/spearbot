import { useState } from 'react'
import { FileText, Database, CheckCircle, Clock, AlertCircle } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { DocumentManager } from '@/components/DocumentManager'
import { ErrorDisplay } from '@/components/layout/ErrorDisplay'
import { useDocumentStore } from '@/stores/documentStore'
import { useDocuments } from '@/hooks/useDocuments'

export function Documents() {
  const [error, setError] = useState<string | null>(null)
  
  const { documents: storeDocuments } = useDocumentStore()
  
  // Use the useDocuments hook to fetch documents
  const { 
    documents: fetchedDocuments, 
    isLoading: documentsLoading 
  } = useDocuments({
    onError: (err) => setError(err.message)
  })

  // Use fetched documents as the primary source, fallback to store documents
  const documents = fetchedDocuments || storeDocuments || []
  
  // Safe access to documents with fallbacks
  const safeDocuments = documents || []
  
  const readyDocuments = safeDocuments.filter(doc => doc.status === 'ready')
  const processingDocuments = safeDocuments.filter(doc => doc.status === 'processing')
  const errorDocuments = safeDocuments.filter(doc => doc.status === 'error')

  return (
    <div className="h-full flex flex-col space-y-6">
      <div className="flex-shrink-0">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold tracking-tight flex items-center gap-3">
              <FileText className="w-8 h-8" />
              Document Management
            </h1>
            <p className="text-muted-foreground mt-2">
              Upload and manage documents for RAG-powered conversations
            </p>
          </div>
        </div>
        
        {error && (
          <ErrorDisplay 
            error={error} 
            onDismiss={() => setError(null)}
            className="mt-4"
          />
        )}
      </div>

      {/* Document Statistics */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 flex-shrink-0">
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center space-x-3">
              <FileText className="w-8 h-8 text-blue-500" />
              <div>
                <p className="text-2xl font-bold">{safeDocuments.length}</p>
                <p className="text-sm text-muted-foreground">Total Documents</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center space-x-3">
              <CheckCircle className="w-8 h-8 text-green-500" />
              <div>
                <p className="text-2xl font-bold text-green-600">{readyDocuments.length}</p>
                <p className="text-sm text-muted-foreground">Ready for RAG</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center space-x-3">
              <Clock className="w-8 h-8 text-yellow-500" />
              <div>
                <p className="text-2xl font-bold text-yellow-600">{processingDocuments.length}</p>
                <p className="text-sm text-muted-foreground">Processing</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center space-x-3">
              <AlertCircle className="w-8 h-8 text-red-500" />
              <div>
                <p className="text-2xl font-bold text-red-600">{errorDocuments.length}</p>
                <p className="text-sm text-muted-foreground">Failed</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Document Manager */}
      <div className="flex-1 min-h-0">
        <DocumentManager showSelection={true} className="h-full" />
      </div>
    </div>
  )
}
