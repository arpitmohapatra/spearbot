import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime
from uuid import uuid4

from services.chat_service import ChatService
from services.config_service import ConfigService
from services.llm_service import LLMResponse
from services.agent_service import AgentService
from models.chat import Message, ChatResponse, ConversationHistory
from models.mcp import MCPTool, MCPToolResult
from models.config import LLMConfig
from exceptions.base import ValidationError, ExternalServiceError


class TestAgentChat:
    """Test cases for Agent mode chat functionality"""
    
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
            content="I'll help you with that task using the available tools.",
            model="gpt-3.5-turbo",
            usage={"prompt_tokens": 30, "completion_tokens": 15, "total_tokens": 45}
        ))
        llm_service.close = AsyncMock()
        return llm_service
    
    @pytest.fixture
    def mock_mcp_manager(self):
        """Mock MCP manager"""
        mcp_manager = Mock()
        
        # Mock available tools
        mock_tools = [
            MCPTool(
                name="file_reader",
                description="Read contents of a file",
                parameters={"file_path": "string"},
                server_name="file_server"
            ),
            MCPTool(
                name="calculator",
                description="Perform mathematical calculations",
                parameters={"expression": "string"},
                server_name="math_server"
            )
        ]
        
        mcp_manager.get_available_tools = AsyncMock(return_value=mock_tools)
        mcp_manager.execute_tool = AsyncMock()
        return mcp_manager
    
    @pytest.fixture
    def chat_service(self, mock_config_service):
        """Create chat service instance"""
        return ChatService(mock_config_service)
    
    @pytest.mark.asyncio
    async def test_agent_mode_chat_success_no_tools(self, chat_service, mock_llm_service, mock_mcp_manager):
        """Test successful Agent mode chat without tool usage"""
        with patch('services.chat_service.LLMServiceFactory.create_service', return_value=mock_llm_service), \
             patch('services.agent_service.mcp_manager', mock_mcp_manager), \
             patch.object(chat_service, '_get_conversation_history') as mock_get_history, \
             patch.object(chat_service, '_save_messages') as mock_save_messages:
            
            # Mock conversation history
            mock_get_history.return_value = ConversationHistory(
                conversation_id="test-conv-id",
                messages=[],
                mode="agent",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            mock_save_messages.return_value = None
            
            # Test agent chat
            response = await chat_service.agent_mode_chat(
                message="Hello, how are you?",
                conversation_id="test-conv-id"
            )
            
            # Assertions
            assert isinstance(response, ChatResponse)
            assert response.message.role == "assistant"
            assert response.message.content == "I'll help you with that task using the available tools."
            assert response.message.mode == "agent"
            assert response.conversation_id == "test-conv-id"
            assert response.tools_used == []
            assert response.processing_time > 0
            
            # Verify LLM service was called
            mock_llm_service.chat_completion.assert_called_once()
            
            # Verify MCP manager was called to get tools
            mock_mcp_manager.get_available_tools.assert_called_once()
            
            # Verify messages were saved
            mock_save_messages.assert_called_once()
            saved_messages = mock_save_messages.call_args[0][1]
            assert len(saved_messages) == 2  # user + assistant
            assert saved_messages[0].role == "user"
            assert saved_messages[1].role == "assistant"
    
    @pytest.mark.asyncio
    async def test_agent_mode_chat_with_tool_call(self, chat_service, mock_llm_service, mock_mcp_manager):
        """Test Agent mode chat with tool execution"""
        with patch('services.chat_service.LLMServiceFactory.create_service', return_value=mock_llm_service), \
             patch('services.chat_service.mcp_manager', mock_mcp_manager), \
             patch.object(chat_service, '_get_conversation_history') as mock_get_history, \
             patch.object(chat_service, '_save_messages') as mock_save_messages:
            
            # Mock LLM responses - first with tool call, then final response
            tool_call_response = LLMResponse(
                content='I need to use a calculator. {"tool_call": {"name": "calculator", "parameters": {"expression": "2 + 2"}}}',
                model="gpt-3.5-turbo",
                usage={"prompt_tokens": 30, "completion_tokens": 25, "total_tokens": 55}
            )
            
            final_response = LLMResponse(
                content="The calculation result is 4. The answer to 2 + 2 is 4.",
                model="gpt-3.5-turbo",
                usage={"prompt_tokens": 40, "completion_tokens": 15, "total_tokens": 55}
            )
            
            mock_llm_service.chat_completion.side_effect = [tool_call_response, final_response]
            
            # Mock tool execution result
            mock_tool_result = MCPToolResult(
                call_id="test_call",
                tool_name="calculator",
                success=True,
                result={"answer": 4},
                execution_time=0.1
            )
            mock_mcp_manager.execute_tool.return_value = mock_tool_result
            
            mock_get_history.return_value = ConversationHistory(
                conversation_id="test-conv-id",
                messages=[],
                mode="agent",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            mock_save_messages.return_value = None
            
            # Test agent chat with tool usage
            response = await chat_service.agent_mode_chat(
                message="What is 2 + 2?",
                conversation_id="test-conv-id"
            )
            
            # Assertions
            assert isinstance(response, ChatResponse)
            assert response.message.role == "assistant"
            assert response.message.content == "The calculation result is 4. The answer to 2 + 2 is 4."
            assert response.tools_used == ["calculator"]
            
            # Verify tool was executed
            mock_mcp_manager.execute_tool.assert_called_once_with("calculator", {"expression": "2 + 2"})
            
            # Verify LLM was called twice (initial + after tool execution)
            assert mock_llm_service.chat_completion.call_count == 2
    
    @pytest.mark.asyncio
    async def test_agent_mode_chat_with_tool_filter(self, chat_service, mock_llm_service, mock_mcp_manager):
        """Test Agent mode chat with specific tool filter"""
        with patch('services.chat_service.LLMServiceFactory.create_service', return_value=mock_llm_service), \
             patch('services.chat_service.mcp_manager', mock_mcp_manager), \
             patch.object(chat_service, '_get_conversation_history') as mock_get_history, \
             patch.object(chat_service, '_save_messages') as mock_save_messages:
            
            mock_get_history.return_value = ConversationHistory(
                conversation_id="test-conv-id",
                messages=[],
                mode="agent",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            mock_save_messages.return_value = None
            
            # Test with specific tools filter
            response = await chat_service.agent_mode_chat(
                message="Use only the calculator",
                available_tools=["calculator"]
            )
            
            # Verify system message includes only filtered tools
            call_args = mock_llm_service.chat_completion.call_args[0][0]
            system_message = call_args[0].content
            assert "calculator" in system_message
            assert "file_reader" not in system_message
    
    @pytest.mark.asyncio
    async def test_agent_mode_chat_max_tool_calls_limit(self, chat_service, mock_llm_service, mock_mcp_manager):
        """Test Agent mode chat respects max tool calls limit"""
        with patch('services.chat_service.LLMServiceFactory.create_service', return_value=mock_llm_service), \
             patch('services.chat_service.mcp_manager', mock_mcp_manager), \
             patch.object(chat_service, '_get_conversation_history') as mock_get_history, \
             patch.object(chat_service, '_save_messages') as mock_save_messages:
            
            # Mock LLM to always return tool calls
            tool_call_response = LLMResponse(
                content='{"tool_call": {"name": "calculator", "parameters": {"expression": "1 + 1"}}}',
                model="gpt-3.5-turbo",
                usage={"prompt_tokens": 30, "completion_tokens": 25, "total_tokens": 55}
            )
            mock_llm_service.chat_completion.return_value = tool_call_response
            
            # Mock tool execution
            mock_tool_result = MCPToolResult(
                call_id="test_call",
                tool_name="calculator",
                success=True,
                result={"answer": 2},
                execution_time=0.1
            )
            mock_mcp_manager.execute_tool.return_value = mock_tool_result
            
            mock_get_history.return_value = ConversationHistory(
                conversation_id="test-conv-id",
                messages=[],
                mode="agent",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            mock_save_messages.return_value = None
            
            # Test with max_tool_calls=2
            response = await chat_service.agent_mode_chat(
                message="Keep calculating",
                max_tool_calls=2
            )
            
            # Should stop after 2 tool calls
            assert mock_mcp_manager.execute_tool.call_count == 2
    
    @pytest.mark.asyncio
    async def test_agent_mode_chat_tool_execution_failure(self, chat_service, mock_llm_service, mock_mcp_manager):
        """Test Agent mode chat handles tool execution failure"""
        with patch('services.chat_service.LLMServiceFactory.create_service', return_value=mock_llm_service), \
             patch('services.chat_service.mcp_manager', mock_mcp_manager), \
             patch.object(chat_service, '_get_conversation_history') as mock_get_history, \
             patch.object(chat_service, '_save_messages') as mock_save_messages:
            
            # Mock LLM responses
            tool_call_response = LLMResponse(
                content='{"tool_call": {"name": "calculator", "parameters": {"expression": "invalid"}}}',
                model="gpt-3.5-turbo",
                usage={"prompt_tokens": 30, "completion_tokens": 25, "total_tokens": 55}
            )
            
            final_response = LLMResponse(
                content="I encountered an error with the calculation tool.",
                model="gpt-3.5-turbo",
                usage={"prompt_tokens": 40, "completion_tokens": 15, "total_tokens": 55}
            )
            
            mock_llm_service.chat_completion.side_effect = [tool_call_response, final_response]
            
            # Mock failed tool execution
            mock_tool_result = MCPToolResult(
                call_id="test_call",
                tool_name="calculator",
                success=False,
                error="Invalid expression",
                execution_time=0.1
            )
            mock_mcp_manager.execute_tool.return_value = mock_tool_result
            
            mock_get_history.return_value = ConversationHistory(
                conversation_id="test-conv-id",
                messages=[],
                mode="agent",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            mock_save_messages.return_value = None
            
            # Test agent chat with failed tool execution
            response = await chat_service.agent_mode_chat(
                message="Calculate something invalid"
            )
            
            # Should still complete successfully
            assert isinstance(response, ChatResponse)
            assert response.message.content == "I encountered an error with the calculation tool."
    
    @pytest.mark.asyncio
    async def test_agent_mode_chat_empty_message(self, chat_service):
        """Test Agent mode chat with empty message"""
        with pytest.raises(ValidationError, match="Message cannot be empty"):
            await chat_service.agent_mode_chat(message="")
        
        with pytest.raises(ValidationError, match="Message cannot be empty"):
            await chat_service.agent_mode_chat(message="   ")
    
    @pytest.mark.asyncio
    async def test_agent_mode_chat_no_tools_available(self, chat_service, mock_llm_service, mock_mcp_manager):
        """Test Agent mode chat when no tools are available"""
        with patch('services.chat_service.LLMServiceFactory.create_service', return_value=mock_llm_service), \
             patch('services.chat_service.mcp_manager', mock_mcp_manager), \
             patch.object(chat_service, '_get_conversation_history') as mock_get_history, \
             patch.object(chat_service, '_save_messages') as mock_save_messages:
            
            # Mock no available tools
            mock_mcp_manager.get_available_tools.return_value = []
            
            mock_get_history.return_value = ConversationHistory(
                conversation_id="test-conv-id",
                messages=[],
                mode="agent",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            mock_save_messages.return_value = None
            
            # Test agent chat with no tools
            response = await chat_service.agent_mode_chat(
                message="Help me with a task"
            )
            
            # Should still work but mention no tools available
            call_args = mock_llm_service.chat_completion.call_args[0][0]
            system_message = call_args[0].content
            assert "No tools available" in system_message
    
    @pytest.mark.asyncio
    async def test_agent_mode_chat_with_history(self, chat_service, mock_llm_service, mock_mcp_manager):
        """Test Agent mode chat with existing conversation history"""
        with patch('services.chat_service.LLMServiceFactory.create_service', return_value=mock_llm_service), \
             patch('services.chat_service.mcp_manager', mock_mcp_manager), \
             patch.object(chat_service, '_get_conversation_history') as mock_get_history, \
             patch.object(chat_service, '_save_messages') as mock_save_messages:
            
            # Mock conversation with history
            existing_messages = [
                Message(role="user", content="Previous task request", mode="agent"),
                Message(role="assistant", content="Previous task completed", mode="agent")
            ]
            mock_get_history.return_value = ConversationHistory(
                conversation_id="existing-conv-id",
                messages=existing_messages,
                mode="agent",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            mock_save_messages.return_value = None
            
            # Test chat
            response = await chat_service.agent_mode_chat(
                message="Follow-up task",
                conversation_id="existing-conv-id"
            )
            
            # Verify history was included in LLM call (no system message when history exists)
            call_args = mock_llm_service.chat_completion.call_args[0][0]
            assert len(call_args) == 3  # previous user + assistant + current user
            assert call_args[0].content == "Previous task request"
            assert call_args[1].content == "Previous task completed"
            assert call_args[2].content == "Follow-up task"