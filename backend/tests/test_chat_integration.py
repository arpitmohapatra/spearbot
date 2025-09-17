import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime

from services.chat_service import ChatService
from services.config_service import ConfigService
from models.chat import ChatResponse, Message
from models.config import LLMConfig
from exceptions.base import ValidationError


class TestChatIntegration:
    """Integration tests for chat functionality"""
    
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
    
    @pytest.mark.asyncio
    async def test_ask_mode_chat_integration(self, mock_config_service):
        """Test Ask mode chat integration with mocked LLM"""
        chat_service = ChatService(mock_config_service)
        
        # Mock the LLM service
        with patch('services.chat_service.LLMServiceFactory.create_service') as mock_factory:
            mock_llm_service = Mock()
            mock_llm_service.chat_completion = AsyncMock()
            mock_llm_service.chat_completion.return_value = Mock(
                content="Hello! How can I help you today?",
                model="gpt-3.5-turbo",
                usage={"prompt_tokens": 10, "completion_tokens": 8, "total_tokens": 18}
            )
            mock_llm_service.close = AsyncMock()
            mock_factory.return_value = mock_llm_service
            
            # Mock database operations
            with patch('services.chat_service.SessionLocal') as mock_session:
                mock_db = Mock()
                mock_session.return_value.__enter__ = Mock(return_value=mock_db)
                mock_session.return_value.__exit__ = Mock(return_value=None)
                
                # Mock conversation query
                mock_db.query.return_value.filter.return_value.first.return_value = None
                mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value = []
                mock_db.add = Mock()
                mock_db.commit = Mock()
                
                # Test the chat
                response = await chat_service.ask_mode_chat(
                    message="Hello, how are you?",
                    conversation_id="test-conv-id"
                )
                
                # Assertions
                assert isinstance(response, ChatResponse)
                assert response.message.role == "assistant"
                assert response.message.content == "Hello! How can I help you today?"
                assert response.message.mode == "ask"
                assert response.conversation_id == "test-conv-id"
                assert response.processing_time > 0
                
                # Verify LLM was called
                mock_llm_service.chat_completion.assert_called_once()
                
                # Verify database operations
                mock_db.add.assert_called()
                mock_db.commit.assert_called()
    
    @pytest.mark.asyncio
    async def test_ask_mode_chat_validation_error(self, mock_config_service):
        """Test Ask mode chat with validation error"""
        chat_service = ChatService(mock_config_service)
        
        with pytest.raises(ValidationError, match="Message cannot be empty"):
            await chat_service.ask_mode_chat(message="")
        
        with pytest.raises(ValidationError, match="Message cannot be empty"):
            await chat_service.ask_mode_chat(message="   ")
    
    @pytest.mark.asyncio
    async def test_list_conversations_integration(self, mock_config_service):
        """Test listing conversations integration"""
        chat_service = ChatService(mock_config_service)
        
        with patch('services.chat_service.SessionLocal') as mock_session:
            mock_db = Mock()
            mock_session.return_value.__enter__ = Mock(return_value=mock_db)
            mock_session.return_value.__exit__ = Mock(return_value=None)
            
            # Mock query results
            mock_conv = Mock()
            mock_conv.id = "conv-1"
            mock_conv.mode = "ask"
            mock_conv.message_count = 5
            mock_conv.last_message = "Last message"
            mock_conv.created_at = datetime.now()
            mock_conv.updated_at = datetime.now()
            
            mock_db.query.return_value.filter.return_value.order_by.return_value.offset.return_value.limit.return_value.all.return_value = [mock_conv]
            
            # Test listing
            conversations = await chat_service.list_conversations(mode="ask", limit=10)
            
            assert len(conversations) == 1
            assert conversations[0].conversation_id == "conv-1"
            assert conversations[0].mode == "ask"
            assert conversations[0].message_count == 5
    
    @pytest.mark.asyncio
    async def test_delete_conversation_integration(self, mock_config_service):
        """Test deleting conversation integration"""
        chat_service = ChatService(mock_config_service)
        
        with patch('services.chat_service.SessionLocal') as mock_session:
            mock_db = Mock()
            mock_session.return_value.__enter__ = Mock(return_value=mock_db)
            mock_session.return_value.__exit__ = Mock(return_value=None)
            
            # Mock delete operations
            mock_db.query.return_value.filter.return_value.delete.return_value = 1
            mock_db.commit = Mock()
            
            # Test deletion
            result = await chat_service.delete_conversation("test-conv-id")
            
            assert result is True
            mock_db.commit.assert_called_once()