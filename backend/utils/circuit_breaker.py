import asyncio
import time
from enum import Enum
from typing import Callable, Any, Optional, Dict
from dataclasses import dataclass
from config.logging import LoggerMixin


class CircuitState(Enum):
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Circuit is open, failing fast
    HALF_OPEN = "half_open"  # Testing if service is back


@dataclass
class CircuitBreakerConfig:
    failure_threshold: int = 5          # Number of failures before opening
    recovery_timeout: int = 60          # Seconds before trying half-open
    success_threshold: int = 3          # Successes needed to close from half-open
    timeout: int = 30                   # Request timeout in seconds


class CircuitBreaker(LoggerMixin):
    """Circuit breaker implementation for graceful degradation"""
    
    def __init__(self, name: str, config: CircuitBreakerConfig = None):
        self.name = name
        self.config = config or CircuitBreakerConfig()
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = 0
        self.next_attempt_time = 0
        
    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with circuit breaker protection"""
        
        # Check if circuit is open and if we should try again
        if self.state == CircuitState.OPEN:
            if time.time() < self.next_attempt_time:
                self.log_warning(
                    f"Circuit breaker {self.name} is OPEN, failing fast",
                    extra={
                        "circuit_name": self.name,
                        "state": self.state.value,
                        "failure_count": self.failure_count
                    }
                )
                raise CircuitBreakerOpenError(f"Circuit breaker {self.name} is open")
            else:
                # Try half-open state
                self.state = CircuitState.HALF_OPEN
                self.success_count = 0
                self.log_info(
                    f"Circuit breaker {self.name} transitioning to HALF_OPEN",
                    extra={"circuit_name": self.name, "state": self.state.value}
                )
        
        try:
            # Execute function with timeout
            result = await asyncio.wait_for(
                func(*args, **kwargs),
                timeout=self.config.timeout
            )
            
            # Handle success
            await self._on_success()
            return result
            
        except asyncio.TimeoutError:
            self.log_error(
                f"Circuit breaker {self.name} timeout",
                extra={
                    "circuit_name": self.name,
                    "timeout": self.config.timeout
                }
            )
            await self._on_failure()
            raise CircuitBreakerTimeoutError(f"Circuit breaker {self.name} timeout")
            
        except Exception as e:
            self.log_error(
                f"Circuit breaker {self.name} failure: {str(e)}",
                extra={
                    "circuit_name": self.name,
                    "error": str(e),
                    "error_type": type(e).__name__
                }
            )
            await self._on_failure()
            raise
    
    async def _on_success(self):
        """Handle successful execution"""
        if self.state == CircuitState.HALF_OPEN:
            self.success_count += 1
            if self.success_count >= self.config.success_threshold:
                self._close_circuit()
        elif self.state == CircuitState.CLOSED:
            # Reset failure count on success
            self.failure_count = 0
    
    async def _on_failure(self):
        """Handle failed execution"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.state == CircuitState.HALF_OPEN:
            # Go back to open on any failure in half-open state
            self._open_circuit()
        elif (self.state == CircuitState.CLOSED and 
              self.failure_count >= self.config.failure_threshold):
            self._open_circuit()
    
    def _open_circuit(self):
        """Open the circuit"""
        self.state = CircuitState.OPEN
        self.next_attempt_time = time.time() + self.config.recovery_timeout
        self.log_warning(
            f"Circuit breaker {self.name} OPENED",
            extra={
                "circuit_name": self.name,
                "state": self.state.value,
                "failure_count": self.failure_count,
                "next_attempt_time": self.next_attempt_time
            }
        )
    
    def _close_circuit(self):
        """Close the circuit"""
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.log_info(
            f"Circuit breaker {self.name} CLOSED",
            extra={
                "circuit_name": self.name,
                "state": self.state.value
            }
        )
    
    def get_state(self) -> Dict[str, Any]:
        """Get current circuit breaker state"""
        return {
            "name": self.name,
            "state": self.state.value,
            "failure_count": self.failure_count,
            "success_count": self.success_count,
            "last_failure_time": self.last_failure_time,
            "next_attempt_time": self.next_attempt_time if self.state == CircuitState.OPEN else None
        }


class CircuitBreakerOpenError(Exception):
    """Exception raised when circuit breaker is open"""
    pass


class CircuitBreakerTimeoutError(Exception):
    """Exception raised when circuit breaker times out"""
    pass


class CircuitBreakerManager(LoggerMixin):
    """Manager for multiple circuit breakers"""
    
    def __init__(self):
        self._breakers: Dict[str, CircuitBreaker] = {}
    
    def get_breaker(self, name: str, config: CircuitBreakerConfig = None) -> CircuitBreaker:
        """Get or create a circuit breaker"""
        if name not in self._breakers:
            self._breakers[name] = CircuitBreaker(name, config)
            self.log_info(f"Created circuit breaker: {name}")
        return self._breakers[name]
    
    def get_all_states(self) -> Dict[str, Dict[str, Any]]:
        """Get states of all circuit breakers"""
        return {name: breaker.get_state() for name, breaker in self._breakers.items()}
    
    def reset_breaker(self, name: str):
        """Reset a specific circuit breaker"""
        if name in self._breakers:
            breaker = self._breakers[name]
            breaker.state = CircuitState.CLOSED
            breaker.failure_count = 0
            breaker.success_count = 0
            self.log_info(f"Reset circuit breaker: {name}")
    
    def reset_all(self):
        """Reset all circuit breakers"""
        for name in self._breakers:
            self.reset_breaker(name)
        self.log_info("Reset all circuit breakers")


# Global circuit breaker manager
circuit_breaker_manager = CircuitBreakerManager()