# Rules App

## Purpose

The **rules** app provides the rule engine for the Corporate Job Cleanser application. It defines the structure and logic for both standard (condition-based) and AI-powered rules that transform and cleanse job data.

## Features

- **Dual Rule Types**: Standard condition-based rules and AI-powered rules
- **Rule Groups**: Organize rules into reusable collections
- **Global Rules**: Share rule groups across clients
- **Rule Sharing**: Share rule groups between clients with invitations
- **Scheduled Cleansing**: Automate rule application on a schedule
- **Flexible Conditions**: Recursive AND/OR logic for complex matching
- **Multiple Actions**: Update, delete, split, highlight operations
- **Ordering**: Control rule execution order within groups
- **Rule Templates**: Reusable rule patterns

## Key Models

### `RuleGroup`

Collection of related rules.

**Fields:**
- `client`: Reference to `CorporateClient` (owner)
- `created_by`: User who created the group
- `name`: Human-readable group name
- `description`: Purpose and details
- `is_active`: Whether the group is enabled
- `is_global`: Whether available to all clients
- `created_at`, `updated_at`: Audit timestamps

**Related Objects:**
- `rules`: All rules in this group
- `shared_to`: Clients this group is shared with

### `Rule`

Individual rule definition.

**Fields:**
- `client`: Reference to `CorporateClient`
- `group`: Reference to `RuleGroup` (optional)
- `name`: Human-readable rule name
- `description`: Purpose and details
- `rule_type`: 'STANDARD' or 'AI'
- `conditions`: JSON structure for standard rules
- `ai_prompt`: Prompt template for AI rules
- `action`: JSON structure defining what to do when rule matches
- `order`: Execution order (lower runs first)
- `is_active`: Whether the rule is enabled
- `created_at`, `updated_at`: Audit timestamps

### `RuleGroupShareInvite`

Manages sharing of rule groups between clients.

**Fields:**
- `from_client`: Client sharing the rule group
- `to_client`: Client receiving the share
- `rule_group`: The group being shared
- `status`: Invitation status (pending/accepted/rejected)
- `invited_by`: User who sent the invitation
- `responded_by`: User who responded
- `message`: Optional message with invitation

### `GlobalRuleRequest`

Manages requests to make rule groups global.

**Fields:**
- `rule_group`: The group to make global
- `requested_by`: User requesting global status
- `reviewed_by`: Admin who reviewed the request
- `status`: Request status (pending/approved/rejected)
- `review_notes`: Admin feedback

### `ScheduledCleanse`

Defines automated cleansing schedules.

**Fields:**
- `client`: Client this schedule belongs to
- `name`: Schedule name
- `dataset_type`: Which data to cleanse (job/concierge)
- `is_active`: Whether schedule is enabled
- `cron_expression`: When to run (cron format)
- `rule_groups`: Which rule groups to apply
- `schemes`: Optional scheme filter
- `trigger_source`: How it's triggered

## Rule Types

### Standard Rules

Use JSON conditions with operators:

**Operators:**
- `equals`: Exact match
- `not_equals`: Not equal
- `contains`: Substring match
- `not_contains`: Does not contain
- `starts_with`: Prefix match
- `ends_with`: Suffix match
- `in`: Value in list
- `not_in`: Value not in list
- `is_empty`: Field is empty/null
- `is_not_empty`: Field has value
- `greater_than`: Numeric comparison
- `less_than`: Numeric comparison

**Logical Operators:**
- `AND`: All conditions must match
- `OR`: At least one condition must match

**Example:**
```json
{
  "operator": "AND",
  "conditions": [
    {"field": "job_status", "operator": "equals", "value": "Closed"},
    {
      "operator": "OR",
      "conditions": [
        {"field": "job_type", "operator": "equals", "value": "Admin"},
        {"field": "job_is_admin", "operator": "equals", "value": "Yes"}
      ]
    }
  ]
}
```

### AI Rules

Use natural language prompts with Azure OpenAI:

**Prompt Template Variables:**
- `{field_name}`: Replaced with actual field value
- Job context automatically included

**Example:**
```
Review this job:
Title: {job_subject}
Department: {job_dept}
Type: {job_type}

If this appears to be an administrative/overhead job, recommend deletion.
If it's a legitimate client-facing job, recommend keeping it.
```

**Response Format:**
AI must respond with one of:
- `DELETE`: Remove the item
- `UPDATE: field=value`: Modify a field
- `HIGHLIGHT: reason`: Flag for review
- `NONE`: No action needed

## Actions

### Delete
```json
{"type": "delete"}
```
Marks item for deletion.

### Update
```json
{
  "type": "update",
  "updates": {
    "job_type": "Consulting",
    "job_dept": "Advisory"
  }
}
```
Modifies field values.

### Highlight
```json
{
  "type": "highlight",
  "reason": "Requires manual review",
  "color": "yellow"
}
```
Flags item for human review.

### Split
```json
{
  "type": "split",
  "count": 2,
  "distribute_field": "job_est_booking_value"
}
```
Creates multiple items from one.

## Key Components

### Models (`data/models.py`)

Core rule and rule group definitions.

### Sharing Models (`data/sharing_models.py`)

Rule group sharing and global request models.

### Scheduled Models (`data/scheduled_cleanse_models.py`)

Scheduled cleansing configuration models.

### Domain Layer (`domain/`)

Business logic for:
- Rule validation
- Condition evaluation
- Action application
- Rule matching

### Interface Layer (`interface/`)

API interfaces:
- Rule CRUD operations
- Rule group management
- Sharing workflows
- Scheduled cleanse management

### Admin (`admin.py`)

Django admin interface for rule management.

## Rule Evaluation Process

1. **Fetch Rules**: Get active rules from selected rule groups
2. **Order**: Sort by `order` field (ascending)
3. **Iterate**: Process each rule in order
4. **Condition Check**: Evaluate if rule matches item
5. **Action Application**: Apply rule's action if matched
6. **Tracking**: Record which rule was applied
7. **Early Exit**: Stop processing if rule matches (unless configured otherwise)

## Rule Group Management

### Creating a Group
```python
from rules.models import RuleGroup
from clients.models import CorporateClient

client = CorporateClient.objects.get(name="Acme Corp")
group = RuleGroup.objects.create(
    client=client,
    name="Admin Job Cleanup",
    description="Rules to identify and handle administrative jobs"
)
```

### Adding Rules to Group
```python
from rules.models import Rule

rule = Rule.objects.create(
    client=client,
    group=group,
    name="Delete admin jobs",
    rule_type='STANDARD',
    conditions={
        "field": "job_is_admin",
        "operator": "equals",
        "value": "Yes"
    },
    action={"type": "delete"},
    order=1
)
```

### Sharing a Group
```python
from rules.models import RuleGroupShareInvite

invite = RuleGroupShareInvite.objects.create(
    from_client=client,
    to_client=other_client,
    rule_group=group,
    invited_by=user,
    message="Thought you might find these rules useful"
)
```

## Scheduled Cleansing

Automate rule application:

```python
from rules.models import ScheduledCleanse

schedule = ScheduledCleanse.objects.create(
    client=client,
    name="Daily Admin Cleanup",
    dataset_type='job',
    cron_expression='0 2 * * *',  # 2 AM daily
    is_active=True
)
schedule.rule_groups.add(group)
```

## API Endpoints

### Rule Groups
- `GET /api/rules/groups/`: List rule groups
- `POST /api/rules/groups/`: Create rule group
- `GET /api/rules/groups/{id}/`: Get group details
- `PUT /api/rules/groups/{id}/`: Update group
- `DELETE /api/rules/groups/{id}/`: Delete group

### Rules
- `GET /api/rules/`: List rules
- `POST /api/rules/`: Create rule
- `GET /api/rules/{id}/`: Get rule details
- `PUT /api/rules/{id}/`: Update rule
- `DELETE /api/rules/{id}/`: Delete rule
- `POST /api/rules/{id}/test/`: Test rule against sample data

### Sharing
- `POST /api/rules/groups/{id}/share/`: Share group
- `GET /api/rules/shares/`: List pending shares
- `POST /api/rules/shares/{id}/accept/`: Accept share
- `POST /api/rules/shares/{id}/reject/`: Reject share

### Global Requests
- `POST /api/rules/groups/{id}/request-global/`: Request global status
- `GET /api/rules/global-requests/`: List requests (admin)
- `POST /api/rules/global-requests/{id}/approve/`: Approve request
- `POST /api/rules/global-requests/{id}/reject/`: Reject request

## Integration Points

- **cleanser**: Uses rules to cleanse data
- **clients**: Rules scoped to clients
- **jobs**: Rules operate on Job/ConciergeItem data
- **users**: Track rule creators and editors
- **analytics**: Rule effectiveness statistics

## Testing

Tests are located in `rules/tests/`. Run with:

```bash
pytest rules/tests/
```

**Key Test Files:**
- `test_comprehensive_rules.py`: Rule evaluation logic
- `test_sharing.py`: Rule group sharing
- `test_scheduled.py`: Scheduled cleansing

## Best Practices

1. **Order Matters**: Set rule order thoughtfully
2. **Test Rules**: Use test endpoint before production use
3. **Document Rules**: Write clear descriptions
4. **Group Logically**: Related rules in same group
5. **AI Prompts**: Be specific and clear
6. **Deactivate, Don't Delete**: Use is_active instead of deletion

## Security Considerations

- Rules only access client's own data
- AI prompts sanitized to prevent injection
- Sharing requires explicit acceptance
- Global rules reviewed by admins
- Rule execution audited and tracked
