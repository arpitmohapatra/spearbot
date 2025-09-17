from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Literal, Union
from datetime import datetime


class MCPServerConfig(BaseModel):
    """MCP server configuration model"""
    name: str
    type: Literal["http", "command"]
    url: Optional[str] = None
    command: Optional[str] = None
    args: Optional[List[str]] = None
    env: Optional[Dict[str, str]] = None
    enabled: bool = True
    timeout: int = 30
    
    def validate_config(self) -> bool:
        """Validate server configuration"""
        if self.type == "http" and not self.url:
            return False
        if self.type == "command" and not self.command:
            return False
        return True


class MCPConfig(BaseModel):
    """MCP configuration containing multiple servers"""
    servers: Dict[str, MCPServerConfig]
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class MCPTool(BaseModel):
    """MCP tool definition"""
    name: str
    description: str
    parameters: Dict[str, Any]
    server_name: str
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class MCPToolCall(BaseModel):
    """MCP tool call request"""
    tool_name: str
    parameters: Dict[str, Any]
    call_id: str = Field(default_factory=lambda: str(datetime.now().timestamp()))


class MCPToolResult(BaseModel):
    """MCP tool execution result"""
    call_id: str
    tool_name: str
    success: bool
    result: Optional[Any] = None
    error: Optional[str] = None
    execution_time: float
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class MCPServerStatus(BaseModel):
    """MCP server health status"""
    name: str
    type: str
    status: Literal["healthy", "unhealthy", "unknown"]
    last_check: datetime
    error_message: Optional[str] = None
    available_tools: List[str] = []
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class AgentChatRequest(BaseModel):
    """Agent mode chat request with tool capabilities"""
    message: str
    conversation_id: Optional[str] = None
    mode: Literal["agent"]
    context: Optional[Dict[str, Any]] = None
    available_tools: Optional[List[str]] = None
    max_tool_calls: int = 5


class AgentChatResponse(BaseModel):
    """Agent mode chat response with tool execution details"""
    message: str
    conversation_id: str
    tools_used: List[MCPToolResult] = []
    processing_time: float
    tool_call_count: int = 0
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }