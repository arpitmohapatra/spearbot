import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_root():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["message"] == "LLM Chat Agent API is running"
    assert "timestamp" in data

def test_health_check():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["status"] == "healthy"
    assert data["service"] == "llm-chat-agent-api"
    assert data["version"] == "1.0.0"
    assert "timestamp" in data

def test_status():
    response = client.get("/api/status")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["status"] == "running"
    assert data["version"] == "1.0.0"
    assert "services" in data
    assert "timestamp" in data