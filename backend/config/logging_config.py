"""
Structured logging configuration for production-grade application.

This module provides:
- JSON-based structured logging for Grafana/Loki integration
- Request tracking with correlation IDs
- User and module context propagation
- Performance timing utilities
- Consistent logging patterns across the application
"""

import logging
import time
import functools
from typing import Any, Dict, Optional
from contextvars import ContextVar
from pythonjsonlogger import jsonlogger


# Context variables for storing request-scoped data
request_id_var: ContextVar[Optional[str]] = ContextVar('request_id', default=None)
user_id_var: ContextVar[Optional[int]] = ContextVar('user_id', default=None)
username_var: ContextVar[Optional[str]] = ContextVar('username', default=None)
client_id_var: ContextVar[Optional[int]] = ContextVar('client_id', default=None)


class StructuredJsonFormatter(jsonlogger.JsonFormatter):
    """
    Custom JSON formatter that includes context variables in every log message.
    
    This formatter automatically adds:
    - request_id: Correlation ID for tracing requests
    - user_id: ID of the authenticated user
    - username: Username of the authenticated user
    - client_id: Corporate client ID if in context
    - timestamp: ISO formatted timestamp
    - module: Logger name (typically module path)
    - level: Log level name
    """
    
    def add_fields(self, log_record: Dict[str, Any], record: logging.LogRecord, message_dict: Dict[str, Any]) -> None:
        """Add custom fields to the log record."""
        super().add_fields(log_record, record, message_dict)
        
        # Add timestamp in ISO format
        log_record['timestamp'] = self.formatTime(record, self.datefmt)
        
        # Add level name
        log_record['level'] = record.levelname
        
        # Add module/logger name
        log_record['module'] = record.name
        
        # Add function and line number for debugging
        log_record['function'] = record.funcName
        log_record['line'] = record.lineno
        
        # Add context variables if they exist
        request_id = request_id_var.get()
        if request_id:
            log_record['request_id'] = request_id
            
        user_id = user_id_var.get()
        if user_id:
            log_record['user_id'] = user_id
            
        username = username_var.get()
        if username:
            log_record['username'] = username
            
        client_id = client_id_var.get()
        if client_id:
            log_record['client_id'] = client_id
            
        # Add exception info if present
        if record.exc_info:
            log_record['exception'] = self.formatException(record.exc_info)


def set_logging_context(
    request_id: Optional[str] = None,
    user_id: Optional[int] = None,
    username: Optional[str] = None,
    client_id: Optional[int] = None
) -> None:
    """
    Set logging context variables for the current execution context.
    
    Args:
        request_id: Unique identifier for the request
        user_id: ID of the authenticated user
        username: Username of the authenticated user
        client_id: Corporate client ID
    """
    if request_id is not None:
        request_id_var.set(request_id)
    if user_id is not None:
        user_id_var.set(user_id)
    if username is not None:
        username_var.set(username)
    if client_id is not None:
        client_id_var.set(client_id)


def clear_logging_context() -> None:
    """Clear all logging context variables."""
    request_id_var.set(None)
    user_id_var.set(None)
    username_var.set(None)
    client_id_var.set(None)


def get_structured_logger(name: str) -> logging.Logger:
    """
    Get a logger configured for structured logging.
    
    Args:
        name: Logger name (typically __name__ from the calling module)
        
    Returns:
        Configured logger instance
    """
    return logging.getLogger(name)


def log_performance(logger: logging.Logger, operation: str, level: int = logging.INFO):
    """
    Decorator to log the execution time of a function.
    
    Usage:
        @log_performance(logger, "data_cleansing")
        def cleanse_data():
            ...
    
    Args:
        logger: Logger instance to use
        operation: Name of the operation being timed
        level: Log level to use (default: INFO)
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                duration_ms = (time.time() - start_time) * 1000
                logger.log(
                    level,
                    f"{operation} completed",
                    extra={
                        'operation': operation,
                        'duration_ms': round(duration_ms, 2),
                        'status': 'success',
                        'function': func.__name__
                    }
                )
                return result
            except Exception as e:
                duration_ms = (time.time() - start_time) * 1000
                logger.error(
                    f"{operation} failed",
                    extra={
                        'operation': operation,
                        'duration_ms': round(duration_ms, 2),
                        'status': 'error',
                        'error_type': type(e).__name__,
                        'error_message': str(e),
                        'function': func.__name__
                    },
                    exc_info=True
                )
                raise
        return wrapper
    return decorator


class PerformanceTimer:
    """
    Context manager for timing code blocks and logging results.
    
    Usage:
        with PerformanceTimer(logger, "database_query", client_id=123):
            # expensive operation
            ...
    """
    
    def __init__(self, logger: logging.Logger, operation: str, level: int = logging.INFO, **extra_context):
        """
        Initialize the performance timer.
        
        Args:
            logger: Logger instance to use
            operation: Name of the operation being timed
            level: Log level to use (default: INFO)
            **extra_context: Additional context to include in logs
        """
        self.logger = logger
        self.operation = operation
        self.level = level
        self.extra_context = extra_context
        self.start_time = None
        
    def __enter__(self):
        """Start the timer."""
        self.start_time = time.time()
        self.logger.log(
            logging.DEBUG,
            f"{self.operation} started",
            extra={'operation': self.operation, 'status': 'started', **self.extra_context}
        )
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Stop the timer and log results."""
        duration_ms = (time.time() - self.start_time) * 1000
        
        if exc_type is None:
            # Success case
            self.logger.log(
                self.level,
                f"{self.operation} completed",
                extra={
                    'operation': self.operation,
                    'duration_ms': round(duration_ms, 2),
                    'status': 'success',
                    **self.extra_context
                }
            )
        else:
            # Error case
            self.logger.error(
                f"{self.operation} failed",
                extra={
                    'operation': self.operation,
                    'duration_ms': round(duration_ms, 2),
                    'status': 'error',
                    'error_type': exc_type.__name__ if exc_type else None,
                    'error_message': str(exc_val) if exc_val else None,
                    **self.extra_context
                },
                exc_info=(exc_type, exc_val, exc_tb)
            )
        
        return False  # Don't suppress exceptions


def log_with_context(logger: logging.Logger, level: int, message: str, exc_info=False, **extra_context):
    """
    Log a message with additional context fields.
    
    Usage:
        log_with_context(logger, logging.INFO, "User action completed",
                        action="export", record_count=150)
    
    Args:
        logger: Logger instance to use
        level: Log level
        message: Log message
        exc_info: Whether to include exception info (default: False)
        **extra_context: Additional context fields to include
    """
    logger.log(level, message, extra=extra_context, exc_info=exc_info)
