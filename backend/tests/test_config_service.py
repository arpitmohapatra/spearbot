import pytest
import tempfile
import os
from unittest.mock import patch, AsyncMock
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.models import Base, ConfigurationModel
from services.config_service import ConfigService
from models.config import LLMConfig, MCPConfig, MCPServerConfig
from exceptions.base import ConfigurationError


@pytest.fixture
def temp_db():
    """Create a temporary database for testing"""
    # Create temporary database file
    db_fd, db_path = tempfile.mkstemp()
    os.close(db_fd)
    
    # Create engine and tables
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    
    # Patch the SessionLocal to use test database
    original_session = ConfigService.__init__
    
    def mock_init(self):
        TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        self.db = TestSessionLocal()
    
    ConfigService.__init__ = mock_init
    
    yield db_path
    
    # Cleanup
    ConfigService.__init__ = original_session
    os.unlink(db_path)


class TestConfigService:
    """Test configuration service"""
    
    def test_get_default_llm_config(self, temp_db):
        """Test getting default LLM configuration when none exists"""
        service = ConfigService()
        config = service.get_llm_config()
        
        assert config is not None
        assert config.provider == "azure_openai"
        assert config.model_name == "gpt-3.5-turbo"
        assert config.temperature == 0.7
        assert config.max_tokens == 4000
    
    def test_save_and_get_llm_config(self, temp_db):
        """Test saving and retrieving LLM configuration"""
        service = ConfigService()
        
        # Create test configuration
        test_config = LLMConfig(
            provider="openai",
            api_key="test-key",
            endpoint="https://api.openai.com/v1",
            model_name="gpt-4",
            temperature=0.5,
            max_tokens=2000
        )
        
        # Save configuration
        service.save_llm_config(test_config)
        
        # Retrieve configuration
        retrieved_config = service.get_llm_config()
        
        assert retrieved_config.provider == "openai"
        assert retrieved_config.api_key == "test-key"
        assert retrieved_config.endpoint == "https://api.openai.com/v1"
        assert retrieved_config.model_name == "gpt-4"
        assert retrieved_config.temperature == 0.5
        assert retrieved_config.max_tokens == 2000
    
    def test_get_default_mcp_config(self, temp_db):
        """Test getting default MCP configuration when none exists"""
        service = ConfigService()
        config = service.get_mcp_config()
        
        assert config is not None
        assert config.servers == {}
    
    def test_save_and_get_mcp_config(self, temp_db):
        """Test saving and retrieving MCP configuration"""
        service = ConfigService()
        
        # Create test configuration
        test_server = MCPServerConfig(
            name="test-server",
            type="http",
            url="http://localhost:8080",
            enabled=True
        )
        
        test_config = MCPConfig(
            servers={"test-server": test_server}
        )
        
        # Save configuration
        service.save_mcp_config(test_config)
        
        # Retrieve configuration
        retrieved_config = service.get_mcp_config()
        
        assert "test-server" in retrieved_config.servers
        server = retrieved_config.servers["test-server"]
        assert server.name == "test-server"
        assert server.type == "http"
        assert server.url == "http://localhost:8080"
        assert server.enabled is True
    
    @pytest.mark.asyncio
    async def test_validate_llm_config_success(self, temp_db):
        """Test successful LLM configuration validation"""
        service = ConfigService()
        
        config = LLMConfig(
            provider="openai",
            api_key="test-key",
            endpoint="https://api.openai.com/v1",
            model_name="gpt-4"
        )
        
        # Mock the LLM service validation
        with patch('services.llm_service.LLMService') as mock_llm_service:
            mock_instance = AsyncMock()
            mock_llm_service.return_value = mock_instance
            mock_instance.validate_connection.return_value = True
            
            result = await service.validate_llm_config(config)
            assert result is True
    
    @pytest.mark.asyncio
    async def test_validate_llm_config_missing_key(self, temp_db):
        """Test LLM configuration validation with missing API key"""
        service = ConfigService()
        
        config = LLMConfig(
            provider="openai",
            api_key="",
            endpoint="https://api.openai.com/v1",
            model_name="gpt-4"
        )
        
        with pytest.raises(ConfigurationError, match="API key and endpoint are required"):
            await service.validate_llm_config(config)
    
    def test_validate_mcp_config_success(self, temp_db):
        """Test successful MCP configuration validation"""
        service = ConfigService()
        
        test_server = MCPServerConfig(
            name="test-server",
            type="http",
            url="http://localhost:8080"
        )
        
        config = MCPConfig(
            servers={"test-server": test_server}
        )
        
        assert service.validate_mcp_config(config) is True
    
    def test_validate_mcp_config_http_missing_url(self, temp_db):
        """Test MCP configuration validation with HTTP server missing URL"""
        service = ConfigService()
        
        test_server = MCPServerConfig(
            name="test-server",
            type="http",
            url=""
        )
        
        config = MCPConfig(
            servers={"test-server": test_server}
        )
        
        with pytest.raises(ConfigurationError, match="HTTP server 'test-server' requires a URL"):
            service.validate_mcp_config(config)
    
    def test_validate_mcp_config_command_missing_command(self, temp_db):
        """Test MCP configuration validation with command server missing command"""
        service = ConfigService()
        
        test_server = MCPServerConfig(
            name="test-server",
            type="command",
            command=""
        )
        
        config = MCPConfig(
            servers={"test-server": test_server}
        )
        
        with pytest.raises(ConfigurationError, match="Command server 'test-server' requires a command"):
            service.validate_mcp_config(config)