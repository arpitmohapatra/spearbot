import { create } from 'zustand'
import { devtools } from 'zustand/middleware'
import { DocumentState, DocumentMetadata } from '@/types'

interface DocumentStore extends DocumentState {
  setDocuments: (documents: DocumentMetadata[]) => void
  addDocument: (document: DocumentMetadata) => void
  removeDocument: (documentId: string) => void
  updateDocument: (documentId: string, updates: Partial<DocumentMetadata>) => void
  setSelectedDocuments: (documentIds: string[]) => void
  toggleDocumentSelection: (documentId: string) => void
  setUploadProgress: (progress: number) => void
  setUploading: (uploading: boolean) => void
}

export const useDocumentStore = create<DocumentStore>()(
  devtools(
    (set) => ({
      // Initial state
      documents: [],
      selectedDocuments: [],
      uploadProgress: 0,
      isUploading: false,

      // Actions
      setDocuments: (documents) => {
        console.log('DocumentStore: Setting documents:', documents)
        return set((state) => ({ ...state, documents }), false, 'setDocuments')
      },

      addDocument: (document) =>
        set(
          (state) => ({
            ...state,
            documents: [...(state.documents || []), document],
          }),
          false,
          'addDocument'
        ),

      removeDocument: (documentId) =>
        set(
          (state) => ({
            ...state,
            documents: (state.documents || []).filter((doc) => doc.id !== documentId),
            selectedDocuments: (state.selectedDocuments || []).filter((id) => id !== documentId),
          }),
          false,
          'removeDocument'
        ),

      updateDocument: (documentId, updates) =>
        set(
          (state) => ({
            ...state,
            documents: (state.documents || []).map((doc) =>
              doc.id === documentId ? { ...doc, ...updates } : doc
            ),
          }),
          false,
          'updateDocument'
        ),

      setSelectedDocuments: (documentIds) =>
        set(
          (state) => ({ ...state, selectedDocuments: documentIds }),
          false,
          'setSelectedDocuments'
        ),

      toggleDocumentSelection: (documentId) =>
        set(
          (state) => {
            const selectedDocs = state.selectedDocuments || []
            const isSelected = selectedDocs.includes(documentId)
            return {
              ...state,
              selectedDocuments: isSelected
                ? selectedDocs.filter((id) => id !== documentId)
                : [...selectedDocs, documentId],
            }
          },
          false,
          'toggleDocumentSelection'
        ),

      setUploadProgress: (progress) =>
        set((state) => ({ ...state, uploadProgress: progress }), false, 'setUploadProgress'),

      setUploading: (uploading) =>
        set((state) => ({ ...state, isUploading: uploading }), false, 'setUploading'),
    }),
    {
      name: 'document-store',
    }
  )
)