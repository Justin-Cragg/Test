# Approvals App

## Purpose

The **approvals** app manages approval periods and data locking for the Corporate Job Cleanser. It ensures that once data has been finalized and submitted, it cannot be modified, maintaining data integrity for billing cycles.

## Features

- **Period Locking**: Lock specific date ranges to prevent further modifications
- **Multi-stage Workflow**: Support for open → locked → submitted → approved states
- **Dataset Scoping**: Lock Job, Concierge, or both dataset types
- **Submission Tracking**: Track data snapshots at submission time
- **Audit Trail**: Complete history of locks, submissions, and approvals

## Key Models

### `ApprovalPeriod`

Represents a locked billing period for a client.

**Fields:**
- `client`: Reference to `CorporateClient`
- `dataset_type`: Which dataset to lock (job/concierge/all)
- `start_date`, `end_date`: Date range for the period
- `status`: Current state (open/locked/submitted/approved)
- `locked_by`, `locked_at`, `lock_reason`: Lock audit information
- `submitted_by`, `submitted_at`, `submission_notes`: Submission tracking
- `approved_by`, `approved_at`, `approval_notes`: Approval tracking

**Key Properties:**
- `is_locked`: Check if period is locked
- `can_be_modified`: Check if data can still be changed

### `ApprovalSubmission`

Captures a snapshot of data statistics at submission time.

**Fields:**
- `approval_period`: Reference to the period
- `total_items`, `cleansed_items`, `deleted_items`: Item counts
- `committed_items`, `uncommitted_items`: Commit status counts
- `stats_by_rule_type`: Breakdown by rule type (standard/AI)
- `stats_by_action`: Breakdown by action (update/delete/highlight/split)
- `export_file_path`: Reference to exported data file

## Key Components

### Models (`models.py`)

Defines `ApprovalPeriod` and `ApprovalSubmission` models with comprehensive status tracking.

### Serializers (`serializers.py`)

REST API serializers for approval period management.

### Views (`views.py`)

API endpoints for:
- Creating and managing approval periods
- Locking/unlocking periods
- Submitting and approving data
- Retrieving submission history

### Utils (`utils.py`)

Helper functions for:
- Checking if date ranges overlap with locked periods
- Validating cleanse run permissions
- Calculating submission statistics

## Workflow

1. **Open Period**: Data can be cleansed and modified freely
2. **Lock Period**: Prevent new cleansing runs and modifications (user action)
3. **Submit**: Create submission snapshot with statistics (user action)
4. **Approve**: Mark data as client-approved (user action)

## Integration Points

- **cleanser**: Validates that cleanse runs don't overlap with locked periods
- **jobs**: Enforces read-only access for items in locked periods
- **review**: Allows review but prevents edits in locked periods
- **clients**: Scoped to individual corporate clients

## API Endpoints

- `GET /api/approvals/periods/`: List approval periods
- `POST /api/approvals/periods/`: Create new period
- `PUT /api/approvals/periods/{id}/lock/`: Lock a period
- `PUT /api/approvals/periods/{id}/submit/`: Submit data
- `PUT /api/approvals/periods/{id}/approve/`: Approve data
- `GET /api/approvals/periods/{id}/submissions/`: Get submission history

## Testing

Tests are located in `approvals/tests/`. Run with:

```bash
pytest approvals/tests/
```

## Security Considerations

- Only authenticated users can manage approval periods
- Locking requires appropriate permissions
- Submission creates immutable snapshots
- Audit trail tracks all state changes
