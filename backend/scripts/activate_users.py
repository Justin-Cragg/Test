#!/usr/bin/env python
"""
Activate all inactive users in the system.
Used to fix existing users that cannot login.
"""
import os
import sys
import django

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth import get_user_model

User = get_user_model()

# Find and activate all inactive users
inactive_users = User.objects.filter(is_active=False)
count = inactive_users.count()

if count > 0:
    for user in inactive_users:
        user.is_active = True
        user.save()
        print(f"✓ Activated user: {user.username} ({user.email})")
    print(f"\n✓ Total users activated: {count}")
else:
    print("✓ All users are already active")
