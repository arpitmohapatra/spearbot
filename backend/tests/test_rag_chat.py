import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime
from uuid import uuid4

from services.chat_service import ChatService
from services.config_service import ConfigService
from services.llm_service import LLMResponse
from services.vector_service import VectorSearchResult, DocumentChunk
from models.chat import Message, ChatResponse, ConversationHistory
from models.config import LLMConfig
from exceptions.base import ValidationError, ExternalServiceError


class TestRAGChat:
    """Test cases for RAG mode chat functionality"""
    
    @pytest.fixture
    def mock_config_service(self):
        """Mock config service"""
        config_service = Mock(spec=ConfigService)
        config_service.get_llm_config = AsyncMock(return_value=LLMConfig(
            provider="openai",
            api_key="test-key",
            endpoint="https://api.openai.com/v1",
            model_name="gpt-3.5-turbo",
            temperature=0.7,
            max_tokens=4000,
            timeout=30
        ))
        return config_service
    
    @pytest.fixture
    def mock_llm_service(self):
        """Mock LLM service"""
        llm_service = Mock()
        llm_service.chat_completion = AsyncMock(return_value=LLMResponse(
            content="Based on the provided documents, the answer is...",
            model="gpt-3.5-turbo",
            usage={"prompt_tokens": 50, "completion_tokens": 20, "total_tokens": 70}
        ))
        llm_service.generate_embedding = AsyncMock(return_value=[0.1, 0.2, 0.3] * 512)  # Mock embedding
        llm_service.close = AsyncMock()
        return llm_service
    
    @pytest.fixture
    def mock_vector_service(self):
        """Mock vector service"""
        vector_service = Mock()
        
        # Mock search results
        mock_chunk = DocumentChunk(
            id="doc1_chunk_0",
            document_id="doc1",
            content="This is relevant content from the document that answers the user's question.",
            metadata={"filename": "test.pdf", "chunk_index": 0},
            chunk_index=0
        )
        
        mock_result = VectorSearchResult(
            chunk=mock_chunk,
            distance=0.2,
            relevance_score=0.8
        )
        
        vector_service.search_similar_chunks = AsyncMock(return_value=[mock_result])
        return vector_service
    
    @pytest.fixture
    def chat_service(self, mock_config_service):
        """Create chat service instance"""
        return ChatService(mock_config_service)
    
    @pytest.mark.asyncio
    async def test_rag_mode_chat_success(self, chat_service, mock_llm_service, mock_vector_service):
        """Test successful RAG mode chat with document context"""
        with patch('services.chat_service.LLMServiceFactory.create_service', return_value=mock_llm_service), \
             patch('services.chat_service.vector_service', mock_vector_service), \
             patch.object(chat_service, '_get_conversation_history') as mock_get_history, \
             patch.object(chat_service, '_save_messages') as mock_save_messages:
            
            # Mock conversation history
            mock_get_history.return_value = ConversationHistory(
                conversation_id="test-conv-id",
                messages=[],
                mode="rag",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            mock_save_messages.return_value = None
            
            # Test RAG chat
            response = await chat_service.rag_mode_chat(
                message="What is the main topic of the document?",
                conversation_id="test-conv-id",
                document_ids=["doc1"]
            )
            
            # Assertions
            assert isinstance(response, ChatResponse)
            assert response.message.role == "assistant"
            assert response.message.content == "Based on the provided documents, the answer is..."
            assert response.message.mode == "rag"
            assert response.conversation_id == "test-conv-id"
            assert response.sources is not None
            assert len(response.sources) == 1
            assert response.sources[0]["document_id"] == "doc1"
            assert response.processing_time > 0
            
            # Verify LLM service was called for embedding and chat
            mock_llm_service.generate_embedding.assert_called_once_with("What is the main topic of the document?")
            mock_llm_service.chat_completion.assert_called_once()
            
            # Verify vector search was called
            mock_vector_service.search_similar_chunks.assert_called_once()
            
            # Verify messages were saved
            mock_save_messages.assert_called_once()
            saved_messages = mock_save_messages.call_args[0][1]
            assert len(saved_messages) == 2  # user + assistant
            assert saved_messages[0].role == "user"
            assert saved_messages[1].role == "assistant"
    
    @pytest.mark.asyncio
    async def test_rag_mode_chat_no_relevant_documents(self, chat_service, mock_llm_service):
        """Test RAG mode chat when no relevant documents are found"""
        with patch('services.chat_service.LLMServiceFactory.create_service', return_value=mock_llm_service), \
             patch('services.chat_service.vector_service') as mock_vector_service, \
             patch.object(chat_service, '_get_conversation_history') as mock_get_history, \
             patch.object(chat_service, '_save_messages') as mock_save_messages:
            
            # Mock no search results
            mock_vector_service.search_similar_chunks = AsyncMock(return_value=[])
            
            mock_get_history.return_value = ConversationHistory(
                conversation_id="test-conv-id",
                messages=[],
                mode="rag",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            mock_save_messages.return_value = None
            
            # Test RAG chat
            response = await chat_service.rag_mode_chat(
                message="What is not in any document?",
                conversation_id="test-conv-id"
            )
            
            # Assertions
            assert isinstance(response, ChatResponse)
            assert response.sources == []
            
            # Verify the LLM was called with "no relevant documents" context
            call_args = mock_llm_service.chat_completion.call_args[0][0]
            user_message = call_args[-1].content
            assert "No relevant documents found" in user_message
    
    @pytest.mark.asyncio
    async def test_rag_mode_chat_with_history(self, chat_service, mock_llm_service, mock_vector_service):
        """Test RAG mode chat with existing conversation history"""
        with patch('services.chat_service.LLMServiceFactory.create_service', return_value=mock_llm_service), \
             patch('services.chat_service.vector_service', mock_vector_service), \
             patch.object(chat_service, '_get_conversation_history') as mock_get_history, \
             patch.object(chat_service, '_save_messages') as mock_save_messages:
            
            # Mock conversation with history
            existing_messages = [
                Message(role="user", content="Previous question about documents", mode="rag"),
                Message(role="assistant", content="Previous answer based on documents", mode="rag")
            ]
            mock_get_history.return_value = ConversationHistory(
                conversation_id="existing-conv-id",
                messages=existing_messages,
                mode="rag",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            mock_save_messages.return_value = None
            
            # Test chat
            response = await chat_service.rag_mode_chat(
                message="Follow-up question",
                conversation_id="existing-conv-id"
            )
            
            # Verify history was included in LLM call
            call_args = mock_llm_service.chat_completion.call_args[0][0]
            # Should have history + current message (no system message when history exists)
            assert len(call_args) == 3  # user + assistant + current user (with context)
            assert call_args[0].content == "Previous question about documents"
            assert call_args[1].content == "Previous answer based on documents"
            # The last message should contain both context and user question
            assert "Follow-up question" in call_args[2].content
    
    @pytest.mark.asyncio
    async def test_rag_mode_chat_empty_message(self, chat_service):
        """Test RAG mode chat with empty message"""
        with pytest.raises(ValidationError, match="Message cannot be empty"):
            await chat_service.rag_mode_chat(message="")
        
        with pytest.raises(ValidationError, match="Message cannot be empty"):
            await chat_service.rag_mode_chat(message="   ")
    
    @pytest.mark.asyncio
    async def test_rag_mode_chat_with_document_filter(self, chat_service, mock_llm_service, mock_vector_service):
        """Test RAG mode chat with specific document IDs filter"""
        with patch('services.chat_service.LLMServiceFactory.create_service', return_value=mock_llm_service), \
             patch('services.chat_service.vector_service', mock_vector_service), \
             patch.object(chat_service, '_get_conversation_history') as mock_get_history, \
             patch.object(chat_service, '_save_messages') as mock_save_messages:
            
            mock_get_history.return_value = ConversationHistory(
                conversation_id="test-conv-id",
                messages=[],
                mode="rag",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            mock_save_messages.return_value = None
            
            document_ids = ["doc1", "doc2"]
            
            # Test RAG chat with document filter
            response = await chat_service.rag_mode_chat(
                message="Search in specific documents",
                document_ids=document_ids
            )
            
            # Verify vector search was called with document filter
            mock_vector_service.search_similar_chunks.assert_called_once()
            call_kwargs = mock_vector_service.search_similar_chunks.call_args[1]
            assert call_kwargs["document_ids"] == document_ids
            
            # Verify user message metadata includes document IDs
            saved_messages = mock_save_messages.call_args[0][1]
            user_message = saved_messages[0]
            assert user_message.metadata["document_ids"] == document_ids
    
    @pytest.mark.asyncio
    async def test_rag_mode_chat_relevance_filtering(self, chat_service, mock_llm_service):
        """Test RAG mode chat filters results by relevance score"""
        with patch('services.chat_service.LLMServiceFactory.create_service', return_value=mock_llm_service), \
             patch('services.chat_service.vector_service') as mock_vector_service, \
             patch.object(chat_service, '_get_conversation_history') as mock_get_history, \
             patch.object(chat_service, '_save_messages') as mock_save_messages:
            
            # Mock search results with different relevance scores
            high_relevance_chunk = DocumentChunk(
                id="doc1_chunk_0",
                document_id="doc1",
                content="Highly relevant content",
                metadata={"filename": "test1.pdf", "chunk_index": 0},
                chunk_index=0
            )
            
            low_relevance_chunk = DocumentChunk(
                id="doc2_chunk_0",
                document_id="doc2",
                content="Low relevance content",
                metadata={"filename": "test2.pdf", "chunk_index": 0},
                chunk_index=0
            )
            
            search_results = [
                VectorSearchResult(chunk=high_relevance_chunk, distance=0.1, relevance_score=0.9),
                VectorSearchResult(chunk=low_relevance_chunk, distance=0.8, relevance_score=0.2)  # Below threshold
            ]
            
            mock_vector_service.search_similar_chunks = AsyncMock(return_value=search_results)
            
            mock_get_history.return_value = ConversationHistory(
                conversation_id="test-conv-id",
                messages=[],
                mode="rag",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            mock_save_messages.return_value = None
            
            # Test RAG chat
            response = await chat_service.rag_mode_chat(
                message="Test relevance filtering"
            )
            
            # Should only include high relevance result (score > 0.3)
            assert len(response.sources) == 1
            assert response.sources[0]["document_id"] == "doc1"
            assert response.sources[0]["relevance_score"] == 0.9
    
    @pytest.mark.asyncio
    async def test_rag_mode_chat_llm_service_error(self, chat_service, mock_config_service):
        """Test RAG mode chat with LLM service error"""
        with patch('services.chat_service.LLMServiceFactory.create_service') as mock_factory:
            mock_factory.side_effect = Exception("LLM service initialization failed")
            
            with pytest.raises(ExternalServiceError, match="Failed to initialize LLM service"):
                await chat_service.rag_mode_chat(message="Test message")
    
    @pytest.mark.asyncio
    async def test_rag_mode_chat_vector_service_error(self, chat_service, mock_llm_service):
        """Test RAG mode chat with vector service error"""
        with patch('services.chat_service.LLMServiceFactory.create_service', return_value=mock_llm_service), \
             patch('services.chat_service.vector_service') as mock_vector_service, \
             patch.object(chat_service, '_get_conversation_history') as mock_get_history:
            
            # Mock vector service error
            mock_vector_service.search_similar_chunks = AsyncMock(side_effect=Exception("Vector search failed"))
            
            mock_get_history.return_value = ConversationHistory(
                conversation_id="test-conv-id",
                messages=[],
                mode="rag",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            
            with pytest.raises(ExternalServiceError, match="RAG mode chat failed"):
                await chat_service.rag_mode_chat(message="Test message")
    
    @pytest.mark.asyncio
    async def test_rag_mode_chat_no_relevant_content(self, chat_service, mock_llm_service):
        """Test RAG mode chat when no relevant content is found"""
        with patch.object(chat_service, '_get_llm_service', return_value=mock_llm_service), \
             patch('services.chat_service.vector_service') as mock_vector_service, \
             patch.object(chat_service, '_get_conversation_history') as mock_get_history, \
             patch.object(chat_service, '_save_messages') as mock_save_messages:
            
            # Mock search results with low relevance scores (below 0.4 threshold)
            low_relevance_chunk = DocumentChunk(
                id="doc1_chunk_0",
                document_id="doc1",
                content="Some content",
                metadata={"filename": "test1.pdf", "chunk_index": 0},
                chunk_index=0
            )
            
            search_results = [
                VectorSearchResult(chunk=low_relevance_chunk, distance=0.9, relevance_score=0.2),  # Below 0.4 threshold
                VectorSearchResult(chunk=low_relevance_chunk, distance=0.8, relevance_score=0.3),  # Below 0.4 threshold
            ]
            
            mock_vector_service.search_similar_chunks = AsyncMock(return_value=search_results)
            
            mock_get_history.return_value = ConversationHistory(
                conversation_id="test-conv-id",
                messages=[],
                mode="rag",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            mock_save_messages.return_value = None
            
            # Test RAG chat with no relevant content
            response = await chat_service.rag_mode_chat(
                message="What is the meaning of life?"
            )
            
            # Should return no-content response without calling LLM
            assert response.sources == []  # No relevant sources
            assert "couldn't find relevant information" in response.message.content
            assert "Try rephrasing your question" in response.message.content
            assert response.message.metadata.get("no_relevant_content") is True
            assert response.message.metadata.get("search_performed") is True
            
            # LLM should not have been called for completion
            mock_llm_service.chat_completion.assert_not_called()
    
    @pytest.mark.asyncio 
    async def test_rag_mode_chat_empty_search_results(self, chat_service, mock_llm_service):
        """Test RAG mode chat when search returns no results"""
        with patch.object(chat_service, '_get_llm_service', return_value=mock_llm_service), \
             patch('services.chat_service.vector_service') as mock_vector_service, \
             patch.object(chat_service, '_get_conversation_history') as mock_get_history, \
             patch.object(chat_service, '_save_messages') as mock_save_messages:
            
            # Mock empty search results
            mock_vector_service.search_similar_chunks = AsyncMock(return_value=[])
            
            mock_get_history.return_value = ConversationHistory(
                conversation_id="test-conv-id",
                messages=[],
                mode="rag",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            mock_save_messages.return_value = None
            
            # Test RAG chat with empty results
            response = await chat_service.rag_mode_chat(
                message="What is quantum computing?"
            )
            
            # Should return no-content response without calling LLM
            assert response.sources == []
            assert "couldn't find relevant information" in response.message.content
            assert response.message.metadata.get("no_relevant_content") is True
            assert response.message.metadata.get("sources_searched") == 0
            
            # LLM should not have been called for completion
            mock_llm_service.chat_completion.assert_not_called()