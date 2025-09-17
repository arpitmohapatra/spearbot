import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime

from main import app
from models.chat import ChatResponse, Message, ConversationSummary, ConversationHistory
from exceptions.base import ValidationError, ExternalServiceError


class TestChatAPI:
    """Test cases for Chat API endpoints"""
    
    @pytest.fixture
    def client(self):
        """Create test client"""
        return TestClient(app)
    
    @pytest.fixture
    def mock_chat_service(self):
        """Mock chat service"""
        service = AsyncMock()
        service.ask_mode_chat = AsyncMock()
        service.list_conversations = AsyncMock()
        service.get_conversation_history = AsyncMock()
        service.delete_conversation = AsyncMock()
        service.close = AsyncMock()
        return service
    
    def test_ask_mode_chat_success(self, client, mock_chat_service):
        """Test successful Ask mode chat"""
        # Mock response
        mock_response = ChatResponse(
            message=Message(
                id="msg-1",
                role="assistant",
                content="Hello! How can I help you?",
                mode="ask"
            ),
            conversation_id="conv-1",
            processing_time=0.5
        )
        mock_chat_service.ask_mode_chat.return_value = mock_response
        
        with patch('api.chat.get_chat_service', return_value=mock_chat_service):
            response = client.post(
                "/api/chat/ask",
                json={
                    "message": "Hello",
                    "mode": "ask",
                    "conversation_id": "conv-1"
                }
            )
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"]["content"] == "Hello! How can I help you?"
        assert data["message"]["role"] == "assistant"
        assert data["conversation_id"] == "conv-1"
        assert "processing_time" in data
        
        # Verify service was called correctly
        mock_chat_service.ask_mode_chat.assert_called_once_with(
            message="Hello",
            conversation_id="conv-1",
            context=None
        )
        mock_chat_service.close.assert_called_once()
    
    def test_ask_mode_chat_with_context(self, client, mock_chat_service):
        """Test Ask mode chat with context"""
        mock_response = ChatResponse(
            message=Message(
                id="msg-1",
                role="assistant",
                content="Response with context",
                mode="ask"
            ),
            conversation_id="conv-1",
            processing_time=0.3
        )
        mock_chat_service.ask_mode_chat.return_value = mock_response
        
        with patch('api.chat.get_chat_service', return_value=mock_chat_service):
            response = client.post(
                "/api/chat/ask",
                json={
                    "message": "Hello with context",
                    "mode": "ask",
                    "context": {"user_id": "123"}
                }
            )
        
        assert response.status_code == 200
        
        # Verify context was passed
        mock_chat_service.ask_mode_chat.assert_called_once_with(
            message="Hello with context",
            conversation_id=None,
            context={"user_id": "123"}
        )
    
    def test_ask_mode_chat_invalid_mode(self, client, mock_chat_service):
        """Test Ask mode chat with invalid mode"""
        with patch('api.chat.get_chat_service', return_value=mock_chat_service):
            response = client.post(
                "/api/chat/ask",
                json={
                    "message": "Hello",
                    "mode": "rag"  # Wrong mode for ask endpoint
                }
            )
        
        assert response.status_code == 400
        assert "Invalid mode for Ask endpoint" in response.json()["detail"]
        mock_chat_service.close.assert_called_once()
    
    def test_ask_mode_chat_validation_error(self, client, mock_chat_service):
        """Test Ask mode chat with validation error"""
        mock_chat_service.ask_mode_chat.side_effect = ValidationError("Message cannot be empty")
        
        with patch('api.chat.get_chat_service', return_value=mock_chat_service):
            response = client.post(
                "/api/chat/ask",
                json={
                    "message": "",
                    "mode": "ask"
                }
            )
        
        assert response.status_code == 400
        assert "Message cannot be empty" in response.json()["detail"]
        mock_chat_service.close.assert_called_once()
    
    def test_ask_mode_chat_external_service_error(self, client, mock_chat_service):
        """Test Ask mode chat with external service error"""
        mock_chat_service.ask_mode_chat.side_effect = ExternalServiceError("LLM", "Connection failed")
        
        with patch('api.chat.get_chat_service', return_value=mock_chat_service):
            response = client.post(
                "/api/chat/ask",
                json={
                    "message": "Hello",
                    "mode": "ask"
                }
            )
        
        assert response.status_code == 503
        assert "Service unavailable" in response.json()["detail"]
        mock_chat_service.close.assert_called_once()
    
    def test_list_conversations_success(self, client, mock_chat_service):
        """Test successful conversation listing"""
        mock_conversations = [
            ConversationSummary(
                conversation_id="conv-1",
                mode="ask",
                message_count=5,
                last_message="Last message",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
        ]
        mock_chat_service.list_conversations.return_value = mock_conversations
        
        with patch('api.chat.get_chat_service', return_value=mock_chat_service):
            response = client.get("/api/chat/conversations?mode=ask&limit=10&offset=0")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["conversation_id"] == "conv-1"
        assert data[0]["mode"] == "ask"
        assert data[0]["message_count"] == 5
        
        mock_chat_service.list_conversations.assert_called_once_with(
            mode="ask",
            limit=10,
            offset=0
        )
        mock_chat_service.close.assert_called_once()
    
    def test_list_conversations_invalid_mode(self, client, mock_chat_service):
        """Test conversation listing with invalid mode"""
        with patch('api.chat.get_chat_service', return_value=mock_chat_service):
            response = client.get("/api/chat/conversations?mode=invalid")
        
        assert response.status_code == 400
        assert "Invalid mode" in response.json()["detail"]
        mock_chat_service.close.assert_called_once()
    
    def test_get_conversation_history_success(self, client, mock_chat_service):
        """Test successful conversation history retrieval"""
        mock_history = ConversationHistory(
            conversation_id="conv-1",
            messages=[
                Message(id="msg-1", role="user", content="Hello", mode="ask"),
                Message(id="msg-2", role="assistant", content="Hi there!", mode="ask")
            ],
            mode="ask",
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        mock_chat_service.get_conversation_history.return_value = mock_history
        
        with patch('api.chat.get_chat_service', return_value=mock_chat_service):
            response = client.get("/api/chat/conversations/conv-1?mode=ask")
        
        assert response.status_code == 200
        data = response.json()
        assert data["conversation_id"] == "conv-1"
        assert data["mode"] == "ask"
        assert len(data["messages"]) == 2
        assert data["messages"][0]["content"] == "Hello"
        assert data["messages"][1]["content"] == "Hi there!"
        
        mock_chat_service.get_conversation_history.assert_called_once_with(
            conversation_id="conv-1",
            mode="ask"
        )
        mock_chat_service.close.assert_called_once()
    
    def test_get_conversation_history_invalid_mode(self, client, mock_chat_service):
        """Test conversation history with invalid mode"""
        with patch('api.chat.get_chat_service', return_value=mock_chat_service):
            response = client.get("/api/chat/conversations/conv-1?mode=invalid")
        
        assert response.status_code == 400
        assert "Invalid mode" in response.json()["detail"]
        mock_chat_service.close.assert_called_once()
    
    def test_delete_conversation_success(self, client, mock_chat_service):
        """Test successful conversation deletion"""
        mock_chat_service.delete_conversation.return_value = True
        
        with patch('api.chat.get_chat_service', return_value=mock_chat_service):
            response = client.delete("/api/chat/conversations/conv-1")
        
        assert response.status_code == 200
        data = response.json()
        assert "deleted successfully" in data["message"]
        
        mock_chat_service.delete_conversation.assert_called_once_with("conv-1")
        mock_chat_service.close.assert_called_once()
    
    def test_delete_conversation_not_found(self, client, mock_chat_service):
        """Test conversation deletion when conversation not found"""
        mock_chat_service.delete_conversation.return_value = False
        
        with patch('api.chat.get_chat_service', return_value=mock_chat_service):
            response = client.delete("/api/chat/conversations/nonexistent")
        
        assert response.status_code == 404
        assert "Conversation not found" in response.json()["detail"]
        mock_chat_service.close.assert_called_once()
    
    def test_rag_mode_placeholder(self, client, mock_chat_service):
        """Test RAG mode placeholder endpoint"""
        with patch('api.chat.get_chat_service', return_value=mock_chat_service):
            response = client.post(
                "/api/chat/rag",
                json={
                    "message": "Test RAG",
                    "mode": "rag"
                }
            )
        
        assert response.status_code == 501
        assert "RAG mode not yet implemented" in response.json()["detail"]
        mock_chat_service.close.assert_called_once()
    
    def test_agent_mode_placeholder(self, client, mock_chat_service):
        """Test Agent mode placeholder endpoint"""
        with patch('api.chat.get_chat_service', return_value=mock_chat_service):
            response = client.post(
                "/api/chat/agent",
                json={
                    "message": "Test Agent",
                    "mode": "agent"
                }
            )
        
        assert response.status_code == 501
        assert "Agent mode not yet implemented" in response.json()["detail"]
        mock_chat_service.close.assert_called_once()
    
    def test_missing_required_fields(self, client, mock_chat_service):
        """Test API with missing required fields"""
        with patch('api.chat.get_chat_service', return_value=mock_chat_service):
            # Missing message
            response = client.post(
                "/api/chat/ask",
                json={
                    "mode": "ask"
                }
            )
        
        assert response.status_code == 422  # Validation error
        mock_chat_service.close.assert_called_once()
    
    def test_invalid_json(self, client, mock_chat_service):
        """Test API with invalid JSON"""
        with patch('api.chat.get_chat_service', return_value=mock_chat_service):
            response = client.post(
                "/api/chat/ask",
                data="invalid json"
            )
        
        assert response.status_code == 422
        mock_chat_service.close.assert_called_once()