#!/usr/bin/env python
"""
Example script demonstrating structured logging output.

This script shows what the JSON logging output looks like with various
scenarios including request context, performance timing, and error handling.

Run with:
    DJANGO_USE_JSON_LOGGING=True python example_logging_demo.py
"""
import os
import sys
import django
import logging

# Set up Django environment
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
os.environ['DJANGO_SECRET_KEY'] = 'demo-secret-key-for-logging-example'
os.environ['DJANGO_DEBUG'] = 'True'
os.environ['DJANGO_USE_JSON_LOGGING'] = 'True'
os.environ['DJANGO_ALLOWED_HOSTS'] = 'localhost,127.0.0.1'

django.setup()

from config.logging_config import (
    get_structured_logger,
    set_logging_context,
    clear_logging_context,
    log_with_context,
    PerformanceTimer,
    log_performance
)
import time


def main():
    """Demonstrate various structured logging scenarios."""
    logger = get_structured_logger('demo')
    
    print("=" * 80)
    print("STRUCTURED LOGGING DEMONSTRATION")
    print("=" * 80)
    print()
    
    # Scenario 1: Basic logging without context
    print("1. Basic logging without context:")
    print("-" * 40)
    logger.info("Application started")
    print()
    
    # Scenario 2: Logging with context
    print("2. Logging with request context:")
    print("-" * 40)
    set_logging_context(
        request_id="req-demo-123",
        user_id=42,
        username="john.doe",
        client_id=100
    )
    logger.info("Processing user request")
    clear_logging_context()
    print()
    
    # Scenario 3: Logging with additional fields
    print("3. Logging with additional context fields:")
    print("-" * 40)
    set_logging_context(request_id="req-demo-456", user_id=99)
    log_with_context(
        logger,
        logging.INFO,
        "Data export completed",
        operation="export",
        format="excel",
        record_count=250,
        file_size_mb=3.2
    )
    clear_logging_context()
    print()
    
    # Scenario 4: Performance timing with context manager
    print("4. Performance timing with context manager:")
    print("-" * 40)
    set_logging_context(request_id="req-demo-789", client_id=50)
    with PerformanceTimer(logger, "data_processing", record_count=1000):
        time.sleep(0.1)  # Simulate work
    clear_logging_context()
    print()
    
    # Scenario 5: Performance timing with decorator
    print("5. Performance timing with decorator:")
    print("-" * 40)
    
    @log_performance(logger, "calculate_statistics")
    def calculate_stats(items):
        time.sleep(0.05)  # Simulate work
        return {"mean": 42.5, "count": len(items)}
    
    set_logging_context(request_id="req-demo-101")
    result = calculate_stats([1, 2, 3, 4, 5])
    clear_logging_context()
    print()
    
    # Scenario 6: Error logging with full context
    print("6. Error logging with exception:")
    print("-" * 40)
    set_logging_context(
        request_id="req-demo-error",
        user_id=55,
        client_id=75
    )
    try:
        raise ValueError("Simulated validation error")
    except ValueError as e:
        log_with_context(
            logger,
            logging.ERROR,
            "Data validation failed",
            exc_info=True,
            error_type=type(e).__name__,
            error_message=str(e),
            validation_field="date_range"
        )
    clear_logging_context()
    print()
    
    # Scenario 7: Celery task simulation
    print("7. Simulated Celery task execution:")
    print("-" * 40)
    set_logging_context(
        request_id="task-abc-123",
        client_id=25
    )
    
    log_with_context(
        logger,
        logging.INFO,
        "Celery task started",
        event="task_started",
        task_name="cleanse_dataset_task"
    )
    
    with PerformanceTimer(logger, "rule_processing", rule_count=10, item_count=500):
        time.sleep(0.15)  # Simulate work
    
    log_with_context(
        logger,
        logging.INFO,
        "Celery task completed",
        event="task_completed",
        status="success",
        items_processed=500,
        items_deleted=15
    )
    clear_logging_context()
    print()
    
    # Scenario 8: Multiple operations with same context
    print("8. Multiple operations in same request context:")
    print("-" * 40)
    set_logging_context(
        request_id="req-demo-multi",
        user_id=88,
        username="jane.smith",
        client_id=120
    )
    
    logger.info("Request received", extra={"method": "POST", "path": "/api/cleanse"})
    
    with PerformanceTimer(logger, "database_query"):
        time.sleep(0.05)
    
    with PerformanceTimer(logger, "rule_evaluation"):
        time.sleep(0.08)
    
    logger.info("Request completed", extra={"status_code": 200, "response_time_ms": 130})
    clear_logging_context()
    print()
    
    print("=" * 80)
    print("DEMONSTRATION COMPLETE")
    print("=" * 80)
    print()
    print("Notes:")
    print("- All logs above are in JSON format (check terminal output)")
    print("- Each log includes timestamp, level, module, function, and line number")
    print("- Request context (request_id, user_id, etc.) persists across operations")
    print("- Performance timings are automatically calculated and logged")
    print("- Errors include full exception details and context")
    print()
    print("These logs can be queried in Grafana/Loki using fields like:")
    print("  {request_id=\"req-demo-123\"}")
    print("  {user_id=\"42\"}")
    print("  {level=\"ERROR\"}")
    print("  {operation=\"export\"}")
    print("  {} | json | duration_ms > 100")
    print()


if __name__ == '__main__':
    main()
