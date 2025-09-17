"""
Integration tests for vector service operations.
"""
import pytest
import pytest_asyncio
import asyncio
import tempfile
import shutil
from typing import List
from services.vector_service import VectorService, DocumentChunk, VectorSearchResult


@pytest_asyncio.fixture
async def vector_service():
    """Create a temporary vector service for testing"""
    temp_dir = tempfile.mkdtemp()
    service = VectorService(persist_directory=temp_dir)
    await service.initialize()
    yield service
    # Cleanup
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def sample_embeddings():
    """Sample embeddings for testing"""
    return [
        [0.1, 0.2, 0.3, 0.4, 0.5],  # Embedding 1
        [0.2, 0.3, 0.4, 0.5, 0.6],  # Embedding 2
        [0.3, 0.4, 0.5, 0.6, 0.7],  # Embedding 3
    ]


@pytest.fixture
def sample_chunks():
    """Sample document chunks for testing"""
    return [
        "This is the first chunk of the document about machine learning.",
        "The second chunk discusses neural networks and deep learning.",
        "The third chunk covers natural language processing applications."
    ]


@pytest.fixture
def sample_metadata():
    """Sample metadata for testing"""
    return [
        {"page": 1, "section": "introduction"},
        {"page": 2, "section": "neural_networks"},
        {"page": 3, "section": "nlp"}
    ]


class TestVectorService:
    """Test cases for VectorService"""
    
    @pytest.mark.asyncio
    async def test_initialization(self, vector_service):
        """Test vector service initialization"""
        assert vector_service.client is not None
        assert vector_service.collection is not None
        assert vector_service.collection_name == "document_chunks"
    
    @pytest.mark.asyncio
    async def test_add_document_chunks(self, vector_service, sample_chunks, sample_embeddings, sample_metadata):
        """Test adding document chunks to vector storage"""
        document_id = "test_doc_1"
        
        chunk_ids = await vector_service.add_document_chunks(
            document_id=document_id,
            chunks=sample_chunks,
            embeddings=sample_embeddings,
            metadata_list=sample_metadata
        )
        
        assert len(chunk_ids) == 3
        assert all(chunk_id.startswith(f"{document_id}_chunk_") for chunk_id in chunk_ids)
        
        # Verify chunks were added
        stats = await vector_service.get_collection_stats()
        assert stats["total_chunks"] == 3
    
    @pytest.mark.asyncio
    async def test_get_document_chunks(self, vector_service, sample_chunks, sample_embeddings, sample_metadata):
        """Test retrieving document chunks"""
        document_id = "test_doc_2"
        
        # Add chunks first
        await vector_service.add_document_chunks(
            document_id=document_id,
            chunks=sample_chunks,
            embeddings=sample_embeddings,
            metadata_list=sample_metadata
        )
        
        # Retrieve chunks
        chunks = await vector_service.get_document_chunks(document_id)
        
        assert len(chunks) == 3
        assert all(isinstance(chunk, DocumentChunk) for chunk in chunks)
        assert chunks[0].content == sample_chunks[0]
        assert chunks[0].document_id == document_id
        assert chunks[0].chunk_index == 0
    
    @pytest.mark.asyncio
    async def test_search_similar_chunks(self, vector_service, sample_chunks, sample_embeddings, sample_metadata):
        """Test searching for similar chunks"""
        document_id = "test_doc_3"
        
        # Add chunks first
        await vector_service.add_document_chunks(
            document_id=document_id,
            chunks=sample_chunks,
            embeddings=sample_embeddings,
            metadata_list=sample_metadata
        )
        
        # Search with similar embedding
        query_embedding = [0.15, 0.25, 0.35, 0.45, 0.55]  # Similar to first embedding
        results = await vector_service.search_similar_chunks(
            query_embedding=query_embedding,
            top_k=2
        )
        
        assert len(results) <= 2
        assert all(isinstance(result, VectorSearchResult) for result in results)
        assert all(0 <= result.relevance_score <= 1 for result in results)
        assert all(result.distance >= 0 for result in results)
    
    @pytest.mark.asyncio
    async def test_search_with_document_filter(self, vector_service, sample_chunks, sample_embeddings, sample_metadata):
        """Test searching with document ID filter"""
        document_id_1 = "test_doc_4a"
        document_id_2 = "test_doc_4b"
        
        # Add chunks for two different documents
        await vector_service.add_document_chunks(
            document_id=document_id_1,
            chunks=sample_chunks[:2],
            embeddings=sample_embeddings[:2],
            metadata_list=sample_metadata[:2]
        )
        
        await vector_service.add_document_chunks(
            document_id=document_id_2,
            chunks=sample_chunks[2:],
            embeddings=sample_embeddings[2:],
            metadata_list=sample_metadata[2:]
        )
        
        # Search with document filter
        query_embedding = [0.15, 0.25, 0.35, 0.45, 0.55]
        results = await vector_service.search_similar_chunks(
            query_embedding=query_embedding,
            top_k=5,
            document_ids=[document_id_1]
        )
        
        # Should only return chunks from document_id_1
        assert all(result.chunk.document_id == document_id_1 for result in results)
    
    @pytest.mark.asyncio
    async def test_delete_document_chunks(self, vector_service, sample_chunks, sample_embeddings, sample_metadata):
        """Test deleting document chunks"""
        document_id = "test_doc_5"
        
        # Add chunks first
        await vector_service.add_document_chunks(
            document_id=document_id,
            chunks=sample_chunks,
            embeddings=sample_embeddings,
            metadata_list=sample_metadata
        )
        
        # Verify chunks exist
        chunks_before = await vector_service.get_document_chunks(document_id)
        assert len(chunks_before) == 3
        
        # Delete chunks
        deleted_count = await vector_service.delete_document_chunks(document_id)
        assert deleted_count == 3
        
        # Verify chunks are deleted
        chunks_after = await vector_service.get_document_chunks(document_id)
        assert len(chunks_after) == 0
    
    @pytest.mark.asyncio
    async def test_collection_stats(self, vector_service, sample_chunks, sample_embeddings, sample_metadata):
        """Test getting collection statistics"""
        # Initially empty
        stats = await vector_service.get_collection_stats()
        initial_count = stats["total_chunks"]
        
        # Add some chunks
        await vector_service.add_document_chunks(
            document_id="test_doc_6",
            chunks=sample_chunks,
            embeddings=sample_embeddings,
            metadata_list=sample_metadata
        )
        
        # Check updated stats
        stats = await vector_service.get_collection_stats()
        assert stats["total_chunks"] == initial_count + 3
        assert stats["collection_name"] == "document_chunks"
    
    @pytest.mark.asyncio
    async def test_empty_search(self, vector_service):
        """Test searching in empty collection"""
        query_embedding = [0.1, 0.2, 0.3, 0.4, 0.5]
        results = await vector_service.search_similar_chunks(
            query_embedding=query_embedding,
            top_k=5
        )
        
        assert len(results) == 0
    
    @pytest.mark.asyncio
    async def test_delete_nonexistent_document(self, vector_service):
        """Test deleting chunks for non-existent document"""
        deleted_count = await vector_service.delete_document_chunks("nonexistent_doc")
        assert deleted_count == 0


class TestDocumentChunk:
    """Test cases for DocumentChunk model"""
    
    def test_document_chunk_creation(self):
        """Test creating a DocumentChunk instance"""
        chunk = DocumentChunk(
            id="chunk_1",
            document_id="doc_1",
            content="Test content",
            metadata={"page": 1},
            chunk_index=0
        )
        
        assert chunk.id == "chunk_1"
        assert chunk.document_id == "doc_1"
        assert chunk.content == "Test content"
        assert chunk.metadata == {"page": 1}
        assert chunk.chunk_index == 0
    
    def test_document_chunk_json_serialization(self):
        """Test JSON serialization of DocumentChunk"""
        from datetime import datetime
        
        chunk = DocumentChunk(
            id="chunk_1",
            document_id="doc_1",
            content="Test content",
            metadata={"page": 1, "created_at": datetime.now()},
            chunk_index=0
        )
        
        # Should not raise an exception
        json_data = chunk.model_dump()
        assert json_data["id"] == "chunk_1"
        assert json_data["content"] == "Test content"


class TestVectorSearchResult:
    """Test cases for VectorSearchResult model"""
    
    def test_vector_search_result_creation(self):
        """Test creating a VectorSearchResult instance"""
        chunk = DocumentChunk(
            id="chunk_1",
            document_id="doc_1",
            content="Test content",
            metadata={"page": 1},
            chunk_index=0
        )
        
        result = VectorSearchResult(
            chunk=chunk,
            distance=0.5,
            relevance_score=0.8
        )
        
        assert result.chunk == chunk
        assert result.distance == 0.5
        assert result.relevance_score == 0.8