# Structured Logging Implementation - Summary

## Overview

This implementation adds production-grade structured logging to the Corporate Job Cleanser application. All logs are output in JSON format for easy integration with AWS, ARGOCD, Grafana, and Loki.

## Key Features Implemented

### 1. **JSON Structured Logging**
- All log entries are in JSON format for easy parsing and querying
- Includes standardized fields: timestamp, level, module, function, line number
- Compatible with log aggregation tools (Grafana Loki, CloudWatch, etc.)

### 2. **Request Tracking & Context Propagation**
- Unique `request_id` generated for every HTTP request
- User information (user_id, username) automatically captured
- Client context (client_id) included when available
- Context persists across all operations within a request

### 3. **Performance Monitoring**
- Execution time tracking for all major operations
- Built-in decorators (`@log_performance`) and context managers (`PerformanceTimer`)
- Duration logged in milliseconds for easy identification of slow operations
- Supports identifying performance bottlenecks

### 4. **Celery Task Logging**
- Automatic task tracking with unique task IDs
- Task start, completion, and failure logging via signals
- Context propagation within async task execution
- Performance timing for background jobs

### 5. **Request/Response Middleware**
- Automatic logging of all HTTP requests and responses
- Request/response timing
- Client IP address capture
- Exception logging with full context

## Files Added/Modified

### New Files
- `backend/config/logging_config.py` - Core logging utilities and formatters
- `backend/config/middleware.py` - Request logging middleware
- `backend/config/tests/test_logging.py` - Comprehensive test suite
- `LOGGING.md` - Detailed documentation and best practices
- `example_logging_demo.py` - Demonstration script

### Modified Files
- `backend/config/settings.py` - Updated logging configuration
- `backend/config/celery.py` - Added Celery task logging signals
- `backend/requirements.txt` - Added python-json-logger dependency
- `backend/cleanser/tasks.py` - Updated with structured logging
- `backend/cleanser/views.py` - Added performance timing and context
- `backend/rules/domain/services.py` - Added batch evaluation tracking
- `backend/ingestion/tasks.py` - Enhanced with structured logging
- `backend/jobs/views.py` - Added upload tracking and validation logging
- `backend/analytics/views.py` - Added request logging

## Configuration

### Environment Variables

```bash
# Enable JSON logging (default: True in production)
DJANGO_USE_JSON_LOGGING=True

# Set log level
DJANGO_LOG_LEVEL=INFO

# Optional: Enable file logging
DJANGO_LOG_TO_FILE=False
```

### Example JSON Log Output

```json
{
  "timestamp": "2024-01-31T21:35:42.123Z",
  "level": "INFO",
  "module": "cleanser.tasks",
  "function": "cleanse_dataset_task",
  "line": 48,
  "message": "Starting cleansing task",
  "request_id": "task-abc-123",
  "user_id": 42,
  "username": "john.doe",
  "client_id": 100,
  "dataset_type": "job",
  "rule_count": 5,
  "duration_ms": 1250.45
}
```

## Usage Examples

### Basic Structured Logging
```python
from config.logging_config import get_structured_logger, log_with_context

logger = get_structured_logger(__name__)

log_with_context(
    logger, logging.INFO, "Operation completed",
    operation="export",
    record_count=150,
    status="success"
)
```

### Performance Timing
```python
from config.logging_config import PerformanceTimer

with PerformanceTimer(logger, "data_processing", client_id=123):
    # Your expensive operation here
    process_data()
```

### Decorator for Functions
```python
from config.logging_config import log_performance

@log_performance(logger, "calculate_statistics")
def calculate_stats(data):
    return compute_results(data)
```

## Testing the Implementation

Run the demo script to see structured logging in action:
```bash
cd /home/runner/work/transformation-corporate-job-cleanser/transformation-corporate-job-cleanser
DJANGO_USE_JSON_LOGGING=True python example_logging_demo.py
```

Run the test suite:
```bash
cd backend
pytest config/tests/test_logging.py -v
```

## Grafana/Loki Query Examples

### Find all logs for a specific request
```
{request_id="req-abc-123"}
```

### Find errors for a specific user
```
{level="ERROR"} | json | user_id="42"
```

### Find slow operations (>1 second)
```
{} | json | duration_ms > 1000
```

### Find all cleansing operations
```
{module="cleanser"} | json
```

### Monitor task failures
```
{level="ERROR", event="task_failed"}
```

## Benefits

1. **Improved Troubleshooting**: Every request has a unique ID for end-to-end tracing
2. **Performance Visibility**: Easy identification of slow operations
3. **Better Monitoring**: Structured data enables sophisticated alerting
4. **User Activity Tracking**: All actions tied to specific users
5. **Context-Aware**: Logs include relevant business context (client_id, dataset_type, etc.)
6. **Production Ready**: JSON format integrates seamlessly with modern logging platforms

## Next Steps

1. Deploy to AWS environment
2. Configure Loki to ingest JSON logs
3. Create Grafana dashboards for:
   - Request performance over time
   - Error rates by module
   - User activity patterns
   - Slow operation alerts
4. Set up alerting rules for:
   - High error rates
   - Slow performance (>5s operations)
   - Task failures

## Documentation

For detailed usage instructions and best practices, see:
- **[LOGGING.md](LOGGING.md)** - Comprehensive logging documentation
- **[example_logging_demo.py](example_logging_demo.py)** - Working examples

## Backward Compatibility

The implementation is backward compatible:
- Existing logging calls continue to work
- JSON logging can be disabled via environment variable
- No breaking changes to existing functionality
