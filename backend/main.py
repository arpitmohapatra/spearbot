from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
import logging
import os

from config.logging import setup_logging
from middleware.error_handler import ErrorHandlerMiddleware
from api.health import router as health_router
from api.config import router as config_router
from api.documents import router as documents_router
from api.chat import router as chat_router
from api.mcp import router as mcp_router
from models.base import BaseResponse, ErrorResponse

# Setup enhanced logging
log_level = os.getenv("LOG_LEVEL", "INFO")
log_file = os.getenv("LOG_FILE")
setup_logging(log_level=log_level, log_file=log_file)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="LLM Chat Agent API",
    description="Backend API for LLM Chat Agent with Ask, RAG, and Agent modes",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# Add error handling middleware
app.add_middleware(ErrorHandlerMiddleware)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # Added Vite default port
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health_router)
app.include_router(config_router)
app.include_router(documents_router)
app.include_router(chat_router)
app.include_router(mcp_router)

@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    """Custom 404 handler"""
    correlation_id = getattr(request.state, 'correlation_id', 'unknown')
    
    logger.warning(
        f"404 Not Found: {request.url.path}",
        extra={
            "correlation_id": correlation_id,
            "request_method": request.method,
            "request_path": str(request.url.path),
            "status_code": 404
        }
    )
    
    return JSONResponse(
        status_code=404,
        content=ErrorResponse(
            message="Not Found",
            error_code="HTTP_ERROR",
            details={
                "path": str(request.url.path),
                "correlation_id": correlation_id
            }
        ).model_dump(mode='json')
    )

@app.get("/", response_model=BaseResponse)
async def root():
    """Root endpoint"""
    logger.info("Root endpoint accessed")
    return BaseResponse(message="LLM Chat Agent API is running")

@app.on_event("startup")
async def startup_event():
    """Application startup event"""
    logger.info(
        "LLM Chat Agent API starting up",
        extra={
            "version": "1.0.0",
            "environment": os.getenv("ENVIRONMENT", "development"),
            "log_level": log_level
        }
    )

@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown event"""
    logger.info("LLM Chat Agent API shutting down")

if __name__ == "__main__":
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=8000,
        log_config=None  # Use our custom logging configuration
    )