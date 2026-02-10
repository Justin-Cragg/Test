# Review App

## Purpose

The **review** app manages the review workflow for cleansed data in the Corporate Job Cleanser application. It allows users to review, approve, or reject changes made by cleansing runs before they are committed to final state.

## Features

- **Review Queue**: List of items requiring review
- **Approval/Rejection**: Accept or reject cleansing changes
- **Bulk Operations**: Review multiple items at once
- **Review Notes**: Add comments to reviewed items
- **Status Tracking**: Track review progress and history
- **Filtering**: View items by review status, date, client, etc.
- **Change Visibility**: View before/after comparisons

## Review Workflow

1. **Cleansing Complete**: Items are cleansed and marked for review
2. **Review Queue**: Items appear in reviewer's queue
3. **Review Decision**: Reviewer approves, rejects, or requests changes
4. **Notes**: Reviewer can add comments explaining their decision
5. **Status Update**: Item review status updated
6. **Commit Ready**: Approved items can be committed by authorized users

## Review Statuses

- **pending**: Waiting for review (default after cleansing)
- **approved**: Reviewer approved the changes
- **rejected**: Reviewer rejected the changes
- **needs_changes**: Reviewer requests modifications

## Key Components

### Models (`models.py`)

Currently no dedicated review models - review functionality is built into Job/ConciergeItem models via:
- `review_status` field
- `reviewed_by` foreign key
- `reviewed_at` timestamp
- `review_notes` text field

### Serializers (`serializers.py`)

REST API serializers for:
- Review status updates
- Bulk review operations
- Review history

### Views (`views.py`)

API endpoints for:
- Fetching review queue
- Approving/rejecting items
- Bulk review operations
- Review statistics

### Admin (`admin.py`)

Django admin interface for review management.

## API Endpoints

- `GET /api/review/queue/`: Get items pending review
- `POST /api/review/approve/{id}/`: Approve an item
- `POST /api/review/reject/{id}/`: Reject an item
- `POST /api/review/bulk-approve/`: Approve multiple items
- `POST /api/review/bulk-reject/`: Reject multiple items
- `GET /api/review/stats/`: Get review statistics

## Review Queue Filtering

Filter review queue by:
- **Client**: Specific corporate client
- **Cleanse Run**: Items from a specific run
- **Date Range**: Items cleansed within a date range
- **Review Status**: Pending, approved, rejected
- **Cleansing Action**: Filter by action type (update, delete, etc.)
- **Assigned Reviewer**: Items assigned to specific reviewer

## Bulk Review Operations

Reviewers can:
- Select multiple items
- Approve all selected items at once
- Reject all selected items at once
- Add bulk notes (same note to all items)

Example payload:
```json
{
  "item_ids": [1, 2, 3, 4, 5],
  "status": "approved",
  "notes": "All changes look good"
}
```

## Review Statistics

Track review progress:
- Total items pending review
- Total items approved
- Total items rejected
- Average review time
- Review completion rate
- Items per reviewer

## Integration Points

- **jobs**: Jobs/ConciergeItems have review fields
- **cleanser**: Cleansing sets items to 'pending' review status
- **approvals**: Locked periods prevent review changes
- **users**: Track which user reviewed each item
- **analytics**: Review metrics for reporting

## Permissions

Review actions require:
- Authenticated user
- Access to the client's data
- Appropriate review permissions

Commit actions require:
- Higher level permissions (admin or authorized users)
- All items in scope must be reviewed and approved

## Change Visibility

When reviewing, users can see:
- **Original Values**: Data before cleansing
- **New Values**: Data after cleansing
- **Action Taken**: What the rule did (update/delete/highlight)
- **Rule Applied**: Which rule made the change
- **Rule Type**: Standard or AI rule

This is achieved through:
- `original_*` fields preserve pre-cleanse values
- `cleansing_action_details` JSON contains change details
- Serializers include both original and current values

## Usage Examples

### Approve an Item

```python
from jobs.models import Job

job = Job.objects.get(id=123)
job.review_status = 'approved'
job.reviewed_by = request.user
job.reviewed_at = timezone.now()
job.review_notes = "Changes are correct"
job.save()
```

### Get Review Queue

```python
from jobs.models import Job

pending_jobs = Job.objects.filter(
    client=client,
    review_status='pending',
    is_committed=False
).order_by('-last_cleansed')
```

### Bulk Approve

```python
from jobs.models import Job
from django.utils import timezone

Job.objects.filter(
    id__in=[1, 2, 3, 4, 5]
).update(
    review_status='approved',
    reviewed_by=user,
    reviewed_at=timezone.now(),
    review_notes='Bulk approved'
)
```

## Best Practices

1. **Review Promptly**: Review items soon after cleansing
2. **Add Notes**: Explain approval/rejection reasons
3. **Check Originals**: Compare with original values
4. **Bulk Carefully**: Use bulk operations for similar items only
5. **Reject Clearly**: Provide clear feedback when rejecting

## Testing

Tests are located in `review/tests/`. Run with:

```bash
pytest review/tests/
```

## Security Considerations

- Only authorized users can review
- Review actions are audited (who, when, why)
- Committed items cannot be re-reviewed
- Locked periods prevent review modifications
- Client-based access control enforced
