"""
Tests for document processing service.
"""
import pytest
import pytest_asyncio
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch
from io import BytesIO

from fastapi import UploadFile
from services.document_service import DocumentService, DocumentProcessingError, DocumentMetadata
from database.models import DocumentModel, SessionLocal


@pytest_asyncio.fixture
async def document_service():
    """Create a temporary document service for testing"""
    temp_dir = tempfile.mkdtemp()
    service = DocumentService(upload_directory=temp_dir)
    yield service
    # Cleanup
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def mock_llm_service():
    """Mock LLM service for testing"""
    mock_service = Mock()
    mock_service.generate_embedding = AsyncMock(return_value=[0.1, 0.2, 0.3, 0.4, 0.5])
    return mock_service


@pytest.fixture
def sample_text_file():
    """Create a sample text file for testing"""
    content = b"This is a sample text file for testing document processing."
    file_obj = BytesIO(content)
    upload_file = UploadFile(filename="test.txt", file=file_obj)
    return upload_file


@pytest.fixture
def sample_pdf_content():
    """Sample PDF content for testing"""
    return b"%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n/Pages 2 0 R\n>>\nendobj\n2 0 obj\n<<\n/Type /Pages\n/Kids [3 0 R]\n/Count 1\n>>\nendobj\n3 0 obj\n<<\n/Type /Page\n/Parent 2 0 R\n/MediaBox [0 0 612 792]\n/Contents 4 0 R\n>>\nendobj\n4 0 obj\n<<\n/Length 44\n>>\nstream\nBT\n/F1 12 Tf\n72 720 Td\n(Hello World) Tj\nET\nendstream\nendobj\nxref\n0 5\n0000000000 65535 f \n0000000009 00000 n \n0000000058 00000 n \n0000000115 00000 n \n0000000206 00000 n \ntrailer\n<<\n/Size 5\n/Root 1 0 R\n>>\nstartxref\n299\n%%EOF"


class TestDocumentService:
    """Test cases for DocumentService"""
    
    @pytest.mark.asyncio
    async def test_initialization(self, document_service):
        """Test document service initialization"""
        assert document_service.upload_directory.exists()
        assert document_service.supported_formats == {'.pdf', '.docx', '.txt', '.md'}
        assert document_service.chunk_size == 1000
        assert document_service.chunk_overlap == 200
    
    @pytest.mark.asyncio
    async def test_unsupported_file_format(self, document_service):
        """Test upload with unsupported file format"""
        content = b"test content"
        file_obj = BytesIO(content)
        upload_file = UploadFile(filename="test.xyz", file=file_obj)
        
        with pytest.raises(Exception):  # Should raise HTTPException
            await document_service.upload_document(upload_file)
    
    @pytest.mark.asyncio
    async def test_extract_txt_text(self, document_service):
        """Test text extraction from TXT file"""
        # Create a temporary text file
        temp_file = document_service.upload_directory / "test.txt"
        test_content = "This is a test text file.\nWith multiple lines."
        
        with open(temp_file, 'w', encoding='utf-8') as f:
            f.write(test_content)
        
        extracted_text = await document_service._extract_text(temp_file, '.txt')
        assert extracted_text == test_content
    
    @pytest.mark.asyncio
    async def test_extract_md_text(self, document_service):
        """Test text extraction from Markdown file"""
        # Create a temporary markdown file
        temp_file = document_service.upload_directory / "test.md"
        md_content = "# Test Header\n\nThis is **bold** text with *italic* text."
        
        with open(temp_file, 'w', encoding='utf-8') as f:
            f.write(md_content)
        
        extracted_text = await document_service._extract_text(temp_file, '.md')
        # Should contain the text without markdown formatting
        assert "Test Header" in extracted_text
        assert "bold" in extracted_text
        assert "italic" in extracted_text
    
    def test_create_chunks(self, document_service):
        """Test text chunking functionality"""
        # Create a long text that will be split into chunks
        long_text = "This is a test sentence. " * 50  # 1250 characters
        
        chunks = document_service._create_chunks(long_text)
        
        assert len(chunks) > 1  # Should create multiple chunks
        assert all(len(chunk.content) <= document_service.chunk_size + document_service.chunk_overlap for chunk in chunks)
        assert all(chunk.chunk_index == i for i, chunk in enumerate(chunks))
    
    def test_split_into_sentences(self, document_service):
        """Test sentence splitting"""
        text = "First sentence. Second sentence! Third sentence? Fourth sentence."
        sentences = document_service._split_into_sentences(text)
        
        assert len(sentences) == 4
        assert "First sentence" in sentences[0]
        assert "Second sentence" in sentences[1]
        assert "Third sentence" in sentences[2]
        assert "Fourth sentence" in sentences[3]
    
    def test_get_overlap_text(self, document_service):
        """Test overlap text extraction"""
        text = "This is a long text for testing overlap functionality."
        overlap = document_service._get_overlap_text(text, 20)
        
        assert len(overlap) == 20
        assert overlap == text[-20:]
        
        # Test with text shorter than overlap size
        short_text = "Short text"
        overlap_short = document_service._get_overlap_text(short_text, 20)
        assert overlap_short == short_text
    
    @pytest.mark.asyncio
    @patch('services.document_service.vector_service')
    async def test_generate_embeddings_mock(self, mock_vector_service, document_service, mock_llm_service):
        """Test embedding generation with mocked LLM service"""
        with patch.object(document_service, '_get_llm_service', return_value=mock_llm_service):
            texts = ["First chunk", "Second chunk", "Third chunk"]
            embeddings = await document_service._generate_embeddings(texts)
            
            assert len(embeddings) == 3
            assert all(len(embedding) == 5 for embedding in embeddings)
            assert mock_llm_service.generate_embedding.call_count == 3
    
    @pytest.mark.asyncio
    async def test_list_documents_empty(self, document_service):
        """Test listing documents when none exist"""
        # Clear any existing documents
        with SessionLocal() as db:
            db.query(DocumentModel).delete()
            db.commit()
        
        documents = await document_service.list_documents()
        assert documents == []
    
    @pytest.mark.asyncio
    async def test_get_nonexistent_document(self, document_service):
        """Test getting a document that doesn't exist"""
        document = await document_service.get_document("nonexistent_id")
        assert document is None
    
    @pytest.mark.asyncio
    async def test_delete_nonexistent_document(self, document_service):
        """Test deleting a document that doesn't exist"""
        with patch('services.document_service.vector_service') as mock_vector_service:
            mock_vector_service.delete_document_chunks = AsyncMock(return_value=0)
            
            result = await document_service.delete_document("nonexistent_id")
            assert result is False
    
    def test_db_to_metadata_conversion(self, document_service):
        """Test conversion from database model to metadata model"""
        from datetime import datetime
        
        # Create a mock database document
        db_doc = DocumentModel(
            id="test_id",
            filename="test.txt",
            file_type=".txt",
            size=1000,
            upload_date=datetime.now(),
            chunk_count=5,
            status="ready",
            error_message=None
        )
        db_doc.set_metadata({"test": "value"})
        
        metadata = document_service._db_to_metadata(db_doc)
        
        assert isinstance(metadata, DocumentMetadata)
        assert metadata.id == "test_id"
        assert metadata.filename == "test.txt"
        assert metadata.file_type == ".txt"
        assert metadata.size == 1000
        assert metadata.chunk_count == 5
        assert metadata.status == "ready"
        assert metadata.error_message is None
        assert metadata.metadata == {"test": "value"}


class TestDocumentChunk:
    """Test cases for DocumentChunk model"""
    
    def test_document_chunk_creation(self):
        """Test creating a DocumentChunk instance"""
        from services.document_service import DocumentChunk
        
        chunk = DocumentChunk(
            content="Test chunk content",
            metadata={"page": 1, "section": "intro"},
            chunk_index=0
        )
        
        assert chunk.content == "Test chunk content"
        assert chunk.metadata == {"page": 1, "section": "intro"}
        assert chunk.chunk_index == 0


class TestDocumentMetadata:
    """Test cases for DocumentMetadata model"""
    
    def test_document_metadata_creation(self):
        """Test creating a DocumentMetadata instance"""
        from datetime import datetime
        
        metadata = DocumentMetadata(
            id="test_id",
            filename="test.txt",
            file_type=".txt",
            size=1000,
            upload_date=datetime.now(),
            chunk_count=5,
            status="ready"
        )
        
        assert metadata.id == "test_id"
        assert metadata.filename == "test.txt"
        assert metadata.file_type == ".txt"
        assert metadata.size == 1000
        assert metadata.chunk_count == 5
        assert metadata.status == "ready"
        assert metadata.error_message is None
        assert metadata.metadata is None


class TestDocumentProcessingError:
    """Test cases for DocumentProcessingError exception"""
    
    def test_document_processing_error(self):
        """Test DocumentProcessingError exception"""
        error = DocumentProcessingError("Test error message")
        assert str(error) == "Test error message"
        assert isinstance(error, Exception)