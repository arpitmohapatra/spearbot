"""
Integration tests for document management API endpoints.
"""
import pytest
import pytest_asyncio
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch
from io import BytesIO
import json

from fastapi.testclient import TestClient
from fastapi import UploadFile

from main import app
from services.document_service import document_service, DocumentMetadata
from services.vector_service import vector_service
from database.models import DocumentModel, SessionLocal


@pytest.fixture
def client():
    """Create test client"""
    return TestClient(app)


@pytest.fixture
def temp_upload_dir():
    """Create temporary upload directory"""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def sample_text_file():
    """Create sample text file for upload testing"""
    content = b"This is a sample text file for testing document upload and processing."
    return ("test.txt", content, "text/plain")


@pytest.fixture
def sample_pdf_file():
    """Create sample PDF file for upload testing"""
    # Simple PDF content
    content = b"%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n/Pages 2 0 R\n>>\nendobj\nxref\n0 2\ntrailer\n<<\n/Size 2\n/Root 1 0 R\n>>\nstartxref\n%%EOF"
    return ("test.pdf", content, "application/pdf")


@pytest.fixture
def mock_document_metadata():
    """Mock document metadata for testing"""
    from datetime import datetime
    return DocumentMetadata(
        id="test_doc_id",
        filename="test.txt",
        file_type=".txt",
        size=1000,
        upload_date=datetime.now(),
        chunk_count=5,
        status="ready"
    )


class TestDocumentUploadAPI:
    """Test cases for document upload API endpoint"""
    
    @patch('services.document_service.document_service.upload_document')
    def test_upload_document_success(self, mock_upload, client, sample_text_file, mock_document_metadata):
        """Test successful document upload"""
        mock_upload.return_value = mock_document_metadata
        
        filename, content, content_type = sample_text_file
        
        response = client.post(
            "/api/documents/upload",
            files={"file": (filename, content, content_type)}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "test_doc_id"
        assert data["filename"] == "test.txt"
        assert data["status"] == "ready"
        mock_upload.assert_called_once()
    
    def test_upload_document_no_file(self, client):
        """Test upload without file"""
        response = client.post("/api/documents/upload")
        assert response.status_code == 422  # Validation error
    
    @patch('services.document_service.document_service.upload_document')
    def test_upload_document_processing_error(self, mock_upload, client, sample_text_file):
        """Test upload with processing error"""
        from fastapi import HTTPException
        mock_upload.side_effect = HTTPException(status_code=400, detail="Unsupported file format")
        
        filename, content, content_type = sample_text_file
        
        response = client.post(
            "/api/documents/upload",
            files={"file": (filename, content, content_type)}
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "Unsupported file format" in data["detail"]
    
    @patch('services.document_service.document_service.upload_document')
    def test_upload_document_server_error(self, mock_upload, client, sample_text_file):
        """Test upload with server error"""
        mock_upload.side_effect = Exception("Internal server error")
        
        filename, content, content_type = sample_text_file
        
        response = client.post(
            "/api/documents/upload",
            files={"file": (filename, content, content_type)}
        )
        
        assert response.status_code == 500
        data = response.json()
        assert "Failed to upload document" in data["detail"]


class TestDocumentListAPI:
    """Test cases for document listing API endpoint"""
    
    @patch('services.document_service.document_service.list_documents')
    def test_list_documents_success(self, mock_list, client, mock_document_metadata):
        """Test successful document listing"""
        mock_list.return_value = [mock_document_metadata]
        
        response = client.get("/api/documents/")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["id"] == "test_doc_id"
        assert data[0]["filename"] == "test.txt"
        mock_list.assert_called_once()
    
    @patch('services.document_service.document_service.list_documents')
    def test_list_documents_empty(self, mock_list, client):
        """Test listing when no documents exist"""
        mock_list.return_value = []
        
        response = client.get("/api/documents/")
        
        assert response.status_code == 200
        data = response.json()
        assert data == []
        mock_list.assert_called_once()
    
    @patch('services.document_service.document_service.list_documents')
    def test_list_documents_error(self, mock_list, client):
        """Test listing with server error"""
        mock_list.side_effect = Exception("Database error")
        
        response = client.get("/api/documents/")
        
        assert response.status_code == 500
        data = response.json()
        assert "Failed to list documents" in data["detail"]


class TestDocumentGetAPI:
    """Test cases for getting specific document API endpoint"""
    
    @patch('services.document_service.document_service.get_document')
    def test_get_document_success(self, mock_get, client, mock_document_metadata):
        """Test successful document retrieval"""
        mock_get.return_value = mock_document_metadata
        
        response = client.get("/api/documents/test_doc_id")
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "test_doc_id"
        assert data["filename"] == "test.txt"
        mock_get.assert_called_once_with("test_doc_id")
    
    @patch('services.document_service.document_service.get_document')
    def test_get_document_not_found(self, mock_get, client):
        """Test getting non-existent document"""
        mock_get.return_value = None
        
        response = client.get("/api/documents/nonexistent_id")
        
        assert response.status_code == 404
        data = response.json()
        # Check both possible error formats
        error_message = data.get("message", data.get("detail", ""))
        assert "Document not found" in error_message or "Not Found" in error_message
        mock_get.assert_called_once_with("nonexistent_id")
    
    @patch('services.document_service.document_service.get_document')
    def test_get_document_error(self, mock_get, client):
        """Test getting document with server error"""
        mock_get.side_effect = Exception("Database error")
        
        response = client.get("/api/documents/test_doc_id")
        
        assert response.status_code == 500
        data = response.json()
        assert "Failed to get document" in data["detail"]


class TestDocumentDeleteAPI:
    """Test cases for document deletion API endpoint"""
    
    @patch('services.document_service.document_service.get_document')
    @patch('services.document_service.document_service.delete_document')
    def test_delete_document_success(self, mock_delete, mock_get, client, mock_document_metadata):
        """Test successful document deletion"""
        mock_get.return_value = mock_document_metadata
        mock_delete.return_value = True
        
        response = client.delete("/api/documents/test_doc_id")
        
        assert response.status_code == 200
        data = response.json()
        assert "deleted successfully" in data["message"]
        mock_get.assert_called_once_with("test_doc_id")
        mock_delete.assert_called_once_with("test_doc_id")
    
    @patch('services.document_service.document_service.get_document')
    def test_delete_document_not_found(self, mock_get, client):
        """Test deleting non-existent document"""
        mock_get.return_value = None
        
        response = client.delete("/api/documents/nonexistent_id")
        
        assert response.status_code == 404
        data = response.json()
        # Check both possible error formats
        error_message = data.get("message", data.get("detail", ""))
        assert "Document not found" in error_message or "Not Found" in error_message
        mock_get.assert_called_once_with("nonexistent_id")
    
    @patch('services.document_service.document_service.get_document')
    @patch('services.document_service.document_service.delete_document')
    def test_delete_document_failure(self, mock_delete, mock_get, client, mock_document_metadata):
        """Test document deletion failure"""
        mock_get.return_value = mock_document_metadata
        mock_delete.return_value = False
        
        response = client.delete("/api/documents/test_doc_id")
        
        assert response.status_code == 500
        data = response.json()
        assert "Failed to delete document" in data["detail"]
    
    @patch('services.document_service.document_service.get_document')
    @patch('services.document_service.document_service.delete_document')
    def test_delete_document_error(self, mock_delete, mock_get, client, mock_document_metadata):
        """Test document deletion with server error"""
        mock_get.return_value = mock_document_metadata
        mock_delete.side_effect = Exception("Database error")
        
        response = client.delete("/api/documents/test_doc_id")
        
        assert response.status_code == 500
        data = response.json()
        assert "Failed to delete document" in data["detail"]


class TestDocumentChunksAPI:
    """Test cases for document chunks API endpoint"""
    
    @patch('services.document_service.document_service.get_document')
    @patch('services.vector_service.vector_service.get_document_chunks')
    def test_get_document_chunks_success(self, mock_get_chunks, mock_get_doc, client, mock_document_metadata):
        """Test successful document chunks retrieval"""
        from services.vector_service import DocumentChunk
        
        mock_get_doc.return_value = mock_document_metadata
        mock_chunks = [
            DocumentChunk(
                id="chunk_1",
                document_id="test_doc_id",
                content="First chunk content",
                metadata={"chunk_index": 0},
                chunk_index=0
            ),
            DocumentChunk(
                id="chunk_2",
                document_id="test_doc_id",
                content="Second chunk content",
                metadata={"chunk_index": 1},
                chunk_index=1
            )
        ]
        mock_get_chunks.return_value = mock_chunks
        
        response = client.get("/api/documents/test_doc_id/chunks")
        
        assert response.status_code == 200
        data = response.json()
        assert data["document_id"] == "test_doc_id"
        assert data["chunk_count"] == 2
        assert len(data["chunks"]) == 2
        assert data["chunks"][0]["content"] == "First chunk content"
        mock_get_doc.assert_called_once_with("test_doc_id")
        mock_get_chunks.assert_called_once_with("test_doc_id")
    
    @patch('services.document_service.document_service.get_document')
    def test_get_document_chunks_not_found(self, mock_get_doc, client):
        """Test getting chunks for non-existent document"""
        mock_get_doc.return_value = None
        
        response = client.get("/api/documents/nonexistent_id/chunks")
        
        assert response.status_code == 404
        data = response.json()
        # Check both possible error formats
        error_message = data.get("message", data.get("detail", ""))
        assert "Document not found" in error_message or "Not Found" in error_message


class TestDocumentSearchAPI:
    """Test cases for document search API endpoint"""
    
    @patch('api.documents.ConfigService')
    @patch('api.documents.LLMService')
    @patch('services.vector_service.vector_service.search_similar_chunks')
    def test_search_documents_success(self, mock_search, mock_llm_class, mock_config_class, client):
        """Test successful document search"""
        from services.vector_service import VectorSearchResult, DocumentChunk
        from models.config import LLMConfig
        
        # Mock config service
        mock_config_service = Mock()
        mock_config = LLMConfig(
            provider="openai",
            api_key="test_key",
            endpoint="https://api.openai.com/v1",
            model_name="gpt-3.5-turbo"
        )
        mock_config_service.get_llm_config.return_value = mock_config
        mock_config_class.return_value = mock_config_service
        
        # Mock LLM service
        mock_llm_instance = Mock()
        mock_llm_instance.generate_embedding = AsyncMock(return_value=[0.1, 0.2, 0.3])
        mock_llm_class.return_value = mock_llm_instance
        
        # Mock search results
        mock_chunk = DocumentChunk(
            id="chunk_1",
            document_id="test_doc_id",
            content="Relevant content",
            metadata={"chunk_index": 0},
            chunk_index=0
        )
        mock_result = VectorSearchResult(
            chunk=mock_chunk,
            distance=0.2,
            relevance_score=0.8
        )
        mock_search.return_value = [mock_result]
        
        response = client.post(
            "/api/documents/search",
            params={"query": "test query", "top_k": 5}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["query"] == "test query"
        assert data["results_count"] == 1
        assert len(data["results"]) == 1
        assert data["results"][0]["chunk"]["content"] == "Relevant content"
        mock_search.assert_called_once()
    
    def test_search_documents_empty_query(self, client):
        """Test search with empty query"""
        response = client.post(
            "/api/documents/search",
            params={"query": "", "top_k": 5}
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "Query cannot be empty" in data["detail"]
    
    @patch('services.config_service.ConfigService.get_llm_config')
    def test_search_documents_no_llm_config(self, mock_get_config, client):
        """Test search without LLM configuration"""
        mock_get_config.return_value = None
        
        response = client.post(
            "/api/documents/search",
            params={"query": "test query", "top_k": 5}
        )
        
        assert response.status_code == 500
        data = response.json()
        assert "LLM configuration not found" in data["detail"]


class TestDocumentStatusAPI:
    """Test cases for document status API endpoint"""
    
    @patch('services.document_service.document_service.get_document')
    def test_get_document_status_success(self, mock_get, client, mock_document_metadata):
        """Test successful document status retrieval"""
        mock_get.return_value = mock_document_metadata
        
        response = client.get("/api/documents/test_doc_id/status")
        
        assert response.status_code == 200
        data = response.json()
        assert data["document_id"] == "test_doc_id"
        assert data["filename"] == "test.txt"
        assert data["status"] == "ready"
        assert data["chunk_count"] == 5
        assert data["error_message"] is None
        mock_get.assert_called_once_with("test_doc_id")
    
    @patch('services.document_service.document_service.get_document')
    def test_get_document_status_not_found(self, mock_get, client):
        """Test getting status for non-existent document"""
        mock_get.return_value = None
        
        response = client.get("/api/documents/nonexistent_id/status")
        
        assert response.status_code == 404
        data = response.json()
        # Check both possible error formats
        error_message = data.get("message", data.get("detail", ""))
        assert "Document not found" in error_message or "Not Found" in error_message


class TestDocumentOverviewAPI:
    """Test cases for document overview statistics API endpoint"""
    
    @patch('services.document_service.document_service.list_documents')
    @patch('services.vector_service.vector_service.get_collection_stats')
    def test_get_documents_overview_success(self, mock_get_stats, mock_list, client):
        """Test successful documents overview retrieval"""
        from datetime import datetime
        
        # Mock documents with different statuses
        mock_docs = [
            DocumentMetadata(
                id="doc1", filename="test1.txt", file_type=".txt", size=1000,
                upload_date=datetime.now(), chunk_count=5, status="ready"
            ),
            DocumentMetadata(
                id="doc2", filename="test2.txt", file_type=".txt", size=2000,
                upload_date=datetime.now(), chunk_count=3, status="processing"
            ),
            DocumentMetadata(
                id="doc3", filename="test3.txt", file_type=".txt", size=1500,
                upload_date=datetime.now(), chunk_count=0, status="error"
            )
        ]
        mock_list.return_value = mock_docs
        mock_get_stats.return_value = {"total_chunks": 8}
        
        response = client.get("/api/documents/stats/overview")
        
        assert response.status_code == 200
        data = response.json()
        assert data["total_documents"] == 3
        assert data["ready_documents"] == 1
        assert data["processing_documents"] == 1
        assert data["error_documents"] == 1
        assert data["total_size_bytes"] == 4500
        assert data["total_chunks"] == 8
        assert data["vector_db_chunks"] == 8
        mock_list.assert_called_once()
        mock_get_stats.assert_called_once()
    
    @patch('services.document_service.document_service.list_documents')
    @patch('services.vector_service.vector_service.get_collection_stats')
    def test_get_documents_overview_empty(self, mock_get_stats, mock_list, client):
        """Test documents overview when no documents exist"""
        mock_list.return_value = []
        mock_get_stats.return_value = {"total_chunks": 0}
        
        response = client.get("/api/documents/stats/overview")
        
        assert response.status_code == 200
        data = response.json()
        assert data["total_documents"] == 0
        assert data["ready_documents"] == 0
        assert data["processing_documents"] == 0
        assert data["error_documents"] == 0
        assert data["total_size_bytes"] == 0
        assert data["total_chunks"] == 0
        assert data["vector_db_chunks"] == 0
    
    @patch('services.document_service.document_service.list_documents')
    def test_get_documents_overview_error(self, mock_list, client):
        """Test documents overview with server error"""
        mock_list.side_effect = Exception("Database error")
        
        response = client.get("/api/documents/stats/overview")
        
        assert response.status_code == 500
        data = response.json()
        assert "Failed to get documents overview" in data["detail"]


class TestDocumentAPIIntegration:
    """Integration tests for document API workflows"""
    
    @patch('services.document_service.document_service.upload_document')
    @patch('services.document_service.document_service.list_documents')
    @patch('services.document_service.document_service.get_document')
    @patch('services.document_service.document_service.delete_document')
    def test_document_lifecycle(self, mock_delete, mock_get, mock_list, mock_upload, client, mock_document_metadata):
        """Test complete document lifecycle: upload -> list -> delete"""
        # Mock upload
        mock_upload.return_value = mock_document_metadata
        
        # Mock list (first with document, then empty after deletion)
        mock_list.side_effect = [[mock_document_metadata], []]
        
        # Mock get document for delete operation
        mock_get.return_value = mock_document_metadata
        
        # Mock delete
        mock_delete.return_value = True
        
        # Upload document
        response = client.post(
            "/api/documents/upload",
            files={"file": ("test.txt", b"test content", "text/plain")}
        )
        assert response.status_code == 200
        
        # List documents
        response = client.get("/api/documents/")
        assert response.status_code == 200
        assert len(response.json()) == 1
        
        # Delete document
        response = client.delete("/api/documents/test_doc_id")
        assert response.status_code == 200
        
        # Verify calls
        mock_upload.assert_called_once()
        assert mock_list.call_count == 1
        mock_get.assert_called_once_with("test_doc_id")
        mock_delete.assert_called_once_with("test_doc_id")