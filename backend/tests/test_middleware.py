import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from exceptions.base import AppException, ValidationError
from middleware.error_handler import ErrorHandlerMiddleware

# Create test app
test_app = FastAPI()
test_app.add_middleware(ErrorHandlerMiddleware)


@test_app.get("/test-app-exception")
async def test_app_exception():
    raise AppException("Test app error", "TEST_ERROR", 400, {"test": "data"})


@test_app.get("/test-http-exception")
async def test_http_exception():
    raise HTTPException(status_code=403, detail="Forbidden")


@test_app.get("/test-validation-error")
async def test_validation_error():
    raise ValidationError("Invalid data", {"field": "test"})


@test_app.get("/test-unexpected-error")
async def test_unexpected_error():
    raise ValueError("Unexpected error")


@test_app.get("/test-success")
async def test_success():
    return {"message": "success"}


client = TestClient(test_app)


class TestErrorHandlerMiddleware:
    """Test error handler middleware"""
    
    def test_app_exception_handling(self):
        """Test AppException is properly handled"""
        response = client.get("/test-app-exception")
        assert response.status_code == 400
        data = response.json()
        assert data["success"] is False
        assert data["message"] == "Test app error"
        assert data["error_code"] == "TEST_ERROR"
        assert data["details"]["test"] == "data"
        assert "correlation_id" in data["details"]
    
    def test_http_exception_handling(self):
        """Test HTTPException is properly handled"""
        response = client.get("/test-http-exception")
        assert response.status_code == 403
        data = response.json()
        # FastAPI handles HTTPException differently, it returns {"detail": "message"}
        assert "detail" in data
        assert data["detail"] == "Forbidden"
    
    def test_validation_error_handling(self):
        """Test ValidationError is properly handled"""
        response = client.get("/test-validation-error")
        assert response.status_code == 400
        data = response.json()
        assert data["success"] is False
        assert data["message"] == "Invalid data"
        assert data["error_code"] == "VALIDATION_ERROR"
        assert data["details"]["field"] == "test"
        assert "correlation_id" in data["details"]
    
    def test_unexpected_error_handling(self):
        """Test unexpected errors are properly handled"""
        response = client.get("/test-unexpected-error")
        assert response.status_code == 500
        data = response.json()
        assert data["success"] is False
        assert data["message"] == "Internal server error"
        assert data["error_code"] == "INTERNAL_ERROR"
        assert "correlation_id" in data["details"]
    
    def test_successful_request(self):
        """Test successful requests pass through unchanged"""
        response = client.get("/test-success")
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "success"