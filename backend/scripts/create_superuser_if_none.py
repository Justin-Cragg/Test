#!/usr/bin/env python
"""
Auto-create superuser if none exists.
Used for automated deployments.
"""
import os
import sys
import django

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth import get_user_model

User = get_user_model()

if not User.objects.filter(is_superuser=True).exists():
    username = os.getenv('DJANGO_SUPERUSER_USERNAME', 'admin')
    email = os.getenv('DJANGO_SUPERUSER_EMAIL', 'admin@example.com')
    password = os.getenv('DJANGO_SUPERUSER_PASSWORD', 'changeme123')
    
    user = User.objects.create_superuser(
        username=username,
        email=email,
        password=password
    )
    user.is_active = True  # Ensure user is active for login
    user.save()
    print(f"✓ Superuser created: {username}")
else:
    print("✓ Superuser already exists")
    # Ensure all superusers are marked as active
    for user in User.objects.filter(is_superuser=True, is_active=False):
        user.is_active = True
        user.save()
        print(f"✓ Activated superuser: {user.username}")
