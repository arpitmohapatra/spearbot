import { useCallback, useState } from 'react'
import { useDropzone } from 'react-dropzone'
import { 
  Upload, 
  File, 
  FileText, 
  Trash2, 
  CheckCircle, 
  Clock, 
  AlertCircle,
  RefreshCw
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { Badge } from '@/components/ui/badge'
import { Checkbox } from '@/components/ui/checkbox'
import { LoadingSpinner } from '@/components/ui/loading'
import { ErrorDisplay } from '@/components/layout/ErrorDisplay'
import { cn } from '@/lib/utils'
import { DocumentMetadata } from '@/types'
import { useDocumentStore } from '@/stores/documentStore'
import { useDocuments } from '@/hooks/useDocuments'

interface DocumentManagerProps {
  className?: string
  showSelection?: boolean
  maxFiles?: number
}

function DocumentItem({ 
  document, 
  onDelete, 
  onToggleSelect, 
  isSelected, 
  showSelection = false 
}: {
  document: DocumentMetadata
  onDelete: (id: string) => void
  onToggleSelect?: (id: string) => void
  isSelected?: boolean
  showSelection?: boolean
}) {
  const [isDeleting, setIsDeleting] = useState(false)

  const getStatusIcon = () => {
    switch (document.status) {
      case 'ready':
        return <CheckCircle className="w-4 h-4 text-green-500" />
      case 'processing':
        return <LoadingSpinner size="sm" />
      case 'error':
        return <AlertCircle className="w-4 h-4 text-destructive" />
      default:
        return <Clock className="w-4 h-4 text-muted-foreground" />
    }
  }

  const getStatusBadge = () => {
    const variants = {
      ready: 'default',
      processing: 'secondary',
      error: 'destructive'
    } as const

    return (
      <Badge variant={variants[document.status] || 'secondary'}>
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

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  const handleDelete = async () => {
    if (!window.confirm(`Are you sure you want to delete "${document.filename}"? This action cannot be undone.`)) {
      return
    }
    
    setIsDeleting(true)
    try {
      await onDelete(document.id)
    } finally {
      setIsDeleting(false)
    }
  }

  return (
    <Card className={cn(
      'transition-all duration-200 hover:shadow-md',
      showSelection && isSelected && 'ring-2 ring-primary bg-primary/5',
      document.status === 'error' && 'border-destructive/50',
      document.status === 'processing' && 'border-yellow-500/50'
    )}>
      <CardContent className="p-4">
        <div className="flex items-start gap-3">
          {showSelection && (
            <Checkbox
              checked={isSelected}
              onCheckedChange={() => onToggleSelect?.(document.id)}
              className="mt-1"
              disabled={document.status !== 'ready'}
            />
          )}
          
          <div className="flex-shrink-0">
            <FileText className={cn(
              "w-8 h-8",
              document.status === 'ready' ? 'text-blue-500' : 'text-muted-foreground'
            )} />
          </div>
          
          <div className="flex-1 min-w-0">
            <div className="flex items-start justify-between gap-2">
              <div className="flex-1 min-w-0 space-y-2">
                <div>
                  <h4 className="font-medium truncate text-base">{document.filename}</h4>
                  <p className="text-xs text-muted-foreground truncate">ID: {document.id}</p>
                </div>
                
                <div className="flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
                  <span className="px-2 py-1 bg-muted/50 rounded text-xs font-mono">
                    {document.file_type.toUpperCase()}
                  </span>
                  <span>{formatFileSize(document.size)}</span>
                  <span>•</span>
                  <span>{document.chunk_count} chunks</span>
                  {document.upload_date && (
                    <>
                      <span>•</span>
                      <span>{formatDate(document.upload_date)}</span>
                    </>
                  )}
                </div>
                
                <div className="flex items-center gap-2">
                  {getStatusIcon()}
                  {getStatusBadge()}
                  {document.error_message && (
                    <span className="text-xs text-destructive truncate max-w-xs">
                      {document.error_message}
                    </span>
                  )}
                </div>
              </div>
              
              <div className="flex items-center gap-2">
                {showSelection && document.status === 'ready' && (
                  <Button
                    variant={isSelected ? "default" : "outline"}
                    size="sm"
                    onClick={() => onToggleSelect?.(document.id)}
                    className={cn(
                      "transition-all",
                      isSelected && "bg-primary text-primary-foreground"
                    )}
                  >
                    <CheckCircle className="w-4 h-4 mr-1" />
                    {isSelected ? 'Selected' : 'Select'}
                  </Button>
                )}
                
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleDelete}
                  disabled={isDeleting}
                  className="text-destructive hover:text-destructive hover:bg-destructive/10"
                >
                  {isDeleting ? (
                    <LoadingSpinner size="sm" />
                  ) : (
                    <>
                      <Trash2 className="w-4 h-4 mr-1" />
                      Delete
                    </>
                  )}
                </Button>
              </div>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

function UploadZone({ onUpload, disabled }: { onUpload: (files: File[]) => void; disabled: boolean }) {
  const onDrop = useCallback((acceptedFiles: File[]) => {
    onUpload(acceptedFiles)
  }, [onUpload])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    disabled,
    accept: {
      'text/plain': ['.txt'],
      'text/markdown': ['.md'],
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx']
    },
    multiple: true
  })

  return (
    <div
      {...getRootProps()}
      className={cn(
        'border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors',
        isDragActive ? 'border-primary bg-primary/5' : 'border-muted-foreground/25',
        disabled && 'opacity-50 cursor-not-allowed'
      )}
    >
      <input {...getInputProps()} />
      <Upload className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
      {isDragActive ? (
        <p className="text-lg font-medium">Drop files here...</p>
      ) : (
        <div className="space-y-2">
          <p className="text-lg font-medium">Upload Documents</p>
          <p className="text-muted-foreground">
            Drag & drop files here, or click to select
          </p>
          <p className="text-sm text-muted-foreground">
            Supports PDF, DOCX, TXT, and MD files
          </p>
        </div>
      )}
    </div>
  )
}

export function DocumentManager({ 
  className, 
  showSelection = false, 
  maxFiles 
}: DocumentManagerProps) {
  const [error, setError] = useState<string | null>(null)
  
  const {
    selectedDocuments,
    uploadProgress,
    isUploading,
    toggleDocumentSelection,
    setSelectedDocuments
  } = useDocumentStore()

  const {
    documents: fetchedDocuments,
    uploadDocuments,
    deleteDocument,
    fetchDocuments,
    isLoading
  } = useDocuments({
    onError: (err) => setError(err.message)
  })

  // Use fetched documents with fallback to empty array
  const documents = fetchedDocuments || []
  

  const handleUpload = async (files: File[]) => {
    if (maxFiles && documents.length + files.length > maxFiles) {
      setError(`Maximum ${maxFiles} files allowed`)
      return
    }

    setError(null)
    try {
      await uploadDocuments(files)
    } catch (err) {
      console.error('Upload failed:', err)
    }
  }

  const handleDelete = async (documentId: string) => {
    try {
      await deleteDocument(documentId)
      setError(null)
    } catch (err) {
      console.error('Delete failed:', err)
    }
  }

  const handleSelectAll = () => {
    const readyDocuments = documents.filter(doc => doc.status === 'ready')
    if (selectedDocuments.length === readyDocuments.length) {
      setSelectedDocuments([])
    } else {
      setSelectedDocuments(readyDocuments.map(doc => doc.id))
    }
  }

  const handleClearAll = async () => {
    if (!window.confirm(`Are you sure you want to delete all ${documents.length} documents? This action cannot be undone.`)) {
      return
    }

    try {
      setError(null)
      // Delete all documents
      await Promise.all(documents.map(doc => deleteDocument(doc.id)))
      setSelectedDocuments([]) // Clear selections
    } catch (err) {
      console.error('Failed to clear all documents:', err)
      setError('Failed to delete some documents. Please try again.')
    }
  }

  const handleDeleteSelected = async () => {
    if (selectedDocuments.length === 0) return
    
    if (!window.confirm(`Are you sure you want to delete ${selectedDocuments.length} selected document${selectedDocuments.length > 1 ? 's' : ''}? This action cannot be undone.`)) {
      return
    }

    try {
      setError(null)
      // Delete selected documents
      await Promise.all(selectedDocuments.map(docId => deleteDocument(docId)))
      setSelectedDocuments([]) // Clear selections
    } catch (err) {
      console.error('Failed to delete selected documents:', err)
      setError('Failed to delete some documents. Please try again.')
    }
  }


  const readyDocuments = documents.filter(doc => doc.status === 'ready')
  const processingDocuments = documents.filter(doc => doc.status === 'processing')
  const errorDocuments = documents.filter(doc => doc.status === 'error')

  return (
    <div className={cn('h-full flex flex-col space-y-6', className)}>
      {error && (
        <ErrorDisplay 
          error={error} 
          onDismiss={() => setError(null)} 
          className="flex-shrink-0"
        />
      )}

      {/* Upload Zone */}
      <div className="flex-shrink-0">
        <UploadZone 
          onUpload={handleUpload} 
          disabled={isUploading || isLoading} 
        />
      </div>

      {/* Upload Progress */}
      {isUploading && (
        <Card className="flex-shrink-0">
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <LoadingSpinner size="sm" />
              <div className="flex-1">
                <p className="text-sm font-medium">Uploading documents...</p>
                <Progress value={uploadProgress} className="mt-2" />
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Document List */}
      {documents.length > 0 && (
        <Card className="flex-1 flex flex-col overflow-hidden">
          <CardHeader className="flex-shrink-0 pb-3">
            <div className="flex items-center justify-between">
              <CardTitle className="flex items-center gap-2">
                <File className="w-5 h-5" />
                Documents ({documents.length})
              </CardTitle>
              <div className="flex gap-2">
                {showSelection && readyDocuments.length > 0 && (
                  <>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={handleSelectAll}
                    >
                      <CheckCircle className="w-4 h-4 mr-1" />
                      {selectedDocuments.length === readyDocuments.length ? 'Deselect All' : 'Select All Ready'}
                    </Button>
                    {selectedDocuments.length > 0 && (
                      <>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => setSelectedDocuments([])}
                          className="text-muted-foreground"
                        >
                          Clear Selection
                        </Button>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={handleDeleteSelected}
                          className="text-destructive hover:text-destructive hover:bg-destructive/10"
                        >
                          <Trash2 className="w-4 h-4 mr-1" />
                          Delete Selected ({selectedDocuments.length})
                        </Button>
                      </>
                    )}
                  </>
                )}
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => fetchDocuments()}
                  disabled={isLoading}
                >
                  <RefreshCw className={cn("w-4 h-4 mr-1", isLoading && "animate-spin")} />
                  Refresh
                </Button>
                {documents.length > 0 && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={handleClearAll}
                    className="text-destructive hover:text-destructive"
                  >
                    <Trash2 className="w-4 h-4 mr-1" />
                    Clear All
                  </Button>
                )}
              </div>
            </div>
            
            {/* Document Statistics */}
            <div className="flex flex-wrap gap-4 text-sm text-muted-foreground">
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
              {showSelection && (
                <div className="flex items-center gap-1">
                  <span className="font-medium">{selectedDocuments.length} of {readyDocuments.length} selected for chat</span>
                </div>
              )}
            </div>
          </CardHeader>
          
          <CardContent className="flex-1 overflow-y-auto p-6 space-y-4">
            {/* Processing Documents */}
            {processingDocuments.length > 0 && (
              <div className="space-y-3">
                <div className="flex items-center gap-2 text-sm font-medium text-muted-foreground">
                  <Clock className="w-4 h-4" />
                  Processing ({processingDocuments.length})
                </div>
                {processingDocuments.map((doc) => (
                  <DocumentItem
                    key={doc.id}
                    document={doc}
                    onDelete={handleDelete}
                    showSelection={false}
                  />
                ))}
              </div>
            )}
            
            {/* Ready Documents */}
            {readyDocuments.length > 0 && (
              <div className="space-y-3">
                <div className="flex items-center gap-2 text-sm font-medium text-muted-foreground">
                  <CheckCircle className="w-4 h-4 text-green-500" />
                  Ready ({readyDocuments.length})
                </div>
                {readyDocuments.map((doc) => (
                  <DocumentItem
                    key={doc.id}
                    document={doc}
                    onDelete={handleDelete}
                    onToggleSelect={showSelection ? toggleDocumentSelection : undefined}
                    isSelected={selectedDocuments.includes(doc.id)}
                    showSelection={showSelection}
                  />
                ))}
              </div>
            )}
            
            {/* Error Documents */}
            {errorDocuments.length > 0 && (
              <div className="space-y-3">
                <div className="flex items-center gap-2 text-sm font-medium text-destructive">
                  <AlertCircle className="w-4 h-4" />
                  Failed ({errorDocuments.length})
                </div>
                {errorDocuments.map((doc) => (
                  <DocumentItem
                    key={doc.id}
                    document={doc}
                    onDelete={handleDelete}
                    showSelection={false}
                  />
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Loading State */}
      {isLoading && documents.length === 0 && (
        <Card className="flex-1 flex items-center justify-center">
          <CardContent className="p-8 text-center">
            <LoadingSpinner size="lg" className="mx-auto mb-4" />
            <h3 className="text-lg font-medium mb-2">Loading Documents</h3>
            <p className="text-muted-foreground">
              Fetching your documents...
            </p>
          </CardContent>
        </Card>
      )}

      {/* Empty State */}
      {documents.length === 0 && !isLoading && (
        <Card className="flex-1 flex items-center justify-center">
          <CardContent className="p-8 text-center">
            <File className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
            <h3 className="text-lg font-medium mb-2">No Documents</h3>
            <p className="text-muted-foreground">
              Upload documents to start using RAG mode
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  )
}