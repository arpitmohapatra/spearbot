"""
Document management API endpoints for upload, listing, retrieval, and deletion.
"""
from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from typing import List, Optional
import logging

from services.document_service import document_service, DocumentMetadata
from services.vector_service import vector_service, VectorSearchResult
from services.llm_service import LLMService
from services.config_service import ConfigService
from models.base import BaseResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentMetadata)
async def upload_document(file: UploadFile = File(...)):
    """
    Upload and process a document for RAG functionality.
    
    Supported formats: PDF, DOCX, TXT, MD
    """
    try:
        logger.info(f"Uploading document: {file.filename}")
        
        # Validate file
        if not file.filename:
            raise HTTPException(status_code=400, detail="No file provided")
        
        # Upload and process document
        document_metadata = await document_service.upload_document(file)
        
        logger.info(f"Successfully uploaded document {document_metadata.id}")
        return document_metadata
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading document: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to upload document: {str(e)}")


@router.get("/", response_model=List[DocumentMetadata])
async def list_documents():
    """
    List all uploaded documents with their metadata and status.
    """
    try:
        logger.info("Listing all documents")
        documents = await document_service.list_documents()
        
        logger.info(f"Found {len(documents)} documents")
        return documents
        
    except Exception as e:
        logger.error(f"Error listing documents: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list documents: {str(e)}")


@router.get("/{document_id}", response_model=DocumentMetadata)
async def get_document(document_id: str):
    """
    Get detailed information about a specific document.
    """
    try:
        logger.info(f"Getting document: {document_id}")
        
        document = await document_service.get_document(document_id)
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        logger.info(f"Retrieved document {document_id}")
        return document
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get document: {str(e)}")


@router.delete("/{document_id}", response_model=BaseResponse)
async def delete_document(document_id: str):
    """
    Delete a document and all its associated chunks from the vector database.
    """
    try:
        logger.info(f"Deleting document: {document_id}")
        
        # Check if document exists
        document = await document_service.get_document(document_id)
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Delete document
        success = await document_service.delete_document(document_id)
        
        if success:
            logger.info(f"Successfully deleted document {document_id}")
            return BaseResponse(message=f"Document {document_id} deleted successfully")
        else:
            raise HTTPException(status_code=500, detail="Failed to delete document")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete document: {str(e)}")


@router.get("/{document_id}/chunks")
async def get_document_chunks(document_id: str):
    """
    Get all chunks for a specific document.
    """
    try:
        logger.info(f"Getting chunks for document: {document_id}")
        
        # Check if document exists
        document = await document_service.get_document(document_id)
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Get chunks from vector service
        chunks = await vector_service.get_document_chunks(document_id)
        
        logger.info(f"Retrieved {len(chunks)} chunks for document {document_id}")
        return {
            "document_id": document_id,
            "chunk_count": len(chunks),
            "chunks": chunks
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting chunks for document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get document chunks: {str(e)}")


@router.post("/search")
async def search_documents(
    query: str,
    top_k: int = Query(default=5, ge=1, le=20, description="Number of results to return"),
    document_ids: Optional[List[str]] = Query(default=None, description="Filter by specific document IDs")
):
    """
    Search for relevant document chunks based on a query.
    
    This endpoint performs semantic search across all uploaded documents
    or optionally filters by specific document IDs.
    """
    try:
        logger.info(f"Searching documents with query: '{query}' (top_k={top_k})")
        
        if not query.strip():
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        
        # Get LLM service for generating query embedding
        config_service = ConfigService()
        llm_config = config_service.get_llm_config()
        if not llm_config or not llm_config.api_key:
            raise HTTPException(status_code=500, detail="LLM configuration not found")
        
        llm_service = LLMService(llm_config)
        
        # Generate embedding for the query
        query_embedding = await llm_service.generate_embedding(query)
        
        # Search for similar chunks
        search_results = await vector_service.search_similar_chunks(
            query_embedding=query_embedding,
            top_k=top_k,
            document_ids=document_ids
        )
        
        logger.info(f"Found {len(search_results)} relevant chunks")
        
        return {
            "query": query,
            "results_count": len(search_results),
            "results": search_results
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error searching documents: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to search documents: {str(e)}")


@router.get("/{document_id}/status")
async def get_document_status(document_id: str):
    """
    Get the processing status of a specific document.
    """
    try:
        logger.info(f"Getting status for document: {document_id}")
        
        document = await document_service.get_document(document_id)
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        status_info = {
            "document_id": document_id,
            "filename": document.filename,
            "status": document.status,
            "chunk_count": document.chunk_count,
            "upload_date": document.upload_date,
            "error_message": document.error_message
        }
        
        logger.info(f"Document {document_id} status: {document.status}")
        return status_info
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting document status {document_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get document status: {str(e)}")


@router.get("/stats/overview")
async def get_documents_overview():
    """
    Get overview statistics about all documents.
    """
    try:
        logger.info("Getting documents overview")
        
        # Get all documents
        documents = await document_service.list_documents()
        
        # Get vector database stats
        vector_stats = await vector_service.get_collection_stats()
        
        # Calculate statistics
        total_documents = len(documents)
        ready_documents = len([d for d in documents if d.status == "ready"])
        processing_documents = len([d for d in documents if d.status == "processing"])
        error_documents = len([d for d in documents if d.status == "error"])
        total_size = sum(d.size for d in documents)
        total_chunks = sum(d.chunk_count for d in documents)
        
        overview = {
            "total_documents": total_documents,
            "ready_documents": ready_documents,
            "processing_documents": processing_documents,
            "error_documents": error_documents,
            "total_size_bytes": total_size,
            "total_chunks": total_chunks,
            "vector_db_chunks": vector_stats.get("total_chunks", 0)
        }
        
        logger.info(f"Documents overview: {total_documents} total, {ready_documents} ready")
        return overview
        
    except Exception as e:
        logger.error(f"Error getting documents overview: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get documents overview: {str(e)}")