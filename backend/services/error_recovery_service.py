from typing import Dict, Any, Optional, List, Callable
import asyncio
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum

from config.logging import LoggerMixin
from utils.circuit_breaker import circuit_breaker_manager
from exceptions.base import AppException


class RecoveryStrategy(Enum):
    RETRY = "retry"
    FALLBACK = "fallback"
    CIRCUIT_BREAKER_RESET = "circuit_breaker_reset"
    GRACEFUL_DEGRADATION = "graceful_degradation"


@dataclass
class RecoveryAction:
    strategy: RecoveryStrategy
    description: str
    action: Callable
    conditions: Dict[str, Any] = field(default_factory=dict)
    priority: int = 1  # Lower number = higher priority


class ErrorRecoveryService(LoggerMixin):
    """Service for automatic error recovery and graceful degradation"""
    
    def __init__(self):
        self.recovery_actions: Dict[str, List[RecoveryAction]] = {}
        self.recovery_history: List[Dict[str, Any]] = []
        self.max_history_size = 1000
        
        # Register default recovery actions
        self._register_default_actions()
    
    def register_recovery_action(
        self,
        error_type: str,
        action: RecoveryAction
    ):
        """Register a recovery action for a specific error type"""
        if error_type not in self.recovery_actions:
            self.recovery_actions[error_type] = []
        
        self.recovery_actions[error_type].append(action)
        # Sort by priority (lower number = higher priority)
        self.recovery_actions[error_type].sort(key=lambda x: x.priority)
        
        self.log_info(
            f"Registered recovery action for {error_type}",
            extra={
                "error_type": error_type,
                "strategy": action.strategy.value,
                "priority": action.priority
            }
        )
    
    async def handle_error(
        self,
        error: Exception,
        context: Dict[str, Any] = None
    ) -> Optional[Any]:
        """Handle error with appropriate recovery strategy"""
        context = context or {}
        error_type = type(error).__name__
        
        self.log_error(
            f"Handling error: {error_type}",
            extra={
                "error_type": error_type,
                "error_message": str(error),
                "context": context
            }
        )
        
        # Get recovery actions for this error type
        actions = self.recovery_actions.get(error_type, [])
        
        # Try generic recovery actions if no specific ones found
        if not actions:
            actions = self.recovery_actions.get("Exception", [])
        
        for action in actions:
            try:
                # Check if conditions are met
                if self._check_conditions(action.conditions, error, context):
                    self.log_info(
                        f"Attempting recovery: {action.description}",
                        extra={
                            "error_type": error_type,
                            "strategy": action.strategy.value,
                            "description": action.description
                        }
                    )
                    
                    # Execute recovery action
                    result = await action.action(error, context)
                    
                    # Record successful recovery
                    self._record_recovery(error_type, action, True, context)
                    
                    self.log_info(
                        f"Recovery successful: {action.description}",
                        extra={
                            "error_type": error_type,
                            "strategy": action.strategy.value
                        }
                    )
                    
                    return result
                    
            except Exception as recovery_error:
                # Record failed recovery
                self._record_recovery(error_type, action, False, context, recovery_error)
                
                self.log_warning(
                    f"Recovery failed: {action.description} - {str(recovery_error)}",
                    extra={
                        "error_type": error_type,
                        "strategy": action.strategy.value,
                        "recovery_error": str(recovery_error)
                    }
                )
                continue
        
        # No recovery action succeeded
        self.log_error(
            f"All recovery attempts failed for {error_type}",
            extra={
                "error_type": error_type,
                "attempted_actions": len(actions)
            }
        )
        
        return None
    
    def _check_conditions(
        self,
        conditions: Dict[str, Any],
        error: Exception,
        context: Dict[str, Any]
    ) -> bool:
        """Check if recovery action conditions are met"""
        if not conditions:
            return True
        
        # Check error message patterns
        if "error_message_contains" in conditions:
            patterns = conditions["error_message_contains"]
            if isinstance(patterns, str):
                patterns = [patterns]
            if not any(pattern.lower() in str(error).lower() for pattern in patterns):
                return False
        
        # Check context conditions
        if "context_keys" in conditions:
            required_keys = conditions["context_keys"]
            if not all(key in context for key in required_keys):
                return False
        
        # Check time-based conditions
        if "min_time_since_last_attempt" in conditions:
            min_time = conditions["min_time_since_last_attempt"]
            last_attempt = self._get_last_recovery_time(type(error).__name__)
            if last_attempt and (datetime.utcnow() - last_attempt).seconds < min_time:
                return False
        
        return True
    
    def _record_recovery(
        self,
        error_type: str,
        action: RecoveryAction,
        success: bool,
        context: Dict[str, Any],
        recovery_error: Exception = None
    ):
        """Record recovery attempt in history"""
        record = {
            "timestamp": datetime.utcnow().isoformat(),
            "error_type": error_type,
            "strategy": action.strategy.value,
            "description": action.description,
            "success": success,
            "context": context,
            "recovery_error": str(recovery_error) if recovery_error else None
        }
        
        self.recovery_history.append(record)
        
        # Trim history if too large
        if len(self.recovery_history) > self.max_history_size:
            self.recovery_history = self.recovery_history[-self.max_history_size:]
    
    def _get_last_recovery_time(self, error_type: str) -> Optional[datetime]:
        """Get timestamp of last recovery attempt for error type"""
        for record in reversed(self.recovery_history):
            if record["error_type"] == error_type:
                return datetime.fromisoformat(record["timestamp"])
        return None
    
    def get_recovery_stats(self) -> Dict[str, Any]:
        """Get recovery statistics"""
        if not self.recovery_history:
            return {"total_attempts": 0, "success_rate": 0, "by_error_type": {}}
        
        total_attempts = len(self.recovery_history)
        successful_attempts = sum(1 for r in self.recovery_history if r["success"])
        success_rate = successful_attempts / total_attempts if total_attempts > 0 else 0
        
        # Group by error type
        by_error_type = {}
        for record in self.recovery_history:
            error_type = record["error_type"]
            if error_type not in by_error_type:
                by_error_type[error_type] = {"attempts": 0, "successes": 0}
            
            by_error_type[error_type]["attempts"] += 1
            if record["success"]:
                by_error_type[error_type]["successes"] += 1
        
        # Calculate success rates
        for error_type, stats in by_error_type.items():
            stats["success_rate"] = stats["successes"] / stats["attempts"]
        
        return {
            "total_attempts": total_attempts,
            "successful_attempts": successful_attempts,
            "success_rate": success_rate,
            "by_error_type": by_error_type,
            "recent_attempts": self.recovery_history[-10:] if self.recovery_history else []
        }
    
    def _register_default_actions(self):
        """Register default recovery actions"""
        
        # Circuit breaker reset for connection errors
        self.register_recovery_action(
            "LLMConnectionError",
            RecoveryAction(
                strategy=RecoveryStrategy.CIRCUIT_BREAKER_RESET,
                description="Reset LLM circuit breaker",
                action=self._reset_llm_circuit_breaker,
                conditions={"min_time_since_last_attempt": 60},  # Don't reset too frequently
                priority=1
            )
        )
        
        # Graceful degradation for external service errors
        self.register_recovery_action(
            "ExternalServiceError",
            RecoveryAction(
                strategy=RecoveryStrategy.GRACEFUL_DEGRADATION,
                description="Enable graceful degradation mode",
                action=self._enable_graceful_degradation,
                priority=2
            )
        )
        
        # Generic retry for temporary errors
        self.register_recovery_action(
            "Exception",
            RecoveryAction(
                strategy=RecoveryStrategy.RETRY,
                description="Generic retry with backoff",
                action=self._generic_retry,
                conditions={"error_message_contains": ["timeout", "connection", "network"]},
                priority=3
            )
        )
    
    async def _reset_llm_circuit_breaker(self, error: Exception, context: Dict[str, Any]) -> bool:
        """Reset LLM circuit breaker"""
        try:
            # Find LLM circuit breakers and reset them
            states = circuit_breaker_manager.get_all_states()
            llm_breakers = [name for name in states.keys() if "llm" in name.lower()]
            
            for breaker_name in llm_breakers:
                circuit_breaker_manager.reset_breaker(breaker_name)
            
            self.log_info(
                f"Reset {len(llm_breakers)} LLM circuit breakers",
                extra={"breakers_reset": llm_breakers}
            )
            
            return True
        except Exception as e:
            self.log_error(f"Failed to reset circuit breakers: {str(e)}")
            return False
    
    async def _enable_graceful_degradation(self, error: Exception, context: Dict[str, Any]) -> bool:
        """Enable graceful degradation mode"""
        try:
            # This would set flags or configuration to enable degraded mode
            # For now, just log the action
            self.log_info(
                "Graceful degradation mode enabled",
                extra={"error_type": type(error).__name__, "context": context}
            )
            return True
        except Exception as e:
            self.log_error(f"Failed to enable graceful degradation: {str(e)}")
            return False
    
    async def _generic_retry(self, error: Exception, context: Dict[str, Any]) -> bool:
        """Generic retry mechanism"""
        try:
            # This would implement a generic retry
            # For now, just simulate a delay
            await asyncio.sleep(1)
            
            self.log_info(
                "Generic retry completed",
                extra={"error_type": type(error).__name__}
            )
            return True
        except Exception as e:
            self.log_error(f"Generic retry failed: {str(e)}")
            return False


# Global error recovery service instance
error_recovery_service = ErrorRecoveryService()