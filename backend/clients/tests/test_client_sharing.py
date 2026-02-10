"""
Tests for the client sharing functionality.
Verifies that the for_sharing endpoint returns all clients regardless of user allocation.
"""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from clients.models import CorporateClient

User = get_user_model()


@pytest.fixture
def setup_clients_and_users(db):
    """Create test clients and users with different allocations."""
    # Create three clients
    client_a = CorporateClient.objects.create(name="Client A")
    client_b = CorporateClient.objects.create(name="Client B")
    client_c = CorporateClient.objects.create(name="Client C")
    
    # Create a regular user allocated to only Client A
    user = User.objects.create_user(
        username="regularuser",
        email="regular@test.com",
        password="testpass123"
    )
    user.corporate_clients.add(client_a)
    
    # Create an admin user
    admin = User.objects.create_user(
        username="adminuser",
        email="admin@test.com",
        password="testpass123",
        is_staff=True
    )
    
    return {
        'client_a': client_a,
        'client_b': client_b,
        'client_c': client_c,
        'user': user,
        'admin': admin,
    }


@pytest.mark.django_db
class TestClientSharingEndpoint:
    """Tests for the /clients/for_sharing/ endpoint."""
    
    def test_regular_user_sees_only_allocated_clients(self, setup_clients_and_users):
        """Regular users should only see their allocated clients via the standard endpoint."""
        data = setup_clients_and_users
        client = APIClient()
        client.force_authenticate(user=data['user'])
        
        # Standard /clients/ endpoint should only return allocated clients
        response = client.get('/api/clients/')
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]['id'] == data['client_a'].id
    
    def test_regular_user_can_see_all_clients_for_sharing(self, setup_clients_and_users):
        """Regular users should see ALL clients via the for_sharing endpoint."""
        data = setup_clients_and_users
        client = APIClient()
        client.force_authenticate(user=data['user'])
        
        # for_sharing endpoint should return all clients
        response = client.get('/api/clients/for_sharing/')
        assert response.status_code == 200
        assert len(response.data) == 3
        
        # Verify all three clients are returned
        client_ids = {c['id'] for c in response.data}
        assert data['client_a'].id in client_ids
        assert data['client_b'].id in client_ids
        assert data['client_c'].id in client_ids
    
    def test_admin_sees_all_clients_both_endpoints(self, setup_clients_and_users):
        """Admin users should see all clients via both endpoints."""
        data = setup_clients_and_users
        client = APIClient()
        client.force_authenticate(user=data['admin'])
        
        # Standard endpoint
        response = client.get('/api/clients/')
        assert response.status_code == 200
        assert len(response.data) == 3
        
        # for_sharing endpoint
        response = client.get('/api/clients/for_sharing/')
        assert response.status_code == 200
        assert len(response.data) == 3
    
    def test_unauthenticated_user_cannot_access_for_sharing(self):
        """Unauthenticated users should not be able to access the for_sharing endpoint."""
        client = APIClient()
        response = client.get('/api/clients/for_sharing/')
        assert response.status_code in [401, 403]
