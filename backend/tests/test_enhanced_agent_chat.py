import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime
from uuid import uuid4

from services.chat_service import ChatService
from services.config_service import ConfigService
from services.agent_service import AgentService
from services.llm_service import LLMResponse, LLMMessage
from models.chat import Message, ChatResponse, ConversationHistory
from models.mcp import MCPTool, MCPToolResult
from models.config import LLMConfig
from exceptions.base import ValidationError, ExternalServiceError


class TestEnhancedAgentChat:
    """Test cases for enhanced Agent mode chat functionality"""
    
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
                parameters={"file_path": {"type": "string", "description": "Path to file"}},
                server_name="file_server"
            ),
            MCPTool(
                name="calculator",
                description="Perform mathematical calculations",
                parameters={"expression": {"type": "string", "description": "Math expression"}},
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
    
    @pytest.fixture
    def agent_service(self, mock_llm_service):
        """Create agent service instance"""
        return AgentService(mock_llm_service)
    
    @pytest.mark.asyncio
    async def test_enhanced_agent_mode_chat_success(self, chat_service, mock_llm_service, mock_mcp_manager):
        """Test enhanced Agent mode chat without tool usage"""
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
            assert response.message.mode == "agent"
            assert response.conversation_id == "test-conv-id"
            assert response.tools_used == []
            assert response.processing_time > 0
            
            # Verify messages were saved
            mock_save_messages.assert_called_once()
            saved_messages = mock_save_messages.call_args[0][1]
            assert len(saved_messages) == 2  # user + assistant
            assert saved_messages[0].role == "user"
            assert saved_messages[1].role == "assistant"
    
    @pytest.mark.asyncio
    async def test_agent_service_execute_task_with_tools(self, agent_service, mock_llm_service, mock_mcp_manager):
        """Test agent service executing task with tool calls"""
        with patch('services.agent_service.mcp_manager', mock_mcp_manager):
            # Mock LLM responses - first with tool call, then final response
            tool_call_response = LLMResponse(
                content='I need to calculate something. {"tool_call": {"name": "calculator", "parameters": {"expression": "2 + 2"}}}',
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
            
            # Test agent task execution
            response_content, tools_used = await agent_service.execute_agent_task(
                message="What is 2 + 2?",
                conversation_history=[],
                max_tool_calls=5
            )
            
            # Assertions
            assert response_content == "The calculation result is 4. The answer to 2 + 2 is 4."
            assert len(tools_used) == 1
            assert tools_used[0].tool_name == "calculator"
            assert tools_used[0].success is True
            
            # Verify tool was executed
            mock_mcp_manager.execute_tool.assert_called_once_with("calculator", {"expression": "2 + 2"})
    
    @pytest.mark.asyncio
    async def test_agent_service_tool_extraction(self, agent_service):
        """Test tool call extraction from LLM response"""
        # Test valid tool call
        response = '{"tool_call": {"name": "calculator", "parameters": {"expression": "5 * 3"}}}'
        tool_calls = agent_service._extract_tool_calls(response)
        
        assert len(tool_calls) == 1
        assert tool_calls[0]["name"] == "calculator"
        assert tool_calls[0]["parameters"]["expression"] == "5 * 3"
        
        # Test multiple tool calls
        response = '''
        I need to use two tools:
        {"tool_call": {"name": "file_reader", "parameters": {"file_path": "/test.txt"}}}
        {"tool_call": {"name": "calculator", "parameters": {"expression": "10 / 2"}}}
        '''
        tool_calls = agent_service._extract_tool_calls(response)
        
        assert len(tool_calls) == 2
        assert tool_calls[0]["name"] == "file_reader"
        assert tool_calls[1]["name"] == "calculator"
        
        # Test no tool calls
        response = "Just a regular response without any tool calls."
        tool_calls = agent_service._extract_tool_calls(response)
        
        assert len(tool_calls) == 0
    
    @pytest.mark.asyncio
    async def test_agent_service_system_message_creation(self, agent_service, mock_mcp_manager):
        """Test system message creation with tools"""
        with patch('services.agent_service.mcp_manager', mock_mcp_manager):
            # Test with tools
            mock_tools = [
                MCPTool(
                    name="test_tool",
                    description="A test tool",
                    parameters={"param1": {"type": "string", "description": "Test parameter"}},
                    server_name="test_server"
                )
            ]
            
            system_message = agent_service._create_agent_system_message(mock_tools)
            
            assert "test_tool" in system_message
            assert "A test tool" in system_message
            assert "param1" in system_message
            assert "tool_call" in system_message
            
            # Test with no tools
            system_message = agent_service._create_agent_system_message([])
            
            assert "no tools are available" in system_message.lower()
    
    @pytest.mark.asyncio
    async def test_agent_service_tool_timeout(self, agent_service, mock_mcp_manager):
        """Test tool execution timeout handling"""
        with patch('services.agent_service.mcp_manager', mock_mcp_manager):
            # Mock timeout
            async def timeout_mock(*args, **kwargs):
                await asyncio.sleep(2)  # Simulate long execution
                return MCPToolResult(
                    call_id="test",
                    tool_name="slow_tool",
                    success=True,
                    result={},
                    execution_time=2.0
                )
            
            mock_mcp_manager.execute_tool.side_effect = timeout_mock
            
            # Set short timeout for testing
            agent_service.tool_call_timeout = 0.1
            
            result = await agent_service._execute_tool_with_timeout("slow_tool", {})
            
            assert result.success is False
            assert "timed out" in result.error
    
    @pytest.mark.asyncio
    async def test_agent_service_get_tools_info(self, agent_service, mock_mcp_manager):
        """Test getting tools information"""
        with patch('services.agent_service.mcp_manager', mock_mcp_manager):
            tools_info = await agent_service.get_available_tools_info()
            
            assert len(tools_info) == 2
            assert tools_info[0]["name"] == "file_reader"
            assert tools_info[1]["name"] == "calculator"
            
            # Test with filter
            tools_info = await agent_service.get_available_tools_info(["calculator"])
            
            assert len(tools_info) == 1
            assert tools_info[0]["name"] == "calculator"
    
    @pytest.mark.asyncio
    async def test_agent_service_validate_tools(self, agent_service, mock_mcp_manager):
        """Test tool availability validation"""
        with patch('services.agent_service.mcp_manager', mock_mcp_manager):
            validation = await agent_service.validate_tool_availability(["calculator", "nonexistent"])
            
            assert validation["calculator"] is True
            assert validation["nonexistent"] is False
    
    @pytest.mark.asyncio
    async def test_enhanced_agent_mode_chat_with_tool_filter(self, chat_service, mock_llm_service, mock_mcp_manager):
        """Test enhanced Agent mode chat with specific tool filter"""
        with patch('services.chat_service.LLMServiceFactory.create_service', return_value=mock_llm_service), \
             patch('services.agent_service.mcp_manager', mock_mcp_manager), \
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
            
            # Verify response
            assert isinstance(response, ChatResponse)
            assert response.message.metadata["available_tools"] == ["calculator"]
    
    @pytest.mark.asyncio
    async def test_enhanced_agent_mode_chat_error_handling(self, chat_service):
        """Test enhanced Agent mode chat error handling"""
        # Test empty message
        with pytest.raises(ValidationError, match="Message cannot be empty"):
            await chat_service.agent_mode_chat(message="")
        
        with pytest.raises(ValidationError, match="Message cannot be empty"):
            await chat_service.agent_mode_chat(message="   ")
    
    @pytest.mark.asyncio
    async def test_agent_service_max_iterations(self, agent_service, mock_llm_service, mock_mcp_manager):
        """Test agent service respects max iterations"""
        with patch('services.agent_service.mcp_manager', mock_mcp_manager):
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
            
            # Set low max iterations for testing
            agent_service.max_iterations = 2
            
            response_content, tools_used = await agent_service.execute_agent_task(
                message="Keep calculating",
                conversation_history=[],
                max_tool_calls=10  # Higher than max_iterations
            )
            
            # Should stop after max_iterations, not max_tool_calls
            assert len(tools_used) == 2