from fastapi import APIRouter, HTTPException, Depends
from typing import List, Dict, Any
import logging

from models.mcp import MCPConfig, MCPServerStatus, MCPTool
from models.base import BaseResponse, ErrorResponse
from services.mcp_manager import mcp_manager
from services.config_service import ConfigService
from exceptions.base import ValidationError, ExternalServiceError, ConfigurationError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/mcp", tags=["mcp"])

# Dependency to get config service
async def get_config_service() -> ConfigService:
    return ConfigService()


@router.get("/config", response_model=MCPConfig)
async def get_mcp_config(
    config_service: ConfigService = Depends(get_config_service)
):
    """
    Get current MCP configuration
    """
    try:
        config = await config_service.get_mcp_config()
        return config
        
    except Exception as e:
        logger.error(f"Error getting MCP config: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get MCP configuration")


@router.put("/config", response_model=BaseResponse)
async def update_mcp_config(
    config: MCPConfig,
    config_service: ConfigService = Depends(get_config_service)
):
    """
    Update MCP configuration and reconnect servers
    """
    try:
        # Validate configuration
        for server_name, server_config in config.servers.items():
            if not server_config.validate_config():
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid configuration for server '{server_name}'"
                )
        
        # Save configuration
        await config_service.save_mcp_config(config)
        
        # Reconfigure MCP manager
        await mcp_manager.configure_servers(config)
        
        return BaseResponse(
            message="MCP configuration updated successfully"
        )
        
    except ValidationError as e:
        logger.warning(f"Validation error updating MCP config: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except ConfigurationError as e:
        logger.error(f"Configuration error updating MCP config: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error updating MCP config: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/servers/status", response_model=Dict[str, MCPServerStatus])
async def get_servers_status():
    """
    Get health status of all configured MCP servers
    """
    try:
        status_map = await mcp_manager.health_check_servers()
        return status_map
        
    except Exception as e:
        logger.error(f"Error getting server status: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get server status")


@router.get("/servers/{server_name}/status", response_model=MCPServerStatus)
async def get_server_status(server_name: str):
    """
    Get health status of a specific MCP server
    """
    try:
        status = await mcp_manager.get_server_status(server_name)
        
        if not status:
            raise HTTPException(
                status_code=404,
                detail=f"Server '{server_name}' not found"
            )
        
        return status
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting server status: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get server status")


@router.get("/tools", response_model=List[MCPTool])
async def get_available_tools():
    """
    Get all available tools from connected MCP servers
    """
    try:
        tools = await mcp_manager.get_available_tools()
        return tools
        
    except Exception as e:
        logger.error(f"Error getting available tools: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get available tools")


@router.post("/tools/{tool_name}/execute")
async def execute_tool(
    tool_name: str,
    parameters: Dict[str, Any]
):
    """
    Execute a specific MCP tool
    """
    try:
        result = await mcp_manager.execute_tool(tool_name, parameters)
        
        if result.success:
            return {
                "success": True,
                "result": result.result,
                "execution_time": result.execution_time
            }
        else:
            return {
                "success": False,
                "error": result.error,
                "execution_time": result.execution_time
            }
        
    except ValidationError as e:
        logger.warning(f"Validation error executing tool: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except ExternalServiceError as e:
        logger.error(f"External service error executing tool: {str(e)}")
        raise HTTPException(status_code=503, detail=f"Service unavailable: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error executing tool: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/servers/reconnect", response_model=BaseResponse)
async def reconnect_servers(
    config_service: ConfigService = Depends(get_config_service)
):
    """
    Reconnect all MCP servers using current configuration
    """
    try:
        config = await config_service.get_mcp_config()
        await mcp_manager.configure_servers(config)
        
        return BaseResponse(
            message="MCP servers reconnected successfully"
        )
        
    except Exception as e:
        logger.error(f"Error reconnecting servers: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to reconnect servers")