import logging
import logging.config
import sys
from datetime import datetime
from typing import Dict, Any
import json
import os


class StructuredFormatter(logging.Formatter):
    """Custom formatter for structured logging"""
    
    def format(self, record: logging.LogRecord) -> str:
        # Create base log entry
        log_entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # Add correlation ID if available
        if hasattr(record, 'correlation_id'):
            log_entry["correlation_id"] = record.correlation_id
            
        # Add error code if available
        if hasattr(record, 'error_code'):
            log_entry["error_code"] = record.error_code
            
        # Add status code if available
        if hasattr(record, 'status_code'):
            log_entry["status_code"] = record.status_code
            
        # Add user ID if available
        if hasattr(record, 'user_id'):
            log_entry["user_id"] = record.user_id
            
        # Add request info if available
        if hasattr(record, 'request_method'):
            log_entry["request"] = {
                "method": record.request_method,
                "path": getattr(record, 'request_path', ''),
                "user_agent": getattr(record, 'user_agent', ''),
                "ip": getattr(record, 'client_ip', ''),
            }
            
        # Add performance metrics if available
        if hasattr(record, 'duration_ms'):
            log_entry["performance"] = {
                "duration_ms": record.duration_ms
            }
            
        # Add exception info if available
        if record.exc_info:
            log_entry["exception"] = {
                "type": record.exc_info[0].__name__ if record.exc_info[0] else None,
                "message": str(record.exc_info[1]) if record.exc_info[1] else None,
                "traceback": self.formatException(record.exc_info) if record.exc_info else None
            }
            
        # Add extra fields
        for key, value in record.__dict__.items():
            if key not in ['name', 'msg', 'args', 'levelname', 'levelno', 'pathname', 
                          'filename', 'module', 'lineno', 'funcName', 'created', 'msecs', 
                          'relativeCreated', 'thread', 'threadName', 'processName', 'process',
                          'getMessage', 'exc_info', 'exc_text', 'stack_info', 'correlation_id',
                          'error_code', 'status_code', 'user_id', 'request_method', 'request_path',
                          'user_agent', 'client_ip', 'duration_ms']:
                if not key.startswith('_'):
                    log_entry[key] = value
                    
        return json.dumps(log_entry, default=str)


def setup_logging(log_level: str = "INFO", log_file: str = None) -> None:
    """Setup structured logging configuration"""
    
    # Determine log level
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)
    
    # Create formatters
    structured_formatter = StructuredFormatter()
    console_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Setup handlers
    handlers = []
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(numeric_level)
    
    # Use structured format in production, simple format in development
    if os.getenv("ENVIRONMENT", "development") == "production":
        console_handler.setFormatter(structured_formatter)
    else:
        console_handler.setFormatter(console_formatter)
    
    handlers.append(console_handler)
    
    # File handler if specified
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(numeric_level)
        file_handler.setFormatter(structured_formatter)
        handlers.append(file_handler)
    
    # Configure root logger
    logging.basicConfig(
        level=numeric_level,
        handlers=handlers,
        force=True
    )
    
    # Configure specific loggers
    loggers_config = {
        "uvicorn.access": {"level": "WARNING"},
        "uvicorn.error": {"level": "INFO"},
        "httpx": {"level": "WARNING"},
        "chromadb": {"level": "WARNING"},
        "openai": {"level": "INFO"},
    }
    
    for logger_name, config in loggers_config.items():
        logger = logging.getLogger(logger_name)
        logger.setLevel(getattr(logging, config["level"]))


class LoggerMixin:
    """Mixin to add structured logging capabilities to classes"""
    
    @property
    def logger(self) -> logging.Logger:
        """Get logger for this class"""
        return logging.getLogger(self.__class__.__module__ + "." + self.__class__.__name__)
    
    def log_info(self, message: str, **kwargs):
        """Log info message with extra context"""
        self.logger.info(message, extra=kwargs)
    
    def log_warning(self, message: str, **kwargs):
        """Log warning message with extra context"""
        self.logger.warning(message, extra=kwargs)
    
    def log_error(self, message: str, **kwargs):
        """Log error message with extra context"""
        self.logger.error(message, extra=kwargs)
    
    def log_debug(self, message: str, **kwargs):
        """Log debug message with extra context"""
        self.logger.debug(message, extra=kwargs)
    
    def log_exception(self, message: str, **kwargs):
        """Log exception with traceback and extra context"""
        self.logger.exception(message, extra=kwargs)


def get_request_logger(correlation_id: str = None, **context) -> logging.Logger:
    """Get a logger with request context"""
    logger = logging.getLogger("request")
    
    # Create a custom adapter that adds context to all log records
    class ContextAdapter(logging.LoggerAdapter):
        def process(self, msg, kwargs):
            extra = kwargs.get('extra', {})
            if correlation_id:
                extra['correlation_id'] = correlation_id
            extra.update(context)
            kwargs['extra'] = extra
            return msg, kwargs
    
    return ContextAdapter(logger, {})