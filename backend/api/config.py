from fastapi import APIRouter, HTTPException, Depends
from models.config import LLMConfig, MCPConfig, LLMConfigResponse, MCPConfigResponse
from services.config_service import ConfigService
from exceptions.base import ConfigurationError

router = APIRouter(prefix="/api/config", tags=["configuration"])


def get_config_service() -> ConfigService:
    """Dependency to get config service instance"""
    return ConfigService()


@router.get("/llm", response_model=LLMConfigResponse)
async def get_llm_config(config_service: ConfigService = Depends(get_config_service)):
    """Get LLM configuration"""
    try:
        config = config_service.get_llm_config()
        return LLMConfigResponse(
            config=config,
            message="LLM configuration retrieved successfully"
        )
    except ConfigurationError as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/llm/test", response_model=LLMConfigResponse)
async def test_llm_config(
    config: LLMConfig,
    config_service: ConfigService = Depends(get_config_service)
):
    """Test LLM configuration without saving"""
    try:
        # Validate configuration
        await config_service.validate_llm_config(config)
        
        return LLMConfigResponse(
            config=config,
            message="LLM configuration test successful"
        )
    except ConfigurationError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/llm", response_model=LLMConfigResponse)
async def update_llm_config(
    config: LLMConfig,
    config_service: ConfigService = Depends(get_config_service)
):
    """Update LLM configuration"""
    try:
        # Validate configuration
        await config_service.validate_llm_config(config)
        
        # Save configuration
        config_service.save_llm_config(config)
        
        return LLMConfigResponse(
            config=config,
            message="LLM configuration updated successfully"
        )
    except ConfigurationError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/mcp", response_model=MCPConfigResponse)
async def get_mcp_config(config_service: ConfigService = Depends(get_config_service)):
    """Get MCP configuration"""
    try:
        config = config_service.get_mcp_config()
        return MCPConfigResponse(
            config=config,
            message="MCP configuration retrieved successfully"
        )
    except ConfigurationError as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/mcp", response_model=MCPConfigResponse)
async def update_mcp_config(
    config: MCPConfig,
    config_service: ConfigService = Depends(get_config_service)
):
    """Update MCP configuration"""
    try:
        # Validate configuration
        config_service.validate_mcp_config(config)
        
        # Save configuration
        config_service.save_mcp_config(config)
        
        return MCPConfigResponse(
            config=config,
            message="MCP configuration updated successfully"
        )
    except ConfigurationError as e:
        raise HTTPException(status_code=400, detail=str(e))