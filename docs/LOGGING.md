# Structured Logging Standards and Best Practices

## Overview

This application uses structured JSON logging for production-grade observability. Logs are designed to integrate with AWS, ARGOCD, and Grafana/Loki for comprehensive monitoring and troubleshooting.

## Key Features

### 1. Structured JSON Logging
- All logs are output in JSON format when `DJANGO_USE_JSON_LOGGING=True` (default in production)
- Each log entry includes standardized fields for easy querying and filtering
- Compatible with log aggregation tools like Grafana Loki

### 2. Request Tracking
- Every HTTP request receives a unique `request_id` for correlation
- Request IDs are propagated through all logs during request processing
- Celery tasks also receive unique task IDs for tracing async operations

### 3. Context Propagation
- User information (user_id, username) automatically included in logs
- Client context (client_id) included when available
- Module, function, and line number captured for all log entries

### 4. Performance Monitoring
- Execution time tracking for operations and functions
- Slow performance can be identified by filtering on `duration_ms`
- Built-in decorators and context managers for timing

## Configuration

### Environment Variables

```bash
# Enable/disable JSON logging (default: True in production)
DJANGO_USE_JSON_LOGGING=True

# Set log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
DJANGO_LOG_LEVEL=INFO

# Enable file logging in addition to console (default: False)
DJANGO_LOG_TO_FILE=False
```

### Log Output Format

All JSON logs include these standard fields:

```json
{
  "timestamp": "2024-01-31T21:35:42.123Z",
  "level": "INFO",
  "module": "cleanser.tasks",
  "function": "cleanse_dataset_task",
  "line": 48,
  "message": "Starting cleansing task",
  "request_id": "a1b2c3d4-e5f6-7890-1234-567890abcdef",
  "user_id": 123,
  "username": "john.doe",
  "client_id": 456,
  "dataset_type": "job",
  "rule_count": 5
}
```

## Usage Examples

### Basic Logging

```python
from config.logging_config import get_structured_logger

logger = get_structured_logger(__name__)

# Simple log message
logger.info("Operation started")

# Log with additional context
logger.info("Data processed", extra={
    'record_count': 150,
    'operation': 'import'
})
```

### Logging with Context

```python
from config.logging_config import log_with_context

# Add structured context to your log
log_with_context(
    logger, 
    logging.INFO, 
    "User action completed",
    action="export",
    record_count=150,
    file_format="excel"
)
```

### Performance Timing with Decorator

```python
from config.logging_config import log_performance, get_structured_logger

logger = get_structured_logger(__name__)

@log_performance(logger, "data_cleansing")
def cleanse_data(client_id, rule_ids):
    # Your code here
    pass
```

This automatically logs:
- Operation start (DEBUG level)
- Operation completion with duration (INFO level)
- Operation failure with duration and error details (ERROR level)

### Performance Timing with Context Manager

```python
from config.logging_config import PerformanceTimer, get_structured_logger

logger = get_structured_logger(__name__)

def process_batch(client_id, items):
    with PerformanceTimer(logger, "batch_processing", client_id=client_id, item_count=len(items)):
        # Your expensive operation here
        for item in items:
            process_item(item)
```

### Manual Context Setting (Advanced)

For non-HTTP contexts (like Celery tasks), you can manually set logging context:

```python
from config.logging_config import set_logging_context, clear_logging_context

# Set context at the start of operation
set_logging_context(
    request_id="task-123",
    user_id=user_id,
    username=username,
    client_id=client_id
)

try:
    # All logs here will include the context
    logger.info("Processing data")
finally:
    # Clear context when done
    clear_logging_context()
```

## Best Practices

### 1. Always Use Structured Logging

❌ **Don't do this:**
```python
logger.info(f"Processing {count} items for client {client_id}")
```

✅ **Do this:**
```python
log_with_context(
    logger, logging.INFO, "Processing items",
    item_count=count,
    client_id=client_id
)
```

### 2. Include Relevant Context

Always include relevant identifiers in your logs:
- `client_id` for operations involving clients
- `user_id` for user-initiated actions
- `rule_id`, `job_id`, `scheme_id` for domain objects
- `operation` for describing the action being performed

### 3. Use Appropriate Log Levels

- **DEBUG**: Detailed information for debugging (disabled in production)
- **INFO**: General informational messages about normal operation
- **WARNING**: Something unexpected but recoverable happened
- **ERROR**: An error occurred but the system can continue
- **CRITICAL**: A serious error that may prevent system operation

### 4. Performance Logging

For operations that could be slow, always use performance timing:
```python
with PerformanceTimer(logger, "database_query", query_type="complex_join"):
    results = execute_complex_query()
```

### 5. Error Logging

When catching exceptions, always include full context:
```python
try:
    process_data(client_id)
except Exception as e:
    log_with_context(
        logger, logging.ERROR, "Data processing failed",
        error_type=type(e).__name__,
        error_message=str(e),
        client_id=client_id,
        exc_info=True  # Include full traceback
    )
    raise
```

### 6. Sensitive Data

Never log sensitive information:
- Passwords or API keys
- Credit card numbers
- Personal identification numbers
- Raw authentication tokens

## Querying Logs in Grafana/Loki

### Find all logs for a specific request:
```
{request_id="a1b2c3d4-e5f6-7890-1234-567890abcdef"}
```

### Find errors for a specific user:
```
{level="ERROR"} | json | user_id="123"
```

### Find slow operations (> 1 second):
```
{} | json | duration_ms > 1000
```

### Find all cleansing operations for a client:
```
{module="cleanser"} | json | client_id="456"
```

### Monitor task failures:
```
{level="ERROR", event="task_failed"}
```

## Middleware Behavior

The `RequestLoggingMiddleware` automatically:
1. Generates or extracts request IDs from `X-Request-ID` header
2. Captures authenticated user information
3. Extracts client_id from request data when available
4. Logs request start and completion with timing
5. Logs exceptions with full context
6. Adds `X-Request-ID` header to all responses

## Celery Task Logging

Celery tasks automatically benefit from:
1. Unique task_id used as request_id
2. Task start/completion/failure logging via signals
3. Context propagation within task execution
4. Performance timing for task duration

## Testing

When writing tests, logging is automatically configured. To verify logging:

```python
import logging
from config.logging_config import get_structured_logger

def test_my_function(caplog):
    logger = get_structured_logger(__name__)
    
    with caplog.at_level(logging.INFO):
        my_function()
        
    assert "Expected log message" in caplog.text
```

## Migration Guide

For existing code using basic logging:

### Before:
```python
import logging
logger = logging.getLogger(__name__)
logger.info(f"Processing client {client_id}")
```

### After:
```python
from config.logging_config import get_structured_logger, log_with_context
logger = get_structured_logger(__name__)
log_with_context(logger, logging.INFO, "Processing client", client_id=client_id)
```

## Troubleshooting

### Issue: Logs not showing context
**Solution**: Ensure middleware is properly configured and request context is being set

### Issue: Performance timing not working
**Solution**: Use PerformanceTimer context manager or @log_performance decorator

### Issue: Can't find logs in Grafana
**Solution**: Ensure `DJANGO_USE_JSON_LOGGING=True` and verify Loki configuration

### Issue: Too many logs in production
**Solution**: Adjust `DJANGO_LOG_LEVEL` to `WARNING` or `ERROR` to reduce volume

## Support

For questions or issues with logging:
1. Check this documentation
2. Review examples in `config/logging_config.py`
3. Examine middleware in `config/middleware.py`
4. Check Celery signals in `config/celery.py`
