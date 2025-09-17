import { useState } from 'react'
import { FileText, CheckCircle, Clock, AlertCircle, ChevronDown, ChevronUp } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Checkbox } from '@/components/ui/checkbox'
import { Badge } from '@/components/ui/badge'
import { LoadingSpinner } from '@/components/ui/loading'
import { cn } from '@/lib/utils'
import { DocumentMetadata } from '@/types'
import { useDocumentStore } from '@/stores/documentStore'

interface DocumentSelectorProps {
  documents: DocumentMetadata[]
  isLoading?: boolean
  className?: string
}

function DocumentItem({ 
  document, 
  onToggleSelect, 
  isSelected 
}: {
  document: DocumentMetadata
  onToggleSelect: (id: string) => void
  isSelected: boolean
}) {
  const getStatusIcon = () => {
    switch (document.status) {
      case 'ready':
        return <CheckCircle className="w-3 h-3 text-green-500" />
      case 'processing':
        return <LoadingSpinner size="sm" />
      case 'error':
        return <AlertCircle className="w-3 h-3 text-destructive" />
      default:
        return <Clock className="w-3 h-3 text-muted-foreground" />
    }
  }

  const getStatusBadge = () => {
    const variants = {
      ready: 'default',
      processing: 'secondary',
      error: 'destructive'
    } as const

    return (
      <Badge variant={variants[document.status] || 'secondary'} className="text-xs">
        {document.status}
      </Badge>
    )
  }

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
  }

  return (
    <div className={cn(
      'flex items-center space-x-3 p-3 rounded-lg border transition-all duration-200',
      isSelected && document.status === 'ready' && 'bg-primary/5 border-primary/50',
      document.status !== 'ready' && 'opacity-60'
    )}>
      <Checkbox
        checked={isSelected}
        onCheckedChange={() => onToggleSelect(document.id)}
        disabled={document.status !== 'ready'}
        className="flex-shrink-0"
      />
      
      <div className="flex-shrink-0">
        <FileText className={cn(
          "w-5 h-5",
          document.status === 'ready' ? 'text-blue-500' : 'text-muted-foreground'
        )} />
      </div>
      
      <div className="flex-1 min-w-0">
        <div className="flex items-center justify-between gap-2">
          <div className="flex-1 min-w-0">
            <h4 className="font-medium truncate text-sm">{document.filename}</h4>
            <div className="flex items-center gap-2 text-xs text-muted-foreground mt-1">
              <span className="px-1.5 py-0.5 bg-muted/50 rounded text-xs font-mono">
                {document.file_type.toUpperCase()}
              </span>
              <span>{formatFileSize(document.size)}</span>
              <span>•</span>
              <span>{document.chunk_count} chunks</span>
            </div>
          </div>
          
          <div className="flex items-center gap-2 flex-shrink-0">
            {getStatusIcon()}
            {getStatusBadge()}
          </div>
        </div>
      </div>
    </div>
  )
}

export function DocumentSelector({ documents, isLoading, className }: DocumentSelectorProps) {
  const [isExpanded, setIsExpanded] = useState(true)
  
  const {
    selectedDocuments,
    toggleDocumentSelection,
    setSelectedDocuments
  } = useDocumentStore()

  const readyDocuments = documents.filter(doc => doc.status === 'ready')
  const processingDocuments = documents.filter(doc => doc.status === 'processing')
  const errorDocuments = documents.filter(doc => doc.status === 'error')

  const handleSelectAll = () => {
    if (selectedDocuments.length === readyDocuments.length) {
      setSelectedDocuments([])
    } else {
      setSelectedDocuments(readyDocuments.map(doc => doc.id))
    }
  }

  if (isLoading) {
    return (
      <Card className={className}>
        <CardContent className="p-6 text-center">
          <LoadingSpinner size="lg" className="mx-auto mb-4" />
          <p className="text-muted-foreground">Loading documents...</p>
        </CardContent>
      </Card>
    )
  }

  if (documents.length === 0) {
    return (
      <Card className={className}>
        <CardContent className="p-6 text-center">
          <FileText className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
          <h3 className="text-lg font-medium mb-2">No Documents Available</h3>
          <p className="text-muted-foreground">
            Upload documents to start using RAG mode
          </p>
        </CardContent>
      </Card>
    )
  }

  return (
    <Card className={cn("flex flex-col", className)}>
      <CardHeader className="pb-3 flex-shrink-0">
        <div className="flex items-center justify-between">
          <Button 
            variant="ghost" 
            className="p-0 h-auto font-normal"
            onClick={() => setIsExpanded(!isExpanded)}
          >
            <CardTitle className="flex items-center gap-2 text-base">
              <FileText className="w-4 h-4" />
              Select Documents ({documents.length})
              {isExpanded ? (
                <ChevronUp className="w-4 h-4" />
              ) : (
                <ChevronDown className="w-4 h-4" />
              )}
            </CardTitle>
          </Button>
          
          {readyDocuments.length > 0 && isExpanded && (
            <Button
              variant="outline"
              size="sm"
              onClick={handleSelectAll}
              className="text-xs"
            >
              <CheckCircle className="w-3 h-3 mr-1" />
              {selectedDocuments.length === readyDocuments.length ? 'Deselect All' : 'Select All'}
            </Button>
          )}
        </div>
        
        {/* Document Statistics */}
        {isExpanded && (
          <div className="flex flex-wrap gap-3 text-xs text-muted-foreground">
            <div className="flex items-center gap-1">
              <CheckCircle className="w-3 h-3 text-green-500" />
              <span>{readyDocuments.length} ready</span>
            </div>
            {processingDocuments.length > 0 && (
              <div className="flex items-center gap-1">
                <Clock className="w-3 h-3 text-yellow-500" />
                <span>{processingDocuments.length} processing</span>
              </div>
            )}
            {errorDocuments.length > 0 && (
              <div className="flex items-center gap-1">
                <AlertCircle className="w-3 h-3 text-red-500" />
                <span>{errorDocuments.length} failed</span>
              </div>
            )}
            {selectedDocuments.length > 0 && (
              <div className="flex items-center gap-1 font-medium text-primary">
                <span>{selectedDocuments.length} selected for chat</span>
              </div>
            )}
          </div>
        )}
      </CardHeader>
      
      {isExpanded && (
        <CardContent className="pt-0 space-y-2 flex-1 overflow-y-auto min-h-0">
          {/* Ready Documents */}
          {readyDocuments.length > 0 && (
            <div className="space-y-2">
              <div className="text-xs font-medium text-muted-foreground px-1 sticky top-0 bg-background/95 backdrop-blur py-1">
                Ready for Chat ({readyDocuments.length})
              </div>
              {readyDocuments.map((doc) => (
                <DocumentItem
                  key={doc.id}
                  document={doc}
                  onToggleSelect={toggleDocumentSelection}
                  isSelected={selectedDocuments.includes(doc.id)}
                />
              ))}
            </div>
          )}
          
          {/* Processing Documents */}
          {processingDocuments.length > 0 && (
            <div className="space-y-2">
              <div className="text-xs font-medium text-muted-foreground px-1 sticky top-0 bg-background/95 backdrop-blur py-1">
                Processing ({processingDocuments.length})
              </div>
              {processingDocuments.map((doc) => (
                <DocumentItem
                  key={doc.id}
                  document={doc}
                  onToggleSelect={toggleDocumentSelection}
                  isSelected={selectedDocuments.includes(doc.id)}
                />
              ))}
            </div>
          )}
          
          {/* Error Documents */}
          {errorDocuments.length > 0 && (
            <div className="space-y-2">
              <div className="text-xs font-medium text-destructive px-1 sticky top-0 bg-background/95 backdrop-blur py-1">
                Failed ({errorDocuments.length})
              </div>
              {errorDocuments.map((doc) => (
                <DocumentItem
                  key={doc.id}
                  document={doc}
                  onToggleSelect={toggleDocumentSelection}
                  isSelected={selectedDocuments.includes(doc.id)}
                />
              ))}
            </div>
          )}
        </CardContent>
      )}
    </Card>
  )
}
