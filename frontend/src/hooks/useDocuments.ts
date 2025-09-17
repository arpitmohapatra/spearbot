import { useCallback } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { useDocumentStore } from '@/stores/documentStore'
import { DocumentMetadata } from '@/types'

interface UseDocumentsOptions {
  onSuccess?: (data: any) => void
  onError?: (error: any) => void
}

export function useDocuments({ onSuccess, onError }: UseDocumentsOptions = {}) {
  const queryClient = useQueryClient()
  
  const {
    setDocuments,
    addDocument,
    removeDocument,
    updateDocument,
    setUploadProgress,
    setUploading
  } = useDocumentStore()

  // Fetch documents query
  const {
    data: documents,
    isLoading,
    error,
    refetch: fetchDocuments
  } = useQuery({
    queryKey: ['documents'],
    queryFn: async () => {
      try {
        console.log('useDocuments: Fetching documents...')
        const response = await api.documents.list()
        console.log('useDocuments: API response:', response)
        
        // Handle different response formats
        let docs: DocumentMetadata[] = []
        
        if (Array.isArray(response.data)) {
          // Backend returns documents directly as an array
          docs = response.data as DocumentMetadata[]
        } else if (response.data && Array.isArray(response.data.data)) {
          // Backend returns wrapped response
          docs = response.data.data as DocumentMetadata[]
        } else if (Array.isArray(response)) {
          // Direct array response
          docs = response as DocumentMetadata[]
        }
        
        console.log('useDocuments: Parsed documents:', docs)
        
        setDocuments(docs || [])
        return docs || []
      } catch (err: any) {
        console.error('useDocuments: Failed to fetch documents:', err)
        onError?.(err)
        // Return empty array instead of throwing to prevent undefined data
        setDocuments([])
        return []
      }
    },
    retry: 2,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
    // Ensure we always have a defined value
    initialData: [],
    // Refetch on window focus to keep data fresh
    refetchOnWindowFocus: true,
    // Cache for 30 seconds
    staleTime: 30000
  })

  // Create upload function
  const uploadFunction = useCallback(async (file: File) => {
    console.log('Uploading file:', file.name)
    const response = await api.documents.upload(file)
    console.log('Upload response:', response)
    
    // Backend returns document directly
    return response.data as DocumentMetadata
  }, [])

  // Upload documents mutation
  const uploadMutation = useMutation({
    mutationFn: async (files: File[]) => {
      setUploading(true)
      setUploadProgress(0)

      const results = []
      
      for (let i = 0; i < files.length; i++) {
        const file = files[i]
        
        try {
          const uploadedDoc = await uploadFunction(file)
          addDocument(uploadedDoc)
          results.push(uploadedDoc)
        } catch (error: any) {
          console.error(`Failed to upload ${file.name}:`, error)
          throw error
        }
        
        // Update progress
        const progress = ((i + 1) / files.length) * 100
        setUploadProgress(progress)
      }
      
      return results
    },
    onSuccess: (data) => {
      setUploading(false)
      setUploadProgress(0)
      queryClient.invalidateQueries({ queryKey: ['documents'] })
      onSuccess?.(data)
    },
    onError: (err: any) => {
      setUploading(false)
      setUploadProgress(0)
      onError?.(err)
    }
  })

  // Delete document mutation
  const deleteMutation = useMutation({
    mutationFn: async (documentId: string) => {
      await api.documents.delete(documentId)
      return documentId
    },
    onSuccess: (documentId) => {
      removeDocument(documentId)
      queryClient.invalidateQueries({ queryKey: ['documents'] })
      onSuccess?.({ documentId })
    },
    onError: (err: any) => {
      onError?.(err)
    }
  })

  // Wrapper functions
  const uploadDocuments = useCallback(async (files: File[]) => {
    return uploadMutation.mutateAsync(files)
  }, [uploadMutation])

  const deleteDocument = useCallback(async (documentId: string) => {
    return deleteMutation.mutateAsync(documentId)
  }, [deleteMutation])

  return {
    documents,
    isLoading,
    error,
    fetchDocuments,
    uploadDocuments,
    deleteDocument,
    isUploading: uploadMutation.isPending,
    isDeleting: deleteMutation.isPending
  }
}