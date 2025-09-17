import pytest
from exceptions.base import (
    AppException, 
    ValidationError, 
    NotFoundError, 
    ConfigurationError, 
    ExternalServiceError
)


class TestExceptions:
    """Test custom exception classes"""
    
    def test_app_exception(self):
        """Test base AppException"""
        exc = AppException(
            message="Test error",
            error_code="TEST_ERROR",
            status_code=400,
            details={"key": "value"}
        )
        assert exc.message == "Test error"
        assert exc.error_code == "TEST_ERROR"
        assert exc.status_code == 400
        assert exc.details == {"key": "value"}
        assert str(exc) == "Test error"
    
    def test_validation_error(self):
        """Test ValidationError"""
        exc = ValidationError("Invalid input", {"field": "username"})
        assert exc.message == "Invalid input"
        assert exc.error_code == "VALIDATION_ERROR"
        assert exc.status_code == 400
        assert exc.details == {"field": "username"}
    
    def test_not_found_error(self):
        """Test NotFoundError"""
        exc = NotFoundError("User", "123")
        assert exc.message == "User with identifier '123' not found"
        assert exc.error_code == "NOT_FOUND"
        assert exc.status_code == 404
        assert exc.details == {"resource": "User", "identifier": "123"}
    
    def test_configuration_error(self):
        """Test ConfigurationError"""
        exc = ConfigurationError("Missing API key", {"service": "openai"})
        assert exc.message == "Missing API key"
        assert exc.error_code == "CONFIGURATION_ERROR"
        assert exc.status_code == 500
        assert exc.details == {"service": "openai"}
    
    def test_external_service_error(self):
        """Test ExternalServiceError"""
        exc = ExternalServiceError("OpenAI", "Connection timeout", {"timeout": 30})
        assert exc.message == "External service 'OpenAI' error: Connection timeout"
        assert exc.error_code == "EXTERNAL_SERVICE_ERROR"
        assert exc.status_code == 502
        assert exc.details == {"timeout": 30}