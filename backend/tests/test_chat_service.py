import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime
from uuid import uuid4

from services.chat_service import ChatService
from services.config_service import ConfigService
from services.llm_service import LLMResponse
from models.chat import Message, ChatResponse, ConversationHistory
from models.config import LLMConfig
from exceptions.base import ValidationError, ExternalServiceError


class TestChatService:
    """Test cases for ChatService"""
    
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
            content="Hello! How can I help you today?",
            model="gpt-3.5-turbo",
            usage={"prompt_tokens": 10, "completion_tokens": 8, "total_tokens": 18}
        ))
        llm_service.close = AsyncMock()
        return llm_service
    
    @pytest.fixture
    def chat_service(self, mock_config_service):
        """Create chat service instance"""
        return ChatService(mock_config_service)
    
    @pytest.mark.asyncio
    async def test_ask_mode_chat_success(self, chat_service, mock_llm_service):
        """Test successful Ask mode chat"""
        with patch('services.chat_service.LLMServiceFactory.create_service', return_value=mock_llm_service), \
             patch.object(chat_service, '_get_conversation_history') as mock_get_history, \
             patch.object(chat_service, '_save_messages') as mock_save_messages:
            
            # Mock conversation history
            mock_get_history.return_value = ConversationHistory(
                conversation_id="test-conv-id",
                messages=[],
                mode="ask",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            mock_save_messages.return_value = None
            
            # Test chat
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
            
            # Verify LLM service was called
            mock_llm_service.chat_completion.assert_called_once()
            
            # Verify messages were saved
            mock_save_messages.assert_called_once()
            saved_messages = mock_save_messages.call_args[0][1]
            assert len(saved_messages) == 2  # user + assistant
            assert saved_messages[0].role == "user"
            assert saved_messages[1].role == "assistant"
    
    @pytest.mark.asyncio
    async def test_ask_mode_chat_new_conversation(self, chat_service, mock_llm_service):
        """Test Ask mode chat with new conversation"""
        with patch('services.chat_service.LLMServiceFactory.create_service', return_value=mock_llm_service), \
             patch.object(chat_service, '_get_conversation_history') as mock_get_history, \
             patch.object(chat_service, '_save_messages') as mock_save_messages:
            
            # Mock empty conversation history (new conversation)
            mock_get_history.return_value = ConversationHistory(
                conversation_id="new-conv-id",
                messages=[],
                mode="ask",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            mock_save_messages.return_value = None
            
            # Test chat without conversation_id
            response = await chat_service.ask_mode_chat(
                message="Hello, this is a new conversation"
            )
            
            # Assertions
            assert isinstance(response, ChatResponse)
            assert response.conversation_id is not None
            assert len(response.conversation_id) > 0
            
            # Verify system message was included for new conversation
            call_args = mock_llm_service.chat_completion.call_args[0][0]
            assert len(call_args) == 2  # system + user message
            assert call_args[0].role == "system"
            assert call_args[1].role == "user"
    
    @pytest.mark.asyncio
    async def test_ask_mode_chat_with_history(self, chat_service, mock_llm_service):
        """Test Ask mode chat with existing conversation history"""
        with patch('services.chat_service.LLMServiceFactory.create_service', return_value=mock_llm_service), \
             patch.object(chat_service, '_get_conversation_history') as mock_get_history, \
             patch.object(chat_service, '_save_messages') as mock_save_messages:
            
            # Mock conversation with history
            existing_messages = [
                Message(role="user", content="Previous question", mode="ask"),
                Message(role="assistant", content="Previous answer", mode="ask")
            ]
            mock_get_history.return_value = ConversationHistory(
                conversation_id="existing-conv-id",
                messages=existing_messages,
                mode="ask",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            mock_save_messages.return_value = None
            
            # Test chat
            response = await chat_service.ask_mode_chat(
                message="Follow-up question",
                conversation_id="existing-conv-id"
            )
            
            # Verify history was included in LLM call
            call_args = mock_llm_service.chat_completion.call_args[0][0]
            assert len(call_args) == 3  # previous user + assistant + new user
            assert call_args[0].content == "Previous question"
            assert call_args[1].content == "Previous answer"
            assert call_args[2].content == "Follow-up question"
    
    @pytest.mark.asyncio
    async def test_ask_mode_chat_empty_message(self, chat_service):
        """Test Ask mode chat with empty message"""
        with pytest.raises(ValidationError, match="Message cannot be empty"):
            await chat_service.ask_mode_chat(message="")
        
        with pytest.raises(ValidationError, match="Message cannot be empty"):
            await chat_service.ask_mode_chat(message="   ")
    
    @pytest.mark.asyncio
    async def test_ask_mode_chat_llm_service_error(self, chat_service, mock_config_service):
        """Test Ask mode chat with LLM service error"""
        with patch('services.chat_service.LLMServiceFactory.create_service') as mock_factory:
            mock_factory.side_effect = Exception("LLM service initialization failed")
            
            with pytest.raises(ExternalServiceError, match="Failed to initialize LLM service"):
                await chat_service.ask_mode_chat(message="Test message")
    
    @pytest.mark.asyncio
    async def test_ask_mode_chat_with_context(self, chat_service, mock_llm_service):
        """Test Ask mode chat with context metadata"""
        with patch('services.chat_service.LLMServiceFactory.create_service', return_value=mock_llm_service), \
             patch.object(chat_service, '_get_conversation_history') as mock_get_history, \
             patch.object(chat_service, '_save_messages') as mock_save_messages:
            
            mock_get_history.return_value = ConversationHistory(
                conversation_id="test-conv-id",
                messages=[],
                mode="ask",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            mock_save_messages.return_value = None
            
            context = {"user_id": "123", "session_id": "abc"}
            
            # Test chat with context
            response = await chat_service.ask_mode_chat(
                message="Hello with context",
                context=context
            )
            
            # Verify context was saved with user message
            saved_messages = mock_save_messages.call_args[0][1]
            user_message = saved_messages[0]
            assert user_message.metadata == context
    
    @pytest.mark.asyncio
    async def test_list_conversations(self, chat_service):
        """Test listing conversations"""
        with patch('services.chat_service.SessionLocal') as mock_session_local:
            mock_db = Mock()
            mock_session_local.return_value = mock_db
            mock_db.__enter__ = Mock(return_value=mock_db)
            mock_db.__exit__ = Mock(return_value=None)
            
            # Mock query results
            mock_query = Mock()
            mock_db.query.return_value = mock_query
            mock_query.filter.return_value = mock_query
            mock_query.order_by.return_value = mock_query
            mock_query.offset.return_value = mock_query
            mock_query.limit.return_value = mock_query
            
            mock_conv = Mock()
            mock_conv.id = "conv-1"
            mock_conv.mode = "ask"
            mock_conv.message_count = 5
            mock_conv.last_message = "Last message"
            mock_conv.created_at = datetime.now()
            mock_conv.updated_at = datetime.now()
            mock_query.all.return_value = [mock_conv]
            
            # Test listing
            conversations = await chat_service.list_conversations(mode="ask", limit=10)
            
            assert len(conversations) == 1
            assert conversations[0].conversation_id == "conv-1"
            assert conversations[0].mode == "ask"
            assert conversations[0].message_count == 5
    
    @pytest.mark.asyncio
    async def test_delete_conversation(self, chat_service):
        """Test deleting conversation"""
        with patch('services.chat_service.SessionLocal') as mock_session_local:
            mock_db = Mock()
            mock_session_local.return_value = mock_db
            mock_db.__enter__ = Mock(return_value=mock_db)
            mock_db.__exit__ = Mock(return_value=None)
            
            # Mock delete operations
            mock_message_query = Mock()
            mock_conv_query = Mock()
            mock_db.query.side_effect = [mock_message_query, mock_conv_query]
            
            mock_message_query.filter.return_value = mock_message_query
            mock_message_query.delete.return_value = 3  # 3 messages deleted
            
            mock_conv_query.filter.return_value = mock_conv_query
            mock_conv_query.delete.return_value = 1  # 1 conversation deleted
            
            # Test deletion
            result = await chat_service.delete_conversation("test-conv-id")
            
            assert result is True
            mock_db.commit.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_close_service(self, chat_service, mock_llm_service):
        """Test closing chat service"""
        chat_service._llm_service = mock_llm_service
        
        await chat_service.close()
        
        mock_llm_service.close.assert_called_once()