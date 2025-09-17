from typing import Optional
from sqlalchemy.orm import Session
from database.models import ConfigurationModel, SessionLocal
from models.config import LLMConfig
from models.mcp import MCPConfig
from exceptions.base import ConfigurationError, NotFoundError
import json


class ConfigService:
    """Service for managing configuration storage and retrieval"""
    
    def __init__(self):
        self.db = SessionLocal()
    
    def __del__(self):
        if hasattr(self, 'db'):
            self.db.close()
    
    def get_llm_config(self) -> Optional[LLMConfig]:
        """Get LLM configuration"""
        try:
            config_record = self.db.query(ConfigurationModel).filter(
                ConfigurationModel.key == "llm_config"
            ).first()
            
            if not config_record:
                # Return None if no configuration exists
                return None
            
            config_data = config_record.get_json_value()
            return LLMConfig(**config_data)
        except Exception as e:
            raise ConfigurationError(f"Failed to retrieve LLM configuration: {str(e)}")
    
    def save_llm_config(self, config: LLMConfig) -> None:
        """Save LLM configuration"""
        try:
            config_record = self.db.query(ConfigurationModel).filter(
                ConfigurationModel.key == "llm_config"
            ).first()
            
            if config_record:
                config_record.set_json_value(config.model_dump())
            else:
                config_record = ConfigurationModel(
                    key="llm_config"
                )
                config_record.set_json_value(config.model_dump())
                self.db.add(config_record)
            
            self.db.commit()
        except Exception as e:
            self.db.rollback()
            raise ConfigurationError(f"Failed to save LLM configuration: {str(e)}")
    
    def get_mcp_config(self) -> Optional[MCPConfig]:
        """Get MCP configuration"""
        try:
            config_record = self.db.query(ConfigurationModel).filter(
                ConfigurationModel.key == "mcp_config"
            ).first()
            
            if not config_record:
                # Return empty MCP configuration
                return MCPConfig(servers={})
            
            config_data = config_record.get_json_value()
            return MCPConfig(**config_data)
        except Exception as e:
            raise ConfigurationError(f"Failed to retrieve MCP configuration: {str(e)}")
    
    def save_mcp_config(self, config: MCPConfig) -> None:
        """Save MCP configuration"""
        try:
            config_record = self.db.query(ConfigurationModel).filter(
                ConfigurationModel.key == "mcp_config"
            ).first()
            
            if config_record:
                config_record.set_json_value(config.model_dump())
            else:
                config_record = ConfigurationModel(
                    key="mcp_config"
                )
                config_record.set_json_value(config.model_dump())
                self.db.add(config_record)
            
            self.db.commit()
        except Exception as e:
            self.db.rollback()
            raise ConfigurationError(f"Failed to save MCP configuration: {str(e)}")
    
    async def validate_llm_config(self, config: LLMConfig) -> bool:
        """Validate LLM configuration by testing connection"""
        # Provider-specific validation rules (matching frontend)
        if not config.api_key or not config.api_key.strip():
            raise ConfigurationError("API key is required")
        
        # Provider-specific field requirements
        if config.provider == "azure_openai":
            if not config.endpoint or not config.endpoint.strip():
                raise ConfigurationError("Azure endpoint is required for Azure OpenAI")
            if not config.model_name or not config.model_name.strip():
                raise ConfigurationError("Deployment name is required for Azure OpenAI")
        elif config.provider in ["openai_compatible", "other"]:
            if not config.endpoint or not config.endpoint.strip():
                raise ConfigurationError("Endpoint is required for this provider")
            if not config.model_name or not config.model_name.strip():
                raise ConfigurationError("Model name is required for this provider")
        # OpenAI and Anthropic only require API key (endpoints are standard)
        
        # Test actual connection
        try:
            from services.llm_service import LLMService
            llm_service = LLMService(config)
            await llm_service.validate_connection()
            await llm_service.close()
            return True
        except Exception as e:
            raise ConfigurationError(f"LLM connection validation failed: {str(e)}")
    
    def validate_mcp_config(self, config: MCPConfig) -> bool:
        """Validate MCP configuration"""
        # TODO: Implement actual MCP server validation
        # For now, just check that server configurations are valid
        for server_name, server_config in config.servers.items():
            if server_config.type == "http" and not server_config.url:
                raise ConfigurationError(f"HTTP server '{server_name}' requires a URL")
            elif server_config.type == "command" and not server_config.command:
                raise ConfigurationError(f"Command server '{server_name}' requires a command")
        return True