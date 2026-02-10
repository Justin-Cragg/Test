import os
import sys
import secrets
import django
from django.contrib.auth import get_user_model

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

User = get_user_model()

# SECURITY: Read credentials from environment variables — never hardcode passwords.
username = os.environ.get('DJANGO_SUPERUSER_USERNAME', 'admin')
email = os.environ.get('DJANGO_SUPERUSER_EMAIL', 'admin@example.com')
password = os.environ.get('DJANGO_SUPERUSER_PASSWORD')

if not password:
    print("ERROR: DJANGO_SUPERUSER_PASSWORD environment variable is not set.", file=sys.stderr)
    print("This variable is required to create a superuser securely.", file=sys.stderr)
    sys.exit(1)

if not User.objects.filter(username=username).exists():
    print(f"Creating superuser '{username}'...")
    user = User.objects.create_superuser(username, email, password)
    user.is_active = True  # Ensure user is active for login
    user.save()
    print(f"Superuser '{username}' created.")
else:
    print(f"User '{username}' already exists. Checking permissions...")
    user = User.objects.get(username=username)
    changed = False
    if not user.is_staff:
        user.is_staff = True
        changed = True
        print(f"Set is_staff=True for '{username}'.")
    if not user.is_superuser:
        user.is_superuser = True
        changed = True
        print(f"Set is_superuser=True for '{username}'.")
    if not user.is_active:
        user.is_active = True
        changed = True
        print(f"Set is_active=True for '{username}'.")
    
    if changed:
        user.save()
        print(f"Updated permissions for '{username}'.")
    else:
        print(f"Permissions for '{username}' are already correct.")
