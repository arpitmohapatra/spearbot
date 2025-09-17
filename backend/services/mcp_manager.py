import asyncio
import json
import logging
import subprocess
import time
from typing import Dict, List, Optional, Any
from datetime import datetime
import httpx
import aiofiles

from models.mcp import (
    MCPConfig, MCPServerConfig, MCPTool, MCPToolCall, 
    MCPToolResult, MCPServerStatus
)
from exceptions.base import ExternalServiceError, ConfigurationError, ValidationError

logger = logging.getLogger(__name__)


class MCPServerConnection:
    """Represents a connection to an MCP server"""
    
    def __init__(self, config: MCPServerConfig):
        self.config = config
        self.status = "unknown"
        self.last_check = datetime.now()
        self.available_tools: List[MCPTool] = []
        self.process: Optional[subprocess.Popen] = None
        self.client: Optional[httpx.AsyncClient] = None
    
    async def connect(self) -> bool:
        """Connect to the MCP server"""
        try:
            if self.config.type == "http":
                return await self._connect_http()
            elif self.config.type == "command":
                return await self._connect_command()
            else:
                raise ConfigurationError(f"Unsupported MCP server type: {self.config.type}")
        except Exception as e:
            logger.error(f"Failed to connect to MCP server {self.config.name}: {e}")
            self.status = "unhealthy"
            return False
    
    async def _connect_http(self) -> bool:
        """Connect to HTTP-based MCP server"""
        try:
            self.client = httpx.AsyncClient(
                base_url=self.config.url,
                timeout=self.config.timeout
            )
            
            # Test connection with health check
            response = await self.client.get("/health")
            if response.status_code == 200:
                self.status = "healthy"
                await self._discover_tools()
                return True
            else:
                self.status = "unhealthy"
                return False
                
        except Exception as e:
            logger.error(f"HTTP MCP server connection failed: {e}")
            self.status = "unhealthy"
            return False
    
    async def _connect_command(self) -> bool:
        """Connect to command-based MCP server"""
        try:
            # Start the command process
            env = {**self.config.env} if self.config.env else {}
            
            self.process = subprocess.Popen(
                [self.config.command] + (self.config.args or []),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
                text=True
            )
            
            # Give the process a moment to start
            await asyncio.sleep(1)
            
            # Check if process is still running
            if self.process.poll() is None:
                self.status = "healthy"
                await self._discover_tools()
                return True
            else:
                self.status = "unhealthy"
                return False
                
        except Exception as e:
            logger.error(f"Command MCP server connection failed: {e}")
            self.status = "unhealthy"
            return False
    
    async def _discover_tools(self) -> None:
        """Discover available tools from the MCP server"""
        try:
            if self.config.type == "http":
                await self._discover_tools_http()
            elif self.config.type == "command":
                await self._discover_tools_command()
        except Exception as e:
            logger.error(f"Tool discovery failed for {self.config.name}: {e}")
    
    async def _discover_tools_http(self) -> None:
        """Discover tools from HTTP MCP server"""
        try:
            if not self.client:
                return
                
            response = await self.client.get("/tools")
            if response.status_code == 200:
                tools_data = response.json()
                self.available_tools = []
                
                for tool_data in tools_data.get("tools", []):
                    tool = MCPTool(
                        name=tool_data["name"],
                        description=tool_data.get("description", ""),
                        parameters=tool_data.get("parameters", {}),
                        server_name=self.config.name
                    )
                    self.available_tools.append(tool)
                    
        except Exception as e:
            logger.error(f"HTTP tool discovery failed: {e}")
    
    async def _discover_tools_command(self) -> None:
        """Discover tools from command MCP server"""
        try:
            if not self.process:
                return
            
            # Send tools discovery request via stdin
            request = {"method": "tools/list", "id": 1}
            self.process.stdin.write(json.dumps(request) + "\n")
            self.process.stdin.flush()
            
            # Read response from stdout
            response_line = self.process.stdout.readline()
            if response_line:
                response_data = json.loads(response_line)
                
                if "result" in response_data:
                    self.available_tools = []
                    for tool_data in response_data["result"].get("tools", []):
                        tool = MCPTool(
                            name=tool_data["name"],
                            description=tool_data.get("description", ""),
                            parameters=tool_data.get("parameters", {}),
                            server_name=self.config.name
                        )
                        self.available_tools.append(tool)
                        
        except Exception as e:
            logger.error(f"Command tool discovery failed: {e}")
    
    async def execute_tool(self, tool_call: MCPToolCall) -> MCPToolResult:
        """Execute a tool on this MCP server"""
        start_time = time.time()
        
        try:
            if self.config.type == "http":
                result = await self._execute_tool_http(tool_call)
            elif self.config.type == "command":
                result = await self._execute_tool_command(tool_call)
            else:
                raise ConfigurationError(f"Unsupported server type: {self.config.type}")
            
            execution_time = time.time() - start_time
            
            return MCPToolResult(
                call_id=tool_call.call_id,
                tool_name=tool_call.tool_name,
                success=True,
                result=result,
                execution_time=execution_time
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"Tool execution failed: {e}")
            
            return MCPToolResult(
                call_id=tool_call.call_id,
                tool_name=tool_call.tool_name,
                success=False,
                error=str(e),
                execution_time=execution_time
            )
    
    async def _execute_tool_http(self, tool_call: MCPToolCall) -> Any:
        """Execute tool via HTTP"""
        if not self.client:
            raise ExternalServiceError("MCP", "HTTP client not initialized")
        
        response = await self.client.post(
            f"/tools/{tool_call.tool_name}/execute",
            json=tool_call.parameters
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            raise ExternalServiceError("MCP", f"Tool execution failed: {response.text}")
    
    async def _execute_tool_command(self, tool_call: MCPToolCall) -> Any:
        """Execute tool via command interface"""
        if not self.process:
            raise ExternalServiceError("MCP", "Command process not initialized")
        
        request = {
            "method": "tools/call",
            "id": tool_call.call_id,
            "params": {
                "name": tool_call.tool_name,
                "arguments": tool_call.parameters
            }
        }
        
        self.process.stdin.write(json.dumps(request) + "\n")
        self.process.stdin.flush()
        
        # Read response
        response_line = self.process.stdout.readline()
        if response_line:
            response_data = json.loads(response_line)
            
            if "result" in response_data:
                return response_data["result"]
            elif "error" in response_data:
                raise ExternalServiceError("MCP", response_data["error"]["message"])
        
        raise ExternalServiceError("MCP", "No response from command server")
    
    async def health_check(self) -> bool:
        """Check server health"""
        try:
            if self.config.type == "http":
                if self.client:
                    response = await self.client.get("/health")
                    healthy = response.status_code == 200
                else:
                    healthy = False
            elif self.config.type == "command":
                healthy = self.process and self.process.poll() is None
            else:
                healthy = False
            
            self.status = "healthy" if healthy else "unhealthy"
            self.last_check = datetime.now()
            return healthy
            
        except Exception as e:
            logger.error(f"Health check failed for {self.config.name}: {e}")
            self.status = "unhealthy"
            self.last_check = datetime.now()
            return False
    
    async def disconnect(self) -> None:
        """Disconnect from the MCP server"""
        try:
            if self.client:
                await self.client.aclose()
                self.client = None
            
            if self.process:
                self.process.terminate()
                try:
                    self.process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                self.process = None
                
        except Exception as e:
            logger.error(f"Error disconnecting from {self.config.name}: {e}")


class MCPManager:
    """Manager for MCP server connections and tool execution"""
    
    def __init__(self):
        self.servers: Dict[str, MCPServerConnection] = {}
        self.config: Optional[MCPConfig] = None
    
    async def configure_servers(self, config: MCPConfig) -> None:
        """Configure MCP servers from config"""
        try:
            # Disconnect existing servers
            await self._disconnect_all_servers()
            
            self.config = config
            self.servers = {}
            
            # Connect to new servers
            for server_name, server_config in config.servers.items():
                if server_config.enabled and server_config.validate_config():
                    connection = MCPServerConnection(server_config)
                    self.servers[server_name] = connection
                    
                    # Attempt to connect
                    success = await connection.connect()
                    if success:
                        logger.info(f"Successfully connected to MCP server: {server_name}")
                    else:
                        logger.warning(f"Failed to connect to MCP server: {server_name}")
                        
        except Exception as e:
            logger.error(f"Failed to configure MCP servers: {e}")
            raise ConfigurationError(f"MCP configuration failed: {e}")
    
    async def get_available_tools(self) -> List[MCPTool]:
        """Get all available tools from all connected servers"""
        tools = []
        for connection in self.servers.values():
            if connection.status == "healthy":
                tools.extend(connection.available_tools)
        return tools
    
    async def execute_tool(self, tool_name: str, parameters: Dict[str, Any]) -> MCPToolResult:
        """Execute a tool by name"""
        # Find the server that has this tool
        target_server = None
        for connection in self.servers.values():
            if connection.status == "healthy":
                for tool in connection.available_tools:
                    if tool.name == tool_name:
                        target_server = connection
                        break
                if target_server:
                    break
        
        if not target_server:
            raise ValidationError(f"Tool '{tool_name}' not found or server unavailable")
        
        # Create tool call
        tool_call = MCPToolCall(
            tool_name=tool_name,
            parameters=parameters
        )
        
        # Execute the tool
        return await target_server.execute_tool(tool_call)
    
    async def health_check_servers(self) -> Dict[str, MCPServerStatus]:
        """Check health of all configured servers"""
        status_map = {}
        
        for server_name, connection in self.servers.items():
            is_healthy = await connection.health_check()
            
            status = MCPServerStatus(
                name=server_name,
                type=connection.config.type,
                status=connection.status,
                last_check=connection.last_check,
                available_tools=[tool.name for tool in connection.available_tools]
            )
            
            status_map[server_name] = status
        
        return status_map
    
    async def get_server_status(self, server_name: str) -> Optional[MCPServerStatus]:
        """Get status of a specific server"""
        if server_name not in self.servers:
            return None
        
        connection = self.servers[server_name]
        await connection.health_check()
        
        return MCPServerStatus(
            name=server_name,
            type=connection.config.type,
            status=connection.status,
            last_check=connection.last_check,
            available_tools=[tool.name for tool in connection.available_tools]
        )
    
    async def _disconnect_all_servers(self) -> None:
        """Disconnect from all servers"""
        for connection in self.servers.values():
            await connection.disconnect()
        self.servers.clear()
    
    async def close(self) -> None:
        """Close all connections and cleanup"""
        await self._disconnect_all_servers()


# Global MCP manager instance
mcp_manager = MCPManager()