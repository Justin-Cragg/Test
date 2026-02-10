# Jobs App

## Purpose

The **jobs** app defines the core data models for job-related information in the Corporate Job Cleanser application. It manages both Jobs (CRM v1) and Concierge Items (CRM v2) data structures.

## Features

- **Dual Data Models**: Support for legacy Jobs and modern Concierge Items
- **Client Association**: All data scoped to corporate clients
- **Scheme Linkage**: Connect jobs to organizational schemes
- **Extensive Metadata**: Capture comprehensive job and member information
- **Cleansing Support**: Fields for tracking cleansing actions and history
- **Original Data Preservation**: Keep original values for audit purposes

## Key Models

### `Job`

Represents job data from CRM v1.

**Mandatory Fields:**
- `client`: Reference to `CorporateClient`
- `job_id`: Unique job identifier

**Key Organizational Fields:**
- `member_scheme_id`: Scheme identifier
- `member_scheme_name`: Scheme name
- `member_scheme_group`: Scheme grouping

**Job Details:**
- `job_brief_date`, `job_close_date`: Timing information
- `job_status`: Current job status
- `job_subject`: Job description/title
- `job_type`, `job_dept`, `job_group`: Classification
- `job_location_country`, `job_location_city`: Location data

**Vendor Information:**
- `job_vendor_name`, `job_vendor_id`: Vendor details
- `vendor_type`: Type of vendor
- `job_est_booking_value`: Estimated value
- `job_booking_reference_no`: Booking reference

**Member/Employee Information:**
- `member_id`, `member_name`, `member_email`: Member identity
- `member_gender`, `member_language`: Demographics
- `member_country_of_residence`: Location
- `member_primary_id`, `member_reference_1`, `member_reference_2`: References

**Cleansing Tracking:**
- `cleanse_run`: Reference to the `CleanseRun` that last modified this record
- `last_cleansed`: Timestamp of last cleansing
- `cleansing_action`: What action was taken (update/delete/split/highlight)
- `cleansing_action_details`: JSON details of the action
- `applied_rule_id`, `applied_rule_name`: Which rule was applied
- `rule_type`: Type of rule (standard/AI)
- `original_*`: Original field values before cleansing

**Review and Commit:**
- `review_status`: Review state (pending/approved/rejected)
- `reviewed_by`, `reviewed_at`: Review audit
- `review_notes`: Reviewer comments
- `is_committed`: Whether changes are finalized

### `ConciergeItem`

Represents concierge item data from CRM v2 (newer system).

**Structure:**
Similar to Job model but with CRM v2 specific fields:
- `concierge_id`: Unique identifier
- CRM v2 specific status and workflow fields
- Similar member, vendor, and scheme associations
- Same cleansing tracking mechanism

**Key Differences from Job:**
- Different source system (CRM v2 vs CRM v1)
- Some additional workflow fields
- Separate table for data isolation

## Key Components

### Models (`models.py`)

Defines `Job` and `ConciergeItem` models with all fields and relationships.

**Key Features:**
- Extensive field coverage (50+ fields per model)
- JSONField for flexible cleansing details
- Proper indexing for performance
- Audit fields (created_at, updated_at)

### Services (`services.py`)

Business logic for:
- Creating and updating jobs/items
- Applying cleansing actions
- Preserving original data
- Handling split operations (one item becomes multiple)
- Filtering and querying

### Views (`views.py`)

API endpoints for:
- CRUD operations on jobs and concierge items
- Filtering by client, scheme, date range
- Bulk operations
- Review status updates

### Admin (`admin.py`)

Django admin interface for job management with:
- List display customization
- Search and filter capabilities
- Inline editing

### Management Commands (`management/commands/`)

CLI commands for:
- Bulk data import
- Data cleanup
- Maintenance operations

## Data Model Relationships

```
CorporateClient (1) ───< (N) Job
                    └───< (N) ConciergeItem

Scheme (1) ───< (N) Job (via member_scheme_id)
           └───< (N) ConciergeItem

CleanseRun (1) ───< (N) Job (last cleansing)
               └───< (N) ConciergeItem
```

## Cleansing Actions

The models support various cleansing actions:

### Update
- Modify field values based on rules
- Original values preserved in `original_*` fields
- Details stored in `cleansing_action_details` JSON

### Delete
- Mark for deletion (soft delete via cleansing_action)
- Original data retained for audit
- Can be reviewed before final removal

### Highlight
- Flag for manual review
- No data modification
- Highlight reason in action details

### Split
- One job/item becomes multiple
- Creates new records
- Maintains parent-child relationship tracking

## Original Data Preservation

For audit and rollback purposes, original values are preserved:
- `original_job_subject`
- `original_job_type`
- `original_job_dept`
- ... and more

This enables:
- Viewing change history
- Reverting changes if needed
- Compliance and audit trails

## API Endpoints

### Jobs
- `GET /api/jobs/`: List jobs
- `POST /api/jobs/`: Create job
- `GET /api/jobs/{id}/`: Get job details
- `PUT /api/jobs/{id}/`: Update job
- `DELETE /api/jobs/{id}/`: Delete job
- `GET /api/jobs/by-client/{client_id}/`: Filter by client
- `GET /api/jobs/by-scheme/{scheme_id}/`: Filter by scheme

### Concierge Items
- Similar endpoint structure with `/api/concierge/` base

## Filtering Capabilities

Filter jobs/items by:
- **Client**: All jobs for a corporate client
- **Scheme**: Jobs associated with specific schemes
- **Date Range**: Jobs between start and end dates
- **Review Status**: Pending, approved, rejected
- **Cleanse Status**: Committed vs uncommitted
- **Cleansing Action**: Updated, deleted, highlighted, split

## Usage Examples

### Creating a Job

```python
from jobs.models import Job
from clients.models import CorporateClient

client = CorporateClient.objects.get(name="Acme Corp")

job = Job.objects.create(
    client=client,
    job_id="J12345",
    job_subject="Software Development",
    member_scheme_id="UK001",
    # ... other fields
)
```

### Querying Jobs

```python
# All jobs for a client
jobs = Job.objects.filter(client=client)

# Uncommitted jobs for review
uncommitted = Job.objects.filter(
    client=client,
    is_committed=False,
    review_status='pending'
)

# Jobs modified by a specific cleanse run
run_jobs = Job.objects.filter(cleanse_run=cleanse_run)
```

## Integration Points

- **clients**: Jobs belong to a client, reference schemes
- **cleanser**: Cleanse runs modify jobs and track changes
- **review**: Jobs can be reviewed before committing
- **approvals**: Jobs in locked periods are read-only
- **analytics**: Job data used for reporting
- **ingestion**: Jobs created from Snowflake imports

## Performance Considerations

- Database indexes on frequently queried fields:
  - `client_id`
  - `job_id` (unique)
  - `cleanse_run_id`
  - `is_committed`
  - `review_status`
- Use `select_related('client')` for efficient queries
- Bulk operations for mass updates

## Testing

Tests are located in `jobs/tests/`. Run with:

```bash
pytest jobs/tests/
```

## Security Considerations

- All queries filtered by user's accessible clients
- Committed data modifications require special permissions
- Locked period data is read-only
- Audit trail via original values and timestamps
