import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from datetime import datetime

from services.mcp_manager import MCPManager, MCPServerConnection
from models.mcp import MCPConfig, MCPServerConfig, MCPTool, MCPToolCall, MCPToolResult
from exceptions.base import ValidationError, ExternalServiceError, ConfigurationError


class TestMCPManager:
    """Test cases for MCP Manager"""
    
    @pytest.fixture
    def mcp_config(self):
        """Sample MCP configuration"""
        return MCPConfig(
            servers={
                "test_http_server": MCPServerConfig(
                    name="test_http_server",
                    type="http",
                    url="http://localhost:8080",
                    enabled=True
                ),
                "test_command_server": MCPServerConfig(
                    name="test_command_server",
                    type="command",
                    command="python",
                    args=["-m", "test_mcp_server"],
                    enabled=True
                )
            }
        )
    
    @pytest.fixture
    def mcp_manager(self):
        """Create MCP manager instance"""
        return MCPManager()
    
    @pytest.mark.asyncio
    async def test_configure_servers_success(self, mcp_manager, mcp_config):
        """Test successful server configuration"""
        with patch.object(MCPServerConnection, 'connect', return_value=True) as mock_connect:
            await mcp_manager.configure_servers(mcp_config)
            
            # Verify servers were created
            assert len(mcp_manager.servers) == 2
            assert "test_http_server" in mcp_manager.servers
            assert "test_command_server" in mcp_manager.servers
            
            # Verify connect was called for each server
            assert mock_connect.call_count == 2
    
    @pytest.mark.asyncio
    async def test_configure_servers_with_disabled_server(self, mcp_manager):
        """Test configuration with disabled server"""
        config = MCPConfig(
            servers={
                "enabled_server": MCPServerConfig(
                    name="enabled_server",
                    type="http",
                    url="http://localhost:8080",
                    enabled=True
                ),
                "disabled_server": MCPServerConfig(
                    name="disabled_server",
                    type="http",
                    url="http://localhost:8081",
                    enabled=False
                )
            }
        )
        
        with patch.object(MCPServerConnection, 'connect', return_value=True):
            await mcp_manager.configure_servers(config)
            
            # Only enabled server should be configured
            assert len(mcp_manager.servers) == 1
            assert "enabled_server" in mcp_manager.servers
            assert "disabled_server" not in mcp_manager.servers
    
    @pytest.mark.asyncio
    async def test_get_available_tools(self, mcp_manager):
        """Test getting available tools from servers"""
        # Mock server connections with tools
        mock_connection1 = Mock()
        mock_connection1.status = "healthy"
        mock_connection1.available_tools = [
            MCPTool(name="tool1", description="Test tool 1", parameters={}, server_name="server1")
        ]
        
        mock_connection2 = Mock()
        mock_connection2.status = "healthy"
        mock_connection2.available_tools = [
            MCPTool(name="tool2", description="Test tool 2", parameters={}, server_name="server2")
        ]
        
        mcp_manager.servers = {
            "server1": mock_connection1,
            "server2": mock_connection2
        }
        
        tools = await mcp_manager.get_available_tools()
        
        assert len(tools) == 2
        assert tools[0].name == "tool1"
        assert tools[1].name == "tool2"
    
    @pytest.mark.asyncio
    async def test_get_available_tools_unhealthy_server(self, mcp_manager):
        """Test getting tools when some servers are unhealthy"""
        mock_connection1 = Mock()
        mock_connection1.status = "healthy"
        mock_connection1.available_tools = [
            MCPTool(name="tool1", description="Test tool 1", parameters={}, server_name="server1")
        ]
        
        mock_connection2 = Mock()
        mock_connection2.status = "unhealthy"
        mock_connection2.available_tools = [
            MCPTool(name="tool2", description="Test tool 2", parameters={}, server_name="server2")
        ]
        
        mcp_manager.servers = {
            "server1": mock_connection1,
            "server2": mock_connection2
        }
        
        tools = await mcp_manager.get_available_tools()
        
        # Should only return tools from healthy servers
        assert len(tools) == 1
        assert tools[0].name == "tool1"
    
    @pytest.mark.asyncio
    async def test_execute_tool_success(self, mcp_manager):
        """Test successful tool execution"""
        # Mock server connection
        mock_connection = Mock()
        mock_connection.status = "healthy"
        mock_connection.available_tools = [
            MCPTool(name="test_tool", description="Test tool", parameters={}, server_name="server1")
        ]
        
        # Mock tool execution result
        mock_result = MCPToolResult(
            call_id="test_call",
            tool_name="test_tool",
            success=True,
            result={"output": "success"},
            execution_time=0.5
        )
        mock_connection.execute_tool = AsyncMock(return_value=mock_result)
        
        mcp_manager.servers = {"server1": mock_connection}
        
        result = await mcp_manager.execute_tool("test_tool", {"param1": "value1"})
        
        assert result.success is True
        assert result.tool_name == "test_tool"
        assert result.result == {"output": "success"}
        mock_connection.execute_tool.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_execute_tool_not_found(self, mcp_manager):
        """Test tool execution when tool is not found"""
        mcp_manager.servers = {}
        
        with pytest.raises(ValidationError, match="Tool 'nonexistent_tool' not found"):
            await mcp_manager.execute_tool("nonexistent_tool", {})
    
    @pytest.mark.asyncio
    async def test_health_check_servers(self, mcp_manager):
        """Test health checking all servers"""
        # Mock server connections
        mock_connection1 = Mock()
        mock_connection1.config.type = "http"
        mock_connection1.status = "healthy"
        mock_connection1.last_check = datetime.now()
        mock_connection1.available_tools = []
        mock_connection1.health_check = AsyncMock(return_value=True)
        
        mock_connection2 = Mock()
        mock_connection2.config.type = "command"
        mock_connection2.status = "unhealthy"
        mock_connection2.last_check = datetime.now()
        mock_connection2.available_tools = []
        mock_connection2.health_check = AsyncMock(return_value=False)
        
        mcp_manager.servers = {
            "server1": mock_connection1,
            "server2": mock_connection2
        }
        
        status_map = await mcp_manager.health_check_servers()
        
        assert len(status_map) == 2
        assert status_map["server1"].status == "healthy"
        assert status_map["server2"].status == "unhealthy"
        
        # Verify health check was called
        mock_connection1.health_check.assert_called_once()
        mock_connection2.health_check.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_server_status(self, mcp_manager):
        """Test getting status of specific server"""
        mock_connection = Mock()
        mock_connection.config.type = "http"
        mock_connection.status = "healthy"
        mock_connection.last_check = datetime.now()
        mock_connection.available_tools = []
        mock_connection.health_check = AsyncMock(return_value=True)
        
        mcp_manager.servers = {"test_server": mock_connection}
        
        status = await mcp_manager.get_server_status("test_server")
        
        assert status is not None
        assert status.name == "test_server"
        assert status.status == "healthy"
        mock_connection.health_check.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_server_status_not_found(self, mcp_manager):
        """Test getting status of non-existent server"""
        mcp_manager.servers = {}
        
        status = await mcp_manager.get_server_status("nonexistent")
        
        assert status is None
    
    @pytest.mark.asyncio
    async def test_close(self, mcp_manager):
        """Test closing MCP manager"""
        # Mock server connections
        mock_connection1 = Mock()
        mock_connection1.disconnect = AsyncMock()
        mock_connection2 = Mock()
        mock_connection2.disconnect = AsyncMock()
        
        mcp_manager.servers = {
            "server1": mock_connection1,
            "server2": mock_connection2
        }
        
        await mcp_manager.close()
        
        # Verify disconnect was called for all servers
        mock_connection1.disconnect.assert_called_once()
        mock_connection2.disconnect.assert_called_once()
        
        # Verify servers dict is cleared
        assert len(mcp_manager.servers) == 0


class TestMCPServerConnection:
    """Test cases for MCP Server Connection"""
    
    @pytest.fixture
    def http_config(self):
        """HTTP server configuration"""
        return MCPServerConfig(
            name="test_http",
            type="http",
            url="http://localhost:8080",
            enabled=True
        )
    
    @pytest.fixture
    def command_config(self):
        """Command server configuration"""
        return MCPServerConfig(
            name="test_command",
            type="command",
            command="python",
            args=["-m", "test_server"],
            enabled=True
        )
    
    @pytest.mark.asyncio
    async def test_http_connection_success(self, http_config):
        """Test successful HTTP connection"""
        connection = MCPServerConnection(http_config)
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = Mock()
            mock_client_class.return_value = mock_client
            
            # Mock successful health check
            mock_response = Mock()
            mock_response.status_code = 200
            mock_client.get = AsyncMock(return_value=mock_response)
            
            # Mock tool discovery
            mock_tools_response = Mock()
            mock_tools_response.status_code = 200
            mock_tools_response.json.return_value = {"tools": []}
            
            # Set up the mock to return different responses for different endpoints
            async def mock_get(endpoint):
                if endpoint == "/health":
                    return mock_response
                elif endpoint == "/tools":
                    return mock_tools_response
                return mock_response
            
            mock_client.get = mock_get
            
            result = await connection.connect()
            
            assert result is True
            assert connection.status == "healthy"
    
    @pytest.mark.asyncio
    async def test_http_connection_failure(self, http_config):
        """Test HTTP connection failure"""
        connection = MCPServerConnection(http_config)
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = Mock()
            mock_client_class.return_value = mock_client
            
            # Mock failed health check
            mock_response = Mock()
            mock_response.status_code = 500
            mock_client.get = AsyncMock(return_value=mock_response)
            
            result = await connection.connect()
            
            assert result is False
            assert connection.status == "unhealthy"
    
    @pytest.mark.asyncio
    async def test_command_connection_success(self, command_config):
        """Test successful command connection"""
        connection = MCPServerConnection(command_config)
        
        with patch('subprocess.Popen') as mock_popen:
            mock_process = Mock()
            mock_process.poll.return_value = None  # Process is running
            mock_process.stdin = Mock()
            mock_process.stdout = Mock()
            mock_process.stdout.readline.return_value = '{"result": {"tools": []}}'
            mock_popen.return_value = mock_process
            
            with patch('asyncio.sleep'):  # Skip the sleep
                result = await connection.connect()
            
            assert result is True
            assert connection.status == "healthy"
    
    @pytest.mark.asyncio
    async def test_command_connection_failure(self, command_config):
        """Test command connection failure"""
        connection = MCPServerConnection(command_config)
        
        with patch('subprocess.Popen') as mock_popen:
            mock_process = Mock()
            mock_process.poll.return_value = 1  # Process exited
            mock_popen.return_value = mock_process
            
            with patch('asyncio.sleep'):  # Skip the sleep
                result = await connection.connect()
            
            assert result is False
            assert connection.status == "unhealthy"