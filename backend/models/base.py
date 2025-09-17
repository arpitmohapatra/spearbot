from pydantic import BaseModel, Field
from typing import Optional, Any, Dict
from datetime import datetime


class BaseResponse(BaseModel):
    """Base response model for all API responses"""
    success: bool = True
    message: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class ErrorResponse(BaseResponse):
    """Error response model"""
    success: bool = False
    error_code: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


class HealthResponse(BaseResponse):
    """Health check response model"""
    status: str
    service: str
    version: str = "1.0.0"


class StatusResponse(BaseResponse):
    """Status response model"""
    status: str
    version: str
    services: Dict[str, str]