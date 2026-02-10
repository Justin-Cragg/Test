# Clients App

## Purpose

The **clients** app manages corporate clients and their organizational structures in the Corporate Job Cleanser application. It provides the foundation for multi-tenant data isolation and scheme-based organization.

## Features

- **Multi-tenant Architecture**: Separate data spaces for each corporate client
- **User Assignment**: Associate users with clients for access control
- **Scheme Management**: Organize data by schemes (organizational units, departments, etc.)
- **Hierarchical Grouping**: Support for scheme groupings and hierarchies
- **Data Isolation**: Ensure client data is completely separated

## Key Models

### `CorporateClient`

Represents a corporate client organization.

**Fields:**
- `name`: Unique client name (case-insensitive uniqueness enforced)
- `users`: Many-to-many relationship with users who can access this client
- `created_at`: Timestamp of creation
- `updated_at`: Timestamp of last update

**Validation:**
- Case-insensitive duplicate name prevention
- Clean method validates uniqueness before save

**Related Objects:**
- `schemes`: All schemes belonging to this client
- `jobs`: All jobs for this client
- `concierge_items`: All concierge items for this client
- `cleanse_runs`: All cleansing runs for this client
- `approval_periods`: All approval periods for this client

### `Scheme`

Represents an organizational scheme within a client (e.g., department, division, subsidiary).

**Fields:**
- `client`: Reference to `CorporateClient`
- `scheme_id`: Unique identifier for the scheme
- `name`: Human-readable scheme name
- `grouping`: Optional grouping/hierarchy level
- `created_at`: Timestamp of creation
- `updated_at`: Timestamp of last update

## Key Components

### Models (`models.py`)

Defines `CorporateClient` and `Scheme` models with validation.

### Serializers (`serializers.py`)

REST API serializers for:
- Client creation and updates
- Scheme management
- User assignment

### Views (`views.py`)

API endpoints for:
- CRUD operations on clients and schemes
- User-client association management
- Client-scoped data queries

### Admin (`admin.py`)

Django admin interface for client and scheme management.

## Data Model Relationships

```
CorporateClient (1) ───< (N) Scheme
       │
       ├───< (N) Job
       ├───< (N) ConciergeItem
       ├───< (N) CleanseRun
       ├───< (N) ApprovalPeriod
       └───< (N) RuleGroup (via ownership)
```

## Usage Examples

### Creating a Client

```python
from clients.models import CorporateClient

client = CorporateClient.objects.create(name="Acme Corporation")
client.users.add(user)  # Associate user with client
```

### Creating a Scheme

```python
from clients.models import Scheme

scheme = Scheme.objects.create(
    client=client,
    scheme_id="UK001",
    name="United Kingdom Operations",
    grouping="EMEA"
)
```

### Querying Client Data

```python
# Get all jobs for a client
jobs = client.jobs.all()

# Get all schemes in a grouping
schemes = client.schemes.filter(grouping="EMEA")
```

## API Endpoints

- `GET /api/clients/`: List all clients (user has access to)
- `POST /api/clients/`: Create new client
- `GET /api/clients/{id}/`: Get client details
- `PUT /api/clients/{id}/`: Update client
- `DELETE /api/clients/{id}/`: Delete client
- `GET /api/clients/{id}/schemes/`: List client schemes
- `POST /api/clients/{id}/schemes/`: Create scheme for client

## Access Control

Users can only access clients they are associated with:
- `user.corporate_clients.all()`: Get user's accessible clients
- Views filter queries by user's client associations
- Admin users can access all clients

## Integration Points

- **users**: Users are assigned to clients for access control
- **jobs**: Jobs belong to a client and optionally reference schemes
- **rules**: Rule groups can be client-specific or global
- **cleanser**: Cleanse runs are scoped to a client
- **approvals**: Approval periods are client-specific
- **analytics**: Reports are generated per client
- **ingestion**: Ingested data is tagged with client information

## Validation Rules

1. **Client Names**: Must be unique (case-insensitive)
2. **Scheme IDs**: Must be unique across all clients
3. **Deletion**: Cascade deletes all related data (jobs, schemes, etc.)

## Testing

Tests are located in `clients/tests/`. Run with:

```bash
pytest clients/tests/
```

## Security Considerations

- Client data is strictly isolated (no cross-client queries)
- User-client associations enforce access control
- Case-insensitive name matching prevents confusion
- Cascade deletes ensure no orphaned data
