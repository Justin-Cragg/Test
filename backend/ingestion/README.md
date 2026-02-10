# Ingestion App

## Purpose

The **ingestion** app handles data import from Snowflake into the Corporate Job Cleanser database. It manages automated pipelines for both Jobs (CRM v1) and Concierge Items (CRM v2), with support for incremental ingestion using watermarks.

## Features

- **Snowflake Integration**: Direct connection to Snowflake data warehouse
- **Dual Data Sources**: Support for Jobs and Concierge Item datasets
- **Incremental Ingestion**: Watermark-based tracking to avoid re-importing data
- **Scheduled Automation**: Runs every 12 hours via Celery Beat
- **Manual Triggering**: Ad-hoc import capabilities
- **Backfill Support**: Import historical data with custom date ranges
- **Field Mapping**: Flexible mapping from Snowflake columns to Django models
- **Validation**: Data validation before import
- **Error Tracking**: Per-record error logging with reasons
- **Client Association**: Automatic client tagging from Snowflake data

## Key Models

### `IngestionRun`

Tracks each ingestion pipeline execution.

**Fields:**
- `id`: UUID for unique identification
- `source`: Dataset being ingested (jobs/concierge)
- `trigger`: What initiated the run (schedule/manual/backfill)
- `status`: Current state (running/success/partial/failed/skipped)
- `started_at`, `ended_at`: Timing information
- `watermark_start`, `watermark_end`: Incremental range processed
- `total`, `inserted`, `updated`, `skipped`, `errors_count`: Metrics
- `client_scope`: Optional filter to specific client
- `error_summary`: Top error reasons with counts
- `celery_task_id`: Celery task reference

**Properties:**
- `duration_seconds`: Calculate run duration

### `IngestionRunLog`

Per-record log for detailed ingestion tracking.

**Fields:**
- `run`: Reference to `IngestionRun`
- `client`: Which client the record belongs to
- `record_key`: Natural key identifier (e.g., job_id)
- `action`: What happened (insert/skip/update/error)
- `reason`: Explanation for skips or errors
- `raw_data`: Optional raw record for debugging

### `IngestionWatermark`

Stores last successful ingestion point for each source.

**Fields:**
- `source`: Dataset (jobs/concierge)
- `last_watermark`: Last successful timestamp
- `last_run`: Reference to the run that set this watermark

## Key Components

### Models (`models.py`)

Defines `IngestionRun`, `IngestionRunLog`, and `IngestionWatermark` for tracking.

### Snowflake Client (`snowflake_client.py`)

Manages Snowflake connections and query execution:
- Connection pooling
- Query execution with parameterization
- Error handling and retries
- Result set pagination

### Field Mappings (`field_mappings.py`)

Defines mappings from Snowflake columns to Django model fields:
- Jobs field mapping
- Concierge Items field mapping
- Data type conversions
- Default value handling

### Services (`services.py`)

Core ingestion logic:
- Fetch data from Snowflake
- Validate records
- Create/update Django models
- Track statistics and errors
- Update watermarks

### Tasks (`tasks.py`)

Celery tasks for async processing:
- `ingest_jobs_task`: Import Jobs data
- `ingest_concierge_task`: Import Concierge Items data
- `scheduled_ingestion_task`: Scheduled runner (every 12 hours)

### Validators (`validators.py`)

Data validation functions:
- Required field checks
- Data type validation
- Format validation
- Client resolution

### Sinks (`sinks/`)

Data sink implementations for persisting to database:
- Job sink
- Concierge Item sink
- Bulk operations for performance

### Serializers (`serializers.py`)

REST API serializers for ingestion run data.

### Views (`views.py`)

API endpoints for ingestion management.

## Ingestion Workflow

### Scheduled Ingestion (Every 12 hours)

1. **Check Watermark**: Get last successful timestamp
2. **Query Snowflake**: Fetch records updated since watermark
3. **Validate & Transform**: Apply field mappings and validation
4. **Resolve Clients**: Match records to CorporateClient
5. **Persist**: Insert/update records in database
6. **Update Watermark**: Store new timestamp on success
7. **Log Results**: Record statistics and per-record actions

### Manual Ingestion

Same as scheduled, but:
- Triggered by user action
- Can specify custom date ranges
- Can filter to specific clients
- Can force re-import (update mode)

### Backfill

- User specifies historical date range
- Fetches all data in range regardless of watermark
- Useful for initial import or fixing gaps

## Configuration

**Required Environment Variables:**
```bash
SNOWFLAKE_ACCOUNT=your_account
SNOWFLAKE_USER=your_user
SNOWFLAKE_PASSWORD=your_password
SNOWFLAKE_WAREHOUSE=your_warehouse
SNOWFLAKE_DATABASE=your_database
SNOWFLAKE_SCHEMA=your_schema
SNOWFLAKE_JOBS_TABLE=jobs_table_name
SNOWFLAKE_CONCIERGE_TABLE=concierge_table_name
```

## Field Mapping Example

```python
# Example from field_mappings.py
JOBS_FIELD_MAPPING = {
    'JOB_ID': 'job_id',
    'MEMBER_SCHEME_ID': 'member_scheme_id',
    'JOB_SUBJECT': 'job_subject',
    # ... more mappings
}
```

## Celery Schedule

In `config/settings.py`:
```python
CELERY_BEAT_SCHEDULE = {
    'ingest-data-every-12-hours': {
        'task': 'ingestion.tasks.scheduled_ingestion_task',
        'schedule': crontab(hour='*/12', minute=0),
    },
}
```

## API Endpoints

- `GET /api/ingestion/runs/`: List ingestion runs
- `POST /api/ingestion/runs/manual/`: Trigger manual ingestion
- `GET /api/ingestion/runs/{id}/`: Get run details
- `GET /api/ingestion/runs/{id}/logs/`: Get per-record logs
- `GET /api/ingestion/watermarks/`: View current watermarks

## Error Handling

### Common Errors

1. **Missing Client**: Record doesn't match any CorporateClient
   - Logged as 'error' with reason
   - Raw data stored for investigation

2. **Duplicate Key**: Record with same job_id already exists
   - Logged as 'skip' (in scheduled mode)
   - Updated (in manual mode with update flag)

3. **Validation Failure**: Required fields missing or invalid format
   - Logged as 'error' with validation details

4. **Snowflake Connection**: Network or auth issues
   - Entire run marked as 'failed'
   - Retry automatically on next schedule

## Integration Points

- **clients**: Resolves records to `CorporateClient` instances
- **jobs**: Creates/updates `Job` and `ConciergeItem` records
- **cleanser**: Ingestion triggers scheduled cleansing (optional)
- **analytics**: Provides ingestion metrics for dashboard

## Monitoring

Track ingestion health via:
- **IngestionRun status**: Check for failed runs
- **Error summary**: Review common error patterns
- **Watermark progression**: Ensure watermark is advancing
- **Record counts**: Monitor inserted vs skipped ratios

## Performance Considerations

- Batch inserts/updates for performance
- Connection pooling for Snowflake
- Incremental watermarks minimize data transfer
- Indexes on run, client, and action for fast queries

## Testing

Tests are located in `ingestion/tests/`. Run with:

```bash
pytest ingestion/tests/
```

**Key Test Areas:**
- Snowflake client connectivity
- Field mapping transformations
- Validation logic
- Client resolution
- Watermark updates
- Error handling

## Security Considerations

- Snowflake credentials stored in environment variables
- Connection uses SSL/TLS
- Query parameterization prevents SQL injection
- Client-based access control on imported data
- Raw data in logs limited to errors for debugging
