# Cleanser App

## Purpose

The **cleanser** app is the core engine of the Corporate Job Cleanser application. It orchestrates the application of rules to Job and ConciergeItem data, tracks cleansing runs, and manages the cleansing workflow.

## Features

- **Rule Application**: Execute rules against job/concierge data
- **Period-based Processing**: Cleanse data by date ranges
- **Multiple Modes**: Replace (restart) or Continue (resume) cleansing
- **Async Processing**: Celery tasks for long-running cleanse operations
- **Commit Protection**: Prevent re-cleansing of committed data
- **Change Tracking**: Detailed statistics on what changed
- **Export Functionality**: Export cleansed data to Excel/CSV
- **AI Integration**: Support for AI-powered rules via Azure OpenAI

## Key Models

### `CleanseRun`

Tracks individual cleansing runs with their configuration and results.

**Fields:**
- `client`: Reference to `CorporateClient`
- `dataset_type`: Which dataset to cleanse (job/concierge)
- `start_date`, `end_date`: Date range to process
- `mode`: Processing mode (replace/continue)
- `status`: Current state (pending/running/completed/failed)
- `task_id`: Celery task identifier
- `trigger_source`: What initiated the run (manual/scheduled)
- `rule_groups_applied`: Which rule groups were used
- `schemes_applied`: Which schemes were filtered (empty = all)
- `stats`: Statistics from the run (processed, changes, deleted, etc.)
- `is_committed`: Whether data is finalized
- `committed_by`, `committed_at`: Commit audit information

## Key Components

### Models (`models.py`)

Defines the `CleanseRun` model for tracking cleansing operations.

### Services (`services.py`)

Core business logic for:
- Executing cleanse runs
- Applying rules to individual items
- Calculating statistics
- Managing cleanse run lifecycle

### Tasks (`tasks.py`)

Celery tasks for:
- `perform_cleanse_task`: Async cleansing execution
- Progress tracking and status updates

### AI Service (`ai_service.py`)

Azure OpenAI integration for AI-powered rules:
- Prompt construction
- API communication
- Response parsing
- Error handling and retries

### Export Service (`export_service.py`)

Data export functionality:
- Excel export with formatting
- CSV export
- Filtered exports by cleanse run
- Summary statistics

### Utils (`utils.py`)

Helper functions for:
- Date range validation
- Item filtering
- Status calculations

### Serializers (`serializers.py`)

REST API serializers for cleanse run management.

### Views (`views.py`)

API endpoints for cleansing operations.

## Cleansing Workflow

1. **Create Run**: User initiates cleanse for a date range and dataset type
2. **Validation**: Check for overlapping locked periods
3. **Task Queued**: Celery task created with status 'pending'
4. **Processing**: Task processes items, applies rules, tracks changes
5. **Completion**: Task updates status to 'completed' with statistics
6. **Review**: Users review changes before committing
7. **Commit**: User commits changes, marking them as final

## Processing Modes

### Replace Mode
- Deletes all previous cleansing data for the period
- Starts fresh with original data
- Default mode for new cleansing runs

### Continue Mode
- Preserves previous changes
- Applies new/updated rules only
- Useful for incremental rule additions

## Integration Points

- **rules**: Fetches and applies rule groups to data
- **jobs**: Processes `Job` and `ConciergeItem` records
- **clients**: Scoped to client and optionally filtered by schemes
- **approvals**: Respects locked periods
- **review**: Provides data for review workflow
- **analytics**: Source data for analytics and reporting

## API Endpoints

- `GET /api/cleanser/runs/`: List cleanse runs
- `POST /api/cleanser/runs/`: Create new cleanse run
- `GET /api/cleanser/runs/{id}/`: Get run details
- `POST /api/cleanser/runs/{id}/commit/`: Commit cleanse run
- `GET /api/cleanser/runs/{id}/stats/`: Get run statistics
- `GET /api/cleanser/export/`: Export cleansed data

## Celery Tasks

### `perform_cleanse_task`

Main cleansing task that:
1. Fetches items in the date range
2. Filters by client and schemes
3. Applies rule groups in order
4. Tracks all changes
5. Updates run statistics
6. Sets final status

## AI Rule Processing

AI rules use Azure OpenAI to make intelligent cleansing decisions:

1. **Prompt Generation**: Constructs prompt with item data and rule instructions
2. **API Call**: Sends request to Azure OpenAI (gpt-4o model)
3. **Response Parsing**: Extracts recommended action from AI response
4. **Action Application**: Applies the recommended action to the item
5. **Error Handling**: Retries on failures, falls back gracefully

**Required Environment Variables:**
- `AZURE_OPENAI_API_KEY`
- `AZURE_OPENAI_ENDPOINT`
- `AZURE_OPENAI_DEPLOYMENT_NAME`
- `AZURE_OPENAI_API_VERSION`

## Testing

Tests are located in `cleanser/tests/`. Run with:

```bash
pytest cleanser/tests/
```

**Key Test Files:**
- `test_full_workflow.py`: End-to-end cleansing workflows
- `test_ai_service.py`: AI integration tests
- `test_services.py`: Core business logic tests

## Performance Considerations

- Cleansing runs are async via Celery to avoid blocking
- Large datasets are processed in batches
- Database queries are optimized with select_related/prefetch_related
- AI API calls have timeout and retry logic

## Security Considerations

- All cleanse runs require authentication
- Client-scoped access ensures data isolation
- Committed data cannot be modified
- Locked periods are enforced
- AI prompts sanitize user input to prevent injection
