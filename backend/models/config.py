from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Literal
from datetime import datetime


class LLMConfig(BaseModel):
    """LLM configuration model"""
    provider: str = "azure_openai"
    api_key: str = Field(..., description="API key for the LLM service")
    endpoint: str = Field(..., description="API endpoint URL")
    model_name: str = Field(default="gpt-3.5-turbo", description="Model name to use")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="Temperature for generation")
    max_tokens: int = Field(default=4000, gt=0, description="Maximum tokens to generate")
    timeout: int = Field(default=30, gt=0, description="Request timeout in seconds")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class MCPServerConfig(BaseModel):
    """MCP server configuration model"""
    name: str = Field(..., description="Server name")
    type: Literal["http", "command"] = Field(..., description="Server type")
    url: Optional[str] = Field(None, description="URL for HTTP servers")
    command: Optional[str] = Field(None, description="Command for command-based servers")
    args: Optional[List[str]] = Field(default_factory=list, description="Command arguments")
    env: Optional[Dict[str, str]] = Field(default_factory=dict, description="Environment variables")
    enabled: bool = Field(default=True, description="Whether the server is enabled")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class MCPConfig(BaseModel):
    """MCP configuration model"""
    servers: Dict[str, MCPServerConfig] = Field(default_factory=dict, description="MCP servers configuration")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class ConfigResponse(BaseModel):
    """Configuration response model"""
    success: bool = True
    message: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class LLMConfigResponse(ConfigResponse):
    """LLM configuration response model"""
    config: Optional[LLMConfig] = None


class MCPConfigResponse(ConfigResponse):
    """MCP configuration response model"""
    config: Optional[MCPConfig] = None