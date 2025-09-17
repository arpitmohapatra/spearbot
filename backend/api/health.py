from fastapi import APIRouter, Depends
from models.base import HealthResponse, StatusResponse
from utils.circuit_breaker import circuit_breaker_manager
from config.logging import LoggerMixin
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status="healthy",
        service="llm-chat-agent-api",
        message="Service is running normally"
    )


@router.get("/status", response_model=StatusResponse)
async def get_status():
    """Detailed status endpoint with circuit breaker information"""
    
    # Get circuit breaker states
    circuit_states = circuit_breaker_manager.get_all_states()
    
    # Determine overall service health based on circuit breakers
    services = {
        "api": "healthy",
        "database": "not_configured",
        "vector_store": "not_configured", 
        "llm": "not_configured"
    }
    
    # Update service status based on circuit breakers
    for breaker_name, state in circuit_states.items():
        if "llm" in breaker_name:
            if state["state"] == "open":
                services["llm"] = "degraded"
            elif state["state"] == "half_open":
                services["llm"] = "recovering"
            else:
                services["llm"] = "healthy"
    
    # Determine overall status
    overall_status = "running"
    if any(status == "degraded" for status in services.values()):
        overall_status = "degraded"
    elif any(status == "recovering" for status in services.values()):
        overall_status = "recovering"
    
    logger.info(
        "Status check requested",
        extra={
            "overall_status": overall_status,
            "circuit_breakers": len(circuit_states),
            "services": services
        }
    )
    
    return StatusResponse(
        status=overall_status,
        version="1.0.0",
        services=services,
        message="All core services status",
        details={
            "circuit_breakers": circuit_states,
            "timestamp": "2024-01-01T00:00:00Z"  # This would be current timestamp in real implementation
        }
    )

@router.get("/circuit-breakers")
async def get_circuit_breaker_status():
    """Get detailed circuit breaker status"""
    states = circuit_breaker_manager.get_all_states()
    
    logger.info(
        "Circuit breaker status requested",
        extra={
            "breaker_count": len(states),
            "breakers": list(states.keys())
        }
    )
    
    return {
        "circuit_breakers": states,
        "summary": {
            "total": len(states),
            "open": len([s for s in states.values() if s["state"] == "open"]),
            "closed": len([s for s in states.values() if s["state"] == "closed"]),
            "half_open": len([s for s in states.values() if s["state"] == "half_open"])
        }
    }

@router.post("/circuit-breakers/{breaker_name}/reset")
async def reset_circuit_breaker(breaker_name: str):
    """Reset a specific circuit breaker"""
    try:
        circuit_breaker_manager.reset_breaker(breaker_name)
        
        logger.info(
            f"Circuit breaker reset: {breaker_name}",
            extra={
                "breaker_name": breaker_name,
                "action": "reset"
            }
        )
        
        return {"message": f"Circuit breaker '{breaker_name}' has been reset"}
    except Exception as e:
        logger.error(
            f"Failed to reset circuit breaker: {breaker_name}",
            extra={
                "breaker_name": breaker_name,
                "error": str(e)
            }
        )
        return {"error": f"Failed to reset circuit breaker: {str(e)}"}

@router.post("/circuit-breakers/reset-all")
async def reset_all_circuit_breakers():
    """Reset all circuit breakers"""
    try:
        circuit_breaker_manager.reset_all()
        
        logger.info(
            "All circuit breakers reset",
            extra={"action": "reset_all"}
        )
        
        return {"message": "All circuit breakers have been reset"}
    except Exception as e:
        logger.error(
            "Failed to reset all circuit breakers",
            extra={"error": str(e)}
        )
        return {"error": f"Failed to reset circuit breakers: {str(e)}"}