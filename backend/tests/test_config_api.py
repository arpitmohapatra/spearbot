import pytest
import tempfile
import os
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from main import app
from models.config import LLMConfig, MCPConfig, MCPServerConfig
from database.models import Base, ConfigurationModel


@pytest.fixture
def client():
    """Create a test client with fresh database"""
    # Create temporary database file
    db_fd, db_path = tempfile.mkstemp()
    os.close(db_fd)
    
    # Create engine and tables
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    
    # Patch the SessionLocal to use test database
    from services.config_service import ConfigService
    original_init = ConfigService.__init__
    
    def mock_init(self):
        TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        self.db = TestSessionLocal()
    
    ConfigService.__init__ = mock_init
    
    with TestClient(app) as test_client:
        yield test_client
    
    # Cleanup
    ConfigService.__init__ = original_init
    os.unlink(db_path)


class TestConfigAPI:
    """Test configuration API endpoints"""
    
    def test_get_llm_config_default(self, client):
        """Test getting default LLM configuration"""
        response = client.get("/api/config/llm")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["config"]["provider"] == "azure_openai"
        assert data["config"]["model_name"] == "gpt-3.5-turbo"
        assert "timestamp" in data
    
    def test_update_llm_config(self, client):
        """Test updating LLM configuration"""
        config_data = {
            "provider": "openai",
            "api_key": "test-key",
            "endpoint": "https://api.openai.com/v1",
            "model_name": "gpt-4",
            "temperature": 0.5,
            "max_tokens": 2000,
            "timeout": 30
        }
        
        # Mock the LLM service validation
        with patch('services.llm_service.LLMService') as mock_llm_service:
            mock_instance = AsyncMock()
            mock_llm_service.return_value = mock_instance
            mock_instance.validate_connection.return_value = True
            
            response = client.put("/api/config/llm", json=config_data)
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["config"]["provider"] == "openai"
            assert data["config"]["api_key"] == "test-key"
            assert data["config"]["model_name"] == "gpt-4"
            assert data["message"] == "LLM configuration updated successfully"
    
    def test_test_llm_config(self, client):
        """Test LLM configuration without saving"""
        config_data = {
            "provider": "openai",
            "api_key": "test-key",
            "endpoint": "https://api.openai.com/v1",
            "model_name": "gpt-4",
            "temperature": 0.5,
            "max_tokens": 2000,
            "timeout": 30
        }
        
        # Mock the LLM service validation
        with patch('services.llm_service.LLMService') as mock_llm_service:
            mock_instance = AsyncMock()
            mock_llm_service.return_value = mock_instance
            mock_instance.validate_connection.return_value = True
            
            response = client.post("/api/config/llm/test", json=config_data)
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["message"] == "LLM configuration test successful"
    
    def test_update_llm_config_invalid(self, client):
        """Test updating LLM configuration with invalid data"""
        config_data = {
            "provider": "openai",
            "api_key": "",  # Missing API key
            "endpoint": "",  # Missing endpoint
            "model_name": "gpt-4"
        }
        
        response = client.put("/api/config/llm", json=config_data)
        assert response.status_code == 400
        assert "API key and endpoint are required" in response.json()["detail"]
    
    def test_get_mcp_config_default(self, client):
        """Test getting default MCP configuration"""
        response = client.get("/api/config/mcp")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["config"]["servers"] == {}
        assert "timestamp" in data
    
    def test_update_mcp_config(self, client):
        """Test updating MCP configuration"""
        config_data = {
            "servers": {
                "test-server": {
                    "name": "test-server",
                    "type": "http",
                    "url": "http://localhost:8080",
                    "enabled": True,
                    "args": [],
                    "env": {}
                }
            }
        }
        
        response = client.put("/api/config/mcp", json=config_data)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "test-server" in data["config"]["servers"]
        assert data["config"]["servers"]["test-server"]["type"] == "http"
        assert data["config"]["servers"]["test-server"]["url"] == "http://localhost:8080"
        assert data["message"] == "MCP configuration updated successfully"
    
    def test_update_mcp_config_invalid_http(self, client):
        """Test updating MCP configuration with invalid HTTP server"""
        config_data = {
            "servers": {
                "test-server": {
                    "name": "test-server",
                    "type": "http",
                    "url": "",  # Missing URL for HTTP server
                    "enabled": True,
                    "args": [],
                    "env": {}
                }
            }
        }
        
        response = client.put("/api/config/mcp", json=config_data)
        assert response.status_code == 400
        assert "HTTP server 'test-server' requires a URL" in response.json()["detail"]
    
    def test_update_mcp_config_invalid_command(self, client):
        """Test updating MCP configuration with invalid command server"""
        config_data = {
            "servers": {
                "test-server": {
                    "name": "test-server",
                    "type": "command",
                    "command": "",  # Missing command for command server
                    "enabled": True,
                    "args": [],
                    "env": {}
                }
            }
        }
        
        response = client.put("/api/config/mcp", json=config_data)
        assert response.status_code == 400
        assert "Command server 'test-server' requires a command" in response.json()["detail"]