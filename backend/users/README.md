# Users App

## Purpose

The **users** app manages user authentication, authorization, and user account management for the Corporate Job Cleanser application. It provides a custom user model and integrates with Django's authentication system and Microsoft SSO.

## Features

- **Custom User Model**: Extended Django user with application-specific features
- **Email as Username**: Uses email for authentication instead of username
- **Microsoft SSO**: Integrated Microsoft/Azure AD authentication via django-allauth
- **Token Authentication**: REST API authentication via DRF tokens
- **Role-based Access**: Admin vs regular user permissions
- **Client Association**: Users linked to corporate clients for data access control
- **User Management**: Admin interface for user CRUD operations
- **Password Reset**: Email-based password reset workflow
- **User Activation**: Manual activation workflow for new users

## Key Models

### `CustomUser`

Extends Django's `AbstractUser` with custom behavior.

**Inherited Fields:**
- `email`: Primary identifier (used as username)
- `first_name`, `last_name`: User's name
- `is_active`: Whether user can log in
- `is_staff`: Whether user can access Django admin
- `is_superuser`: Whether user has all permissions
- `date_joined`: Account creation timestamp
- `last_login`: Last login timestamp

**Custom Behavior:**
- Superusers automatically get `is_staff=True`
- New users automatically get `is_active=True`
- Email-based authentication

**Related Objects:**
- `corporate_clients`: Clients this user can access
- `created_rule_groups`: Rule groups created by this user
- `created_cleanse_runs`: Cleanse runs initiated by this user
- `locked_periods`: Approval periods locked by this user

## Key Components

### Models (`models.py`)

Defines `CustomUser` model with custom save behavior.

### Serializers (`serializers.py`)

REST API serializers for:
- User registration
- User profile
- User updates
- Password changes

### Views (`views.py`)

API endpoints for:
- User profile retrieval
- User listing (admin)
- User creation (admin)
- User updates
- Password changes

### Admin Views (`views_admin.py`)

Admin-specific endpoints:
- User management
- Client association
- User activation/deactivation

### Admin (`admin.py`)

Django admin interface for user management with:
- Custom user display
- Client association inline
- Search and filter capabilities
- Bulk operations

### Management Commands (`management/commands/`)

CLI commands for:
- Creating test users
- Activating users
- Bulk user operations

## Authentication Methods

### Email/Password

Standard Django authentication:
```python
from django.contrib.auth import authenticate

user = authenticate(email='user@example.com', password='password123')
```

### Microsoft SSO

Via django-allauth Microsoft provider:
1. User clicks "Sign in with Microsoft"
2. Redirected to Microsoft login
3. Microsoft authenticates and returns to app
4. User account created/updated automatically
5. Client association may require admin action

### Token Authentication

For API access:
```python
from rest_framework.authtoken.models import Token

# Create token for user
token = Token.objects.create(user=user)

# Use in API requests
headers = {'Authorization': f'Token {token.key}'}
```

## User Roles and Permissions

### Regular User
- Access to assigned clients only
- Can create and run cleanse operations
- Can review data
- Cannot manage other users
- Cannot create global rules

### Staff User (`is_staff=True`)
- All regular user permissions
- Access to Django admin interface
- Can view system logs
- Can manage their assigned clients' users

### Superuser (`is_superuser=True`)
- All staff permissions
- Can manage all users
- Can manage all clients
- Can approve global rule requests
- Can access all system features
- Automatically has `is_staff=True`

## Client Association

Users are associated with clients via many-to-many relationship:

```python
from clients.models import CorporateClient

# Assign user to client
client = CorporateClient.objects.get(name="Acme Corp")
user.corporate_clients.add(client)

# Get user's clients
user_clients = user.corporate_clients.all()

# Check if user has access to client
has_access = user.corporate_clients.filter(id=client.id).exists()
```

**Access Control:**
- Users can only see data for their assigned clients
- Views automatically filter by user's clients
- Attempting to access other clients' data returns 404

## User Creation Workflow

### Admin-created Users
1. Admin creates user via Django admin or API
2. User receives welcome email with temporary password
3. User logs in and changes password
4. Admin assigns user to appropriate clients

### Microsoft SSO Users
1. User signs in with Microsoft account
2. User account auto-created from Microsoft profile
3. User starts with no client access
4. Admin assigns user to clients
5. User can now access assigned clients' data

### Self-registration (if enabled)
1. User fills registration form
2. Account created in inactive state
3. Admin activates account
4. Admin assigns to clients

## API Endpoints

### Authentication
- `POST /api/auth/login/`: Login with email/password
- `POST /api/auth/logout/`: Logout (invalidate token)
- `POST /api/auth/register/`: Register new account
- `POST /api/auth/password/reset/`: Request password reset
- `POST /api/auth/password/reset/confirm/`: Confirm password reset
- `GET /api/auth/microsoft/`: Microsoft SSO login
- `GET /api/auth/microsoft/callback/`: Microsoft SSO callback

### User Management
- `GET /api/users/me/`: Get current user profile
- `PUT /api/users/me/`: Update current user profile
- `POST /api/users/me/change-password/`: Change password
- `GET /api/users/`: List users (admin)
- `POST /api/users/`: Create user (admin)
- `GET /api/users/{id}/`: Get user details (admin)
- `PUT /api/users/{id}/`: Update user (admin)
- `DELETE /api/users/{id}/`: Deactivate user (admin)
- `POST /api/users/{id}/assign-client/`: Assign user to client (admin)

## User Activation

New users can be created in inactive state and activated by admins:

```python
from users.models import CustomUser

# Create inactive user
user = CustomUser.objects.create_user(
    email='newuser@example.com',
    password='temporary123',
    is_active=False
)

# Later, admin activates
user.is_active = True
user.save()
```

## Password Management

### Changing Password
Users can change their own password:
```python
user.set_password('new_password')
user.save()
```

### Password Reset
Via email link:
1. User requests reset
2. Email sent with reset link
3. User clicks link
4. User sets new password

## Configuration

**Required Settings:**
```python
# In settings.py
AUTH_USER_MODEL = 'users.CustomUser'
AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
]

# Microsoft SSO (optional)
SOCIALACCOUNT_PROVIDERS = {
    'microsoft': {
        'TENANT': os.getenv('SOCIAL_AUTH_MICROSOFT_TENANT_ID'),
        'APP': {
            'client_id': os.getenv('SOCIAL_AUTH_MICROSOFT_CLIENT_ID'),
            'secret': os.getenv('SOCIAL_AUTH_MICROSOFT_SECRET'),
        }
    }
}
```

**Environment Variables:**
```bash
# Optional: Microsoft SSO
SOCIAL_AUTH_MICROSOFT_TENANT_ID=your_tenant_id
SOCIAL_AUTH_MICROSOFT_CLIENT_ID=your_client_id
SOCIAL_AUTH_MICROSOFT_SECRET=your_client_secret
```

## Integration Points

- **clients**: Users associated with clients for access control
- **rules**: Track rule creators
- **cleanser**: Track cleanse run initiators
- **approvals**: Track who locked/submitted/approved periods
- **review**: Track reviewers
- **analytics**: User activity analytics

## Testing

Tests are located in `users/tests/`. Run with:

```bash
pytest users/tests/
```

## Security Considerations

- Passwords hashed using Django's PBKDF2 algorithm
- Token authentication for API access
- Microsoft SSO uses OAuth 2.0
- Email-based password reset with time-limited tokens
- Inactive users cannot log in
- Superusers automatically have staff access
- Client-based access control enforced at query level
- CSRF protection for web forms
- Rate limiting on authentication endpoints

## Best Practices

1. **Use Email**: Always use email as the identifier
2. **Strong Passwords**: Enforce password requirements
3. **Activate Carefully**: Review new users before activation
4. **Assign Clients**: Always assign users to appropriate clients
5. **Regular Audits**: Review user access periodically
6. **Deactivate, Don't Delete**: Use `is_active=False` instead of deletion
7. **SSO When Possible**: Prefer Microsoft SSO for enterprise users
