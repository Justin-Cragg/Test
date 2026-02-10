import os
import django
import sys

# Setup Django environment
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth import get_user_model
from clients.models import CorporateClient

User = get_user_model()

def create_test_user():
    username = 'browser_test'
    email = 'browser_test@example.com'
    password = 'password123'
    
    user, created = User.objects.get_or_create(username=username, email=email)
    user.set_password(password)
    user.is_active = True  # Ensure user is active for login
    user.save()
    
    print(f"User {username} created/updated with password {password}")
    
    # Ensure clients exist
    c1, _ = CorporateClient.objects.get_or_create(name="AlphaCard")
    c2, _ = CorporateClient.objects.get_or_create(name="Absa")
    
    print(f"Clients ensure: {c1.name}, {c2.name}")

if __name__ == "__main__":
    create_test_user()
