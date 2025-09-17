import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


class TestHealthEndpoints:
    """Test health and status endpoints"""
    
    def test_root_endpoint(self):
        """Test root endpoint returns success"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["message"] == "LLM Chat Agent API is running"
        assert "timestamp" in data
    
    def test_health_check(self):
        """Test health check endpoint"""
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["status"] == "healthy"
        assert data["service"] == "llm-chat-agent-api"
        assert data["version"] == "1.0.0"
        assert data["message"] == "Service is running normally"
        assert "timestamp" in data
    
    def test_status_endpoint(self):
        """Test status endpoint"""
        response = client.get("/api/status")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["status"] == "running"
        assert data["version"] == "1.0.0"
        assert "services" in data
        assert data["services"]["api"] == "healthy"
        assert data["services"]["database"] == "not_configured"
        assert data["services"]["vector_store"] == "not_configured"
        assert data["services"]["llm"] == "not_configured"
        assert "timestamp" in data
    
    def test_nonexistent_endpoint(self):
        """Test that nonexistent endpoints return 404"""
        response = client.get("/api/nonexistent")
        assert response.status_code == 404
        data = response.json()
        assert data["success"] is False
        assert data["error_code"] == "HTTP_ERROR"
        assert "path" in data["details"]
        assert data["details"]["path"] == "/api/nonexistent"