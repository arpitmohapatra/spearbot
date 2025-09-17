import asyncio
import random
import time
from typing import Callable, Any, Optional, List, Type
from dataclasses import dataclass
from config.logging import LoggerMixin


@dataclass
class RetryConfig:
    max_attempts: int = 3
    base_delay: float = 1.0
    max_delay: float = 60.0
    exponential_base: float = 2.0
    jitter: bool = True
    retryable_exceptions: Optional[List[Type[Exception]]] = None


class RetryManager(LoggerMixin):
    """Retry manager with exponential backoff and jitter"""
    
    def __init__(self, config: RetryConfig = None):
        self.config = config or RetryConfig()
    
    async def execute_with_retry(
        self,
        func: Callable,
        *args,
        operation_name: str = "operation",
        **kwargs
    ) -> Any:
        """Execute function with retry logic"""
        
        last_exception = None
        
        for attempt in range(1, self.config.max_attempts + 1):
            try:
                self.log_debug(
                    f"Executing {operation_name}, attempt {attempt}/{self.config.max_attempts}",
                    extra={
                        "operation": operation_name,
                        "attempt": attempt,
                        "max_attempts": self.config.max_attempts
                    }
                )
                
                result = await func(*args, **kwargs)
                
                if attempt > 1:
                    self.log_info(
                        f"Operation {operation_name} succeeded on attempt {attempt}",
                        extra={
                            "operation": operation_name,
                            "attempt": attempt,
                            "success_after_retry": True
                        }
                    )
                
                return result
                
            except Exception as e:
                last_exception = e
                
                # Check if this exception is retryable
                if not self._is_retryable_exception(e):
                    self.log_warning(
                        f"Operation {operation_name} failed with non-retryable exception: {str(e)}",
                        extra={
                            "operation": operation_name,
                            "attempt": attempt,
                            "exception_type": type(e).__name__,
                            "retryable": False
                        }
                    )
                    raise
                
                # Don't retry on last attempt
                if attempt == self.config.max_attempts:
                    self.log_error(
                        f"Operation {operation_name} failed after {attempt} attempts: {str(e)}",
                        extra={
                            "operation": operation_name,
                            "attempt": attempt,
                            "max_attempts": self.config.max_attempts,
                            "final_failure": True,
                            "exception_type": type(e).__name__
                        }
                    )
                    break
                
                # Calculate delay for next attempt
                delay = self._calculate_delay(attempt)
                
                self.log_warning(
                    f"Operation {operation_name} failed on attempt {attempt}, retrying in {delay:.2f}s: {str(e)}",
                    extra={
                        "operation": operation_name,
                        "attempt": attempt,
                        "delay_seconds": delay,
                        "exception_type": type(e).__name__,
                        "retryable": True
                    }
                )
                
                # Wait before retry
                await asyncio.sleep(delay)
        
        # All attempts failed
        raise last_exception
    
    def _is_retryable_exception(self, exception: Exception) -> bool:
        """Check if exception is retryable"""
        if self.config.retryable_exceptions is None:
            # Default retryable exceptions
            retryable_types = (
                ConnectionError,
                TimeoutError,
                asyncio.TimeoutError,
            )
            return isinstance(exception, retryable_types)
        
        return any(isinstance(exception, exc_type) for exc_type in self.config.retryable_exceptions)
    
    def _calculate_delay(self, attempt: int) -> float:
        """Calculate delay with exponential backoff and jitter"""
        # Exponential backoff
        delay = self.config.base_delay * (self.config.exponential_base ** (attempt - 1))
        
        # Apply maximum delay
        delay = min(delay, self.config.max_delay)
        
        # Add jitter to avoid thundering herd
        if self.config.jitter:
            jitter_range = delay * 0.1  # 10% jitter
            delay += random.uniform(-jitter_range, jitter_range)
        
        return max(0, delay)


def retry_on_failure(
    max_attempts: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    exponential_base: float = 2.0,
    jitter: bool = True,
    retryable_exceptions: Optional[List[Type[Exception]]] = None,
    operation_name: str = None
):
    """Decorator for adding retry logic to async functions"""
    
    def decorator(func: Callable):
        async def wrapper(*args, **kwargs):
            config = RetryConfig(
                max_attempts=max_attempts,
                base_delay=base_delay,
                max_delay=max_delay,
                exponential_base=exponential_base,
                jitter=jitter,
                retryable_exceptions=retryable_exceptions
            )
            
            retry_manager = RetryManager(config)
            op_name = operation_name or f"{func.__module__}.{func.__name__}"
            
            return await retry_manager.execute_with_retry(
                func, *args, operation_name=op_name, **kwargs
            )
        
        return wrapper
    return decorator


class BulkRetryManager(LoggerMixin):
    """Manager for bulk operations with individual retry logic"""
    
    def __init__(self, config: RetryConfig = None):
        self.config = config or RetryConfig()
        self.retry_manager = RetryManager(config)
    
    async def execute_bulk_with_retry(
        self,
        items: List[Any],
        func: Callable,
        operation_name: str = "bulk_operation",
        fail_fast: bool = False
    ) -> List[Any]:
        """Execute bulk operation with individual retry for each item"""
        
        results = []
        errors = []
        
        self.log_info(
            f"Starting bulk operation {operation_name} with {len(items)} items",
            extra={
                "operation": operation_name,
                "item_count": len(items),
                "fail_fast": fail_fast
            }
        )
        
        for i, item in enumerate(items):
            try:
                result = await self.retry_manager.execute_with_retry(
                    func,
                    item,
                    operation_name=f"{operation_name}_item_{i}"
                )
                results.append({"index": i, "item": item, "result": result, "success": True})
                
            except Exception as e:
                error_info = {
                    "index": i,
                    "item": item,
                    "error": str(e),
                    "error_type": type(e).__name__,
                    "success": False
                }
                errors.append(error_info)
                results.append(error_info)
                
                self.log_error(
                    f"Bulk operation {operation_name} failed for item {i}: {str(e)}",
                    extra={
                        "operation": operation_name,
                        "item_index": i,
                        "exception_type": type(e).__name__
                    }
                )
                
                if fail_fast:
                    self.log_error(
                        f"Bulk operation {operation_name} stopping due to fail_fast=True",
                        extra={
                            "operation": operation_name,
                            "failed_at_index": i,
                            "total_items": len(items)
                        }
                    )
                    break
        
        success_count = len([r for r in results if r.get("success", False)])
        error_count = len(errors)
        
        self.log_info(
            f"Bulk operation {operation_name} completed: {success_count} succeeded, {error_count} failed",
            extra={
                "operation": operation_name,
                "success_count": success_count,
                "error_count": error_count,
                "total_items": len(items)
            }
        )
        
        return results