"""
Test Client API functionality.
Migrated from backend/test_client_api.py
"""
import pytest
from rest_framework.test import APIRequestFactory, force_authenticate
from django.contrib.auth import get_user_model
from clients.views import CorporateClientViewSet
from clients.models import CorporateClient

User = get_user_model()


@pytest.mark.django_db
def test_client_api():
    """Test Client API returns data correctly for staff users."""
    # Ensure we have a staff user (staff can see all clients)
    user, _ = User.objects.get_or_create(
        username='testuser', 
        email='test@example.com',
        defaults={'is_staff': True}
    )
    user.is_staff = True
    user.save()
    
    # Ensure we have clients
    CorporateClient.objects.get_or_create(name="AlphaCard")
    CorporateClient.objects.get_or_create(name="Absa")
    
    factory = APIRequestFactory()
    view = CorporateClientViewSet.as_view({'get': 'list'})
    
    request = factory.get('/clients/corporate_clients/')
    force_authenticate(request, user=user)
    
    response = view(request)
    
    assert response.status_code == 200
    assert len(response.data) >= 2, "Client API should return at least 2 clients"
