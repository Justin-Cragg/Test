"""
Tests for structured logging configuration.

These tests verify that:
- Structured logging is properly configured
- Context variables work correctly
- Performance timing utilities function as expected
- JSON formatting includes all required fields
"""

import pytest
import logging
import json
from io import StringIO
from config.logging_config import (
    get_structured_logger,
    set_logging_context,
    clear_logging_context,
    log_with_context,
    PerformanceTimer,
    log_performance,
    StructuredJsonFormatter,
)


@pytest.fixture
def log_stream():
    """Create a string stream to capture log output."""
    return StringIO()


@pytest.fixture
def json_logger(log_stream):
    """Create a logger with JSON formatting that writes to a stream."""
    logger = logging.getLogger("test_logger")
    logger.setLevel(logging.DEBUG)
    
    # Remove any existing handlers
    logger.handlers = []
    
    # Create handler with JSON formatter
    handler = logging.StreamHandler(log_stream)
    handler.setLevel(logging.DEBUG)
    formatter = StructuredJsonFormatter()
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    
    return logger


class TestStructuredLogging:
    """Test suite for structured logging functionality."""
    
    def test_basic_logging(self, json_logger, log_stream):
        """Test that basic logging produces valid JSON."""
        json_logger.info("Test message")
        
        log_output = log_stream.getvalue()
        assert log_output, "Log output should not be empty"
        
        # Parse JSON
        log_entry = json.loads(log_output.strip())
        
        # Verify standard fields
        assert log_entry["level"] == "INFO"
        assert log_entry["message"] == "Test message"
        assert "timestamp" in log_entry
        assert "module" in log_entry
        assert "function" in log_entry
        assert "line" in log_entry
    
    def test_logging_with_context(self, json_logger, log_stream):
        """Test that context variables are included in logs."""
        # Set context
        set_logging_context(
            request_id="test-request-123",
            user_id=42,
            username="testuser",
            client_id=99
        )
        
        try:
            json_logger.info("Test with context")
            
            log_output = log_stream.getvalue()
            log_entry = json.loads(log_output.strip())
            
            # Verify context is included
            assert log_entry["request_id"] == "test-request-123"
            assert log_entry["user_id"] == 42
            assert log_entry["username"] == "testuser"
            assert log_entry["client_id"] == 99
        finally:
            clear_logging_context()
    
    def test_context_clearing(self, json_logger, log_stream):
        """Test that clearing context removes variables from logs."""
        # Set and then clear context
        set_logging_context(request_id="temp-id", user_id=1)
        clear_logging_context()
        
        json_logger.info("After clear")
        
        log_output = log_stream.getvalue()
        log_entry = json.loads(log_output.strip())
        
        # Context fields should not be present
        assert "request_id" not in log_entry
        assert "user_id" not in log_entry
    
    def test_log_with_extra_context(self, json_logger, log_stream):
        """Test logging with additional context fields."""
        log_with_context(
            json_logger,
            logging.INFO,
            "Operation completed",
            operation="data_export",
            record_count=150,
            status="success"
        )
        
        log_output = log_stream.getvalue()
        log_entry = json.loads(log_output.strip())
        
        # Verify extra fields are present
        assert log_entry["operation"] == "data_export"
        assert log_entry["record_count"] == 150
        assert log_entry["status"] == "success"
    
    def test_performance_timer_success(self, json_logger, log_stream):
        """Test PerformanceTimer logs duration on success."""
        with PerformanceTimer(json_logger, "test_operation", test_id=123):
            pass  # Simulate work
        
        log_output = log_stream.getvalue()
        lines = log_output.strip().split('\n')
        
        # Should have at least one log entry (completion)
        assert len(lines) >= 1
        
        # Check completion log
        completion_log = json.loads(lines[-1])
        assert completion_log["operation"] == "test_operation"
        assert "duration_ms" in completion_log
        assert completion_log["status"] == "success"
        assert completion_log["test_id"] == 123
    
    def test_performance_timer_failure(self, json_logger, log_stream):
        """Test PerformanceTimer logs errors with duration."""
        with pytest.raises(ValueError):
            with PerformanceTimer(json_logger, "failing_operation"):
                raise ValueError("Test error")
        
        log_output = log_stream.getvalue()
        lines = log_output.strip().split('\n')
        
        # Check error log
        error_log = json.loads(lines[-1])
        assert error_log["operation"] == "failing_operation"
        assert error_log["level"] == "ERROR"
        assert "duration_ms" in error_log
        assert error_log["status"] == "error"
        assert error_log["error_type"] == "ValueError"
    
    def test_performance_decorator(self, json_logger, log_stream):
        """Test @log_performance decorator."""
        
        @log_performance(json_logger, "decorated_function")
        def test_function(x, y):
            return x + y
        
        result = test_function(5, 3)
        assert result == 8
        
        log_output = log_stream.getvalue()
        log_entry = json.loads(log_output.strip())
        
        assert log_entry["operation"] == "decorated_function"
        assert "duration_ms" in log_entry
        assert log_entry["status"] == "success"
        assert log_entry["function"] == "test_function"
    
    def test_performance_decorator_with_error(self, json_logger, log_stream):
        """Test @log_performance decorator handles errors."""
        
        @log_performance(json_logger, "failing_decorated_function")
        def failing_function():
            raise RuntimeError("Test error")
        
        with pytest.raises(RuntimeError):
            failing_function()
        
        log_output = log_stream.getvalue()
        log_entry = json.loads(log_output.strip())
        
        assert log_entry["level"] == "ERROR"
        assert log_entry["operation"] == "failing_decorated_function"
        assert log_entry["status"] == "error"
        assert log_entry["error_type"] == "RuntimeError"
    
    def test_exception_logging(self, json_logger, log_stream):
        """Test that exceptions are properly logged with tracebacks."""
        try:
            raise ValueError("Test exception")
        except ValueError:
            json_logger.error("An error occurred", exc_info=True)
        
        log_output = log_stream.getvalue()
        log_entry = json.loads(log_output.strip())
        
        assert log_entry["level"] == "ERROR"
        assert "exception" in log_entry
        assert "ValueError" in log_entry["exception"]
        assert "Test exception" in log_entry["exception"]
    
    def test_get_structured_logger(self):
        """Test that get_structured_logger returns a logger instance."""
        logger = get_structured_logger("test.module")
        assert isinstance(logger, logging.Logger)
        assert logger.name == "test.module"


class TestLoggingIntegration:
    """Integration tests for logging in realistic scenarios."""
    
    def test_request_processing_scenario(self, json_logger, log_stream):
        """Simulate a request processing scenario with context."""
        # Simulate request start
        set_logging_context(
            request_id="req-abc-123",
            user_id=100,
            username="john.doe",
            client_id=50
        )
        
        try:
            # Log request received
            json_logger.info(
                "Request received",
                extra={"method": "POST", "path": "/api/cleanse"}
            )
            
            # Simulate processing with timing
            with PerformanceTimer(json_logger, "data_processing", record_count=250):
                # Simulate work
                pass
            
            # Log completion
            json_logger.info(
                "Request completed",
                extra={"status_code": 200}
            )
            
            # Verify all logs have context
            log_output = log_stream.getvalue()
            lines = log_output.strip().split('\n')
            
            for line in lines:
                log_entry = json.loads(line)
                assert log_entry["request_id"] == "req-abc-123"
                assert log_entry["user_id"] == 100
                assert log_entry["username"] == "john.doe"
                assert log_entry["client_id"] == 50
        finally:
            clear_logging_context()
    
    def test_celery_task_scenario(self, json_logger, log_stream):
        """Simulate a Celery task execution scenario."""
        task_id = "task-xyz-789"
        client_id = 25
        
        # Set task context
        set_logging_context(request_id=task_id, client_id=client_id)
        
        try:
            # Log task start
            log_with_context(
                json_logger,
                logging.INFO,
                "Celery task started",
                event="task_started",
                task_name="cleanse_dataset_task"
            )
            
            # Simulate task work with timing
            with PerformanceTimer(
                json_logger, 
                "rule_processing",
                rule_count=10,
                item_count=1000
            ):
                pass
            
            # Log task completion
            log_with_context(
                json_logger,
                logging.INFO,
                "Celery task completed",
                event="task_completed",
                status="success"
            )
            
            # Verify logs
            log_output = log_stream.getvalue()
            lines = log_output.strip().split('\n')
            
            # All logs should have task context
            for line in lines:
                log_entry = json.loads(line)
                assert log_entry["request_id"] == task_id
                assert log_entry["client_id"] == client_id
        finally:
            clear_logging_context()
