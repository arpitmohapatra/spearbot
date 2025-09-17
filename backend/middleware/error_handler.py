from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.middleware.base import BaseHTTPMiddleware
from exceptions.base import AppException
from models.base import ErrorResponse
from config.logging import get_request_logger
import logging
import uuid
import time
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


class ErrorHandlerMiddleware(BaseHTTPMiddleware):
    """Enhanced middleware to handle exceptions and return structured error responses"""
    
    async def dispatch(self, request: Request, call_next):
        # Generate correlation ID for request tracking
        correlation_id = str(uuid.uuid4())
        request.state.correlation_id = correlation_id
        
        # Extract request info for logging
        client_ip = self._get_client_ip(request)
        user_agent = request.headers.get("user-agent", "")
        request_method = request.method
        request_path = str(request.url.path)
        
        # Create request logger with context
        request_logger = get_request_logger(
            correlation_id=correlation_id,
            request_method=request_method,
            request_path=request_path,
            client_ip=client_ip,
            user_agent=user_agent
        )
        
        # Log request start
        start_time = time.time()
        request_logger.info(f"Request started: {request_method} {request_path}")
        
        try:
            response = await call_next(request)
            
            # Log successful request
            duration_ms = round((time.time() - start_time) * 1000, 2)
            request_logger.info(
                f"Request completed: {request_method} {request_path}",
                extra={
                    "status_code": response.status_code,
                    "duration_ms": duration_ms
                }
            )
            
            # Add correlation ID to response headers
            response.headers["X-Request-ID"] = correlation_id
            return response
            
        except AppException as e:
            duration_ms = round((time.time() - start_time) * 1000, 2)
            
            request_logger.error(
                f"Application error: {e.message}",
                extra={
                    "error_code": e.error_code,
                    "status_code": e.status_code,
                    "duration_ms": duration_ms,
                    "error_details": e.details
                }
            )
            
            return self._create_error_response(
                status_code=e.status_code,
                message=e.message,
                error_code=e.error_code,
                details=e.details,
                correlation_id=correlation_id
            )
            
        except HTTPException as e:
            duration_ms = round((time.time() - start_time) * 1000, 2)
            
            request_logger.warning(
                f"HTTP error: {e.detail}",
                extra={
                    "status_code": e.status_code,
                    "duration_ms": duration_ms
                }
            )
            
            return self._create_error_response(
                status_code=e.status_code,
                message=e.detail,
                error_code="HTTP_ERROR",
                correlation_id=correlation_id
            )
            
        except RequestValidationError as e:
            duration_ms = round((time.time() - start_time) * 1000, 2)
            
            request_logger.warning(
                f"Validation error: {str(e)}",
                extra={
                    "status_code": 422,
                    "duration_ms": duration_ms,
                    "validation_errors": e.errors()
                }
            )
            
            return self._create_error_response(
                status_code=422,
                message="Request validation failed",
                error_code="VALIDATION_ERROR",
                details={"validation_errors": e.errors()},
                correlation_id=correlation_id
            )
            
        except Exception as e:
            duration_ms = round((time.time() - start_time) * 1000, 2)
            
            request_logger.error(
                f"Unexpected error: {str(e)}",
                extra={
                    "status_code": 500,
                    "duration_ms": duration_ms,
                    "exception_type": type(e).__name__
                },
                exc_info=True
            )
            
            return self._create_error_response(
                status_code=500,
                message="Internal server error",
                error_code="INTERNAL_ERROR",
                correlation_id=correlation_id
            )
    
    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP from request headers"""
        # Check for forwarded headers first (for reverse proxy setups)
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip
        
        # Fallback to direct client IP
        if hasattr(request, "client") and request.client:
            return request.client.host
        
        return "unknown"
    
    def _create_error_response(
        self,
        status_code: int,
        message: str,
        error_code: str,
        correlation_id: str,
        details: Optional[dict] = None
    ) -> JSONResponse:
        """Create standardized error response"""
        error_details = details or {}
        error_details["correlation_id"] = correlation_id
        error_details["timestamp"] = datetime.utcnow().isoformat() + "Z"
        
        response = JSONResponse(
            status_code=status_code,
            content=ErrorResponse(
                message=message,
                error_code=error_code,
                details=error_details
            ).model_dump(mode='json')
        )
        
        # Add correlation ID to response headers
        response.headers["X-Request-ID"] = correlation_id
        return response