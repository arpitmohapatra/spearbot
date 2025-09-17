"""
Vector storage service using ChromaDB for document embeddings and retrieval.
"""
import chromadb
from chromadb.config import Settings
from typing import List, Dict, Optional, Any
import uuid
from datetime import datetime
import logging
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class DocumentChunk(BaseModel):
    """Document chunk data model"""
    id: str
    document_id: str
    content: str
    metadata: Dict[str, Any]
    chunk_index: int
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class VectorSearchResult(BaseModel):
    """Vector search result model"""
    chunk: DocumentChunk
    distance: float
    relevance_score: float


class VectorService:
    """Service for managing vector storage operations with ChromaDB"""
    
    def __init__(self, persist_directory: str = "./chroma_db"):
        """Initialize ChromaDB client and collection"""
        self.persist_directory = persist_directory
        self.client = None
        self.collection = None
        self.collection_name = "document_chunks"
        
    async def initialize(self):
        """Initialize ChromaDB client and collection"""
        try:
            # Initialize ChromaDB client with persistence
            self.client = chromadb.PersistentClient(
                path=self.persist_directory,
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            # Get or create collection
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={"description": "Document chunks for RAG functionality"}
            )
            
            logger.info(f"ChromaDB initialized with collection: {self.collection_name}")
            
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            raise
    
    async def add_document_chunks(
        self, 
        document_id: str, 
        chunks: List[str], 
        embeddings: List[List[float]], 
        metadata_list: List[Dict[str, Any]]
    ) -> List[str]:
        """Add document chunks to vector storage"""
        if not self.collection:
            await self.initialize()
            
        try:
            # Generate unique IDs for chunks
            chunk_ids = [f"{document_id}_chunk_{i}" for i in range(len(chunks))]
            
            # Prepare metadata with document_id and chunk_index
            enhanced_metadata = []
            for i, metadata in enumerate(metadata_list):
                enhanced_metadata.append({
                    **metadata,
                    "document_id": document_id,
                    "chunk_index": i,
                    "created_at": datetime.now().isoformat()
                })
            
            # Add to ChromaDB collection
            self.collection.add(
                ids=chunk_ids,
                documents=chunks,
                embeddings=embeddings,
                metadatas=enhanced_metadata
            )
            
            logger.info(f"Added {len(chunks)} chunks for document {document_id}")
            return chunk_ids
            
        except Exception as e:
            logger.error(f"Failed to add document chunks: {e}")
            raise
    
    async def search_similar_chunks(
        self, 
        query_embedding: List[float], 
        top_k: int = 5,
        document_ids: Optional[List[str]] = None
    ) -> List[VectorSearchResult]:
        """Search for similar document chunks"""
        if not self.collection:
            await self.initialize()
            
        try:
            # Prepare where clause for filtering by document_ids if provided
            where_clause = None
            if document_ids:
                where_clause = {"document_id": {"$in": document_ids}}
            
            # Query ChromaDB
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=where_clause,
                include=["documents", "metadatas", "distances"]
            )
            
            # Convert results to VectorSearchResult objects
            search_results = []
            if results["ids"] and len(results["ids"]) > 0:
                for i in range(len(results["ids"][0])):
                    chunk_id = results["ids"][0][i]
                    content = results["documents"][0][i]
                    metadata = results["metadatas"][0][i]
                    distance = results["distances"][0][i]
                    
                    # Calculate relevance score (inverse of distance, normalized)
                    relevance_score = max(0, 1 - distance)
                    
                    chunk = DocumentChunk(
                        id=chunk_id,
                        document_id=metadata["document_id"],
                        content=content,
                        metadata=metadata,
                        chunk_index=metadata["chunk_index"]
                    )
                    
                    search_results.append(VectorSearchResult(
                        chunk=chunk,
                        distance=distance,
                        relevance_score=relevance_score
                    ))
            
            logger.info(f"Found {len(search_results)} similar chunks")
            return search_results
            
        except Exception as e:
            logger.error(f"Failed to search similar chunks: {e}")
            raise
    
    async def delete_document_chunks(self, document_id: str) -> int:
        """Delete all chunks for a specific document"""
        if not self.collection:
            await self.initialize()
            
        try:
            # Get all chunk IDs for the document
            results = self.collection.get(
                where={"document_id": document_id},
                include=["metadatas"]
            )
            
            if results["ids"]:
                chunk_ids = results["ids"]
                self.collection.delete(ids=chunk_ids)
                logger.info(f"Deleted {len(chunk_ids)} chunks for document {document_id}")
                return len(chunk_ids)
            
            return 0
            
        except Exception as e:
            logger.error(f"Failed to delete document chunks: {e}")
            raise
    
    async def get_document_chunks(self, document_id: str) -> List[DocumentChunk]:
        """Get all chunks for a specific document"""
        if not self.collection:
            await self.initialize()
            
        try:
            results = self.collection.get(
                where={"document_id": document_id},
                include=["documents", "metadatas"]
            )
            
            chunks = []
            if results["ids"]:
                for i in range(len(results["ids"])):
                    chunk_id = results["ids"][i]
                    content = results["documents"][i]
                    metadata = results["metadatas"][i]
                    
                    chunks.append(DocumentChunk(
                        id=chunk_id,
                        document_id=metadata["document_id"],
                        content=content,
                        metadata=metadata,
                        chunk_index=metadata["chunk_index"]
                    ))
            
            # Sort by chunk_index
            chunks.sort(key=lambda x: x.chunk_index)
            return chunks
            
        except Exception as e:
            logger.error(f"Failed to get document chunks: {e}")
            raise
    
    async def get_collection_stats(self) -> Dict[str, Any]:
        """Get collection statistics"""
        if not self.collection:
            await self.initialize()
            
        try:
            count = self.collection.count()
            return {
                "total_chunks": count,
                "collection_name": self.collection_name
            }
        except Exception as e:
            logger.error(f"Failed to get collection stats: {e}")
            raise
    
    async def reset_collection(self):
        """Reset the collection (delete all data) - use with caution"""
        if not self.collection:
            await self.initialize()
            
        try:
            self.client.delete_collection(self.collection_name)
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"description": "Document chunks for RAG functionality"}
            )
            logger.info("Collection reset successfully")
        except Exception as e:
            logger.error(f"Failed to reset collection: {e}")
            raise


# Global vector service instance
vector_service = VectorService()