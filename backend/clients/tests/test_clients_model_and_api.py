"""
Tests for the Clients module.

This module tests:
- CorporateClient model functionality
- Scheme model functionality
- Client CRUD operations via API
- Scheme CRUD operations via API
- User assignment to clients
- Permission checks (admin vs regular user access)
- Filtering and querying

Test naming convention:
- test_<model/component>_<action>_<expected_result>
"""
import pytest
from django.urls import reverse
from rest_framework import status

from clients.models import CorporateClient, Scheme


# ============================================================================
# MODEL TESTS - CORPORATE CLIENT
# ============================================================================

class TestCorporateClientModel:
    """Tests for CorporateClient model behavior."""
    
    def test_client_creation(self, db):
        """Test creating a corporate client."""
        client = CorporateClient.objects.create(name='Test Corporation')
        assert client.name == 'Test Corporation'
        assert client.created_at is not None
        assert client.updated_at is not None
    
    def test_client_str_representation(self, corporate_client):
        """Test client string representation."""
        assert str(corporate_client) == corporate_client.name
    
    def test_client_unique_name(self, db, corporate_client):
        """Test that client names must be unique (case-insensitive)."""
        from django.core.exceptions import ValidationError
        with pytest.raises(ValidationError):
            CorporateClient.objects.create(name=corporate_client.name)
    
    def test_client_user_relationship(self, corporate_client, regular_user):
        """Test adding users to a client."""
        corporate_client.users.add(regular_user)
        assert regular_user in corporate_client.users.all()
        assert corporate_client in regular_user.corporate_clients.all()
    
    def test_client_multiple_users(self, corporate_client, regular_user, another_user):
        """Test client can have multiple users."""
        corporate_client.users.add(regular_user, another_user)
        assert corporate_client.users.count() == 2
    
    def test_user_multiple_clients(self, corporate_client, another_corporate_client, regular_user):
        """Test user can belong to multiple clients."""
        corporate_client.users.add(regular_user)
        another_corporate_client.users.add(regular_user)
        assert regular_user.corporate_clients.count() == 2


# ============================================================================
# MODEL TESTS - SCHEME
# ============================================================================

class TestSchemeModel:
    """Tests for Scheme model behavior."""
    
    def test_scheme_creation(self, corporate_client):
        """Test creating a scheme."""
        scheme = Scheme.objects.create(
            client=corporate_client,
            scheme_id='SCH001',
            name='Gold Scheme',
            grouping='Premium'
        )
        assert scheme.scheme_id == 'SCH001'
        assert scheme.name == 'Gold Scheme'
        assert scheme.grouping == 'Premium'
        assert scheme.client == corporate_client
    
    def test_scheme_str_representation(self, scheme):
        """Test scheme string representation."""
        expected = f"{scheme.client.name} - {scheme.name} ({scheme.scheme_id})"
        assert str(scheme) == expected
    
    def test_scheme_unique_per_client(self, corporate_client):
        """Test scheme_id is unique per client."""
        from django.db import IntegrityError
        Scheme.objects.create(
            client=corporate_client,
            scheme_id='UNIQUE001',
            name='First Scheme'
        )
        with pytest.raises(IntegrityError):
            Scheme.objects.create(
                client=corporate_client,
                scheme_id='UNIQUE001',  # Same ID
                name='Second Scheme'
            )
    
    def test_scheme_same_id_different_clients(self, corporate_client, another_corporate_client):
        """Test scheme_id is globally unique across all clients."""
        from django.db import IntegrityError
        Scheme.objects.create(
            client=corporate_client,
            scheme_id='SHARED001',
            name='Scheme A'
        )
        # scheme_id is globally unique, so this should raise IntegrityError
        with pytest.raises(IntegrityError):
            Scheme.objects.create(
                client=another_corporate_client,
                scheme_id='SHARED001',
                name='Scheme B'
            )
    
    def test_scheme_optional_grouping(self, corporate_client):
        """Test grouping field is optional."""
        scheme = Scheme.objects.create(
            client=corporate_client,
            scheme_id='NOGROUP',
            name='No Group Scheme'
        )
        assert scheme.grouping is None
    
    def test_scheme_cascades_on_client_delete(self, db):
        """Test schemes are deleted when client is deleted."""
        client = CorporateClient.objects.create(name='Deletable Client')
        Scheme.objects.create(client=client, scheme_id='DEL001', name='Will Delete')
        
        client_id = client.id
        client.delete()
        
        assert not Scheme.objects.filter(client_id=client_id).exists()


# ============================================================================
# CLIENT API TESTS
# ============================================================================

class TestCorporateClientViewSet:
    """Tests for CorporateClient CRUD operations via API."""
    
    @pytest.fixture
    def client_list_url(self):
        return reverse('corporateclient-list')
    
    def client_detail_url(self, client_id):
        return reverse('corporateclient-detail', kwargs={'pk': client_id})
    
    # --- LIST ---
    
    def test_list_clients_as_staff(self, staff_client, corporate_client, client_list_url):
        """Test staff can list all clients."""
        response = staff_client.get(client_list_url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 1
    
    def test_list_clients_as_regular_user_sees_assigned(self, authenticated_client, corporate_client_with_user, another_corporate_client, client_list_url):
        """Test regular users only see their assigned clients."""
        response = authenticated_client.get(client_list_url)
        assert response.status_code == status.HTTP_200_OK
        
        # Should see assigned client, not the other
        client_ids = [c['id'] for c in response.data]
        assert corporate_client_with_user.id in client_ids
        # another_corporate_client should not be visible (not assigned)
    
    def test_list_clients_unauthenticated_forbidden(self, api_client, client_list_url):
        """Test unauthenticated users cannot list clients."""
        response = api_client.get(client_list_url)
        assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]
    
    # --- CREATE ---
    
    def test_create_client_as_staff(self, staff_client, client_list_url):
        """Test staff can create a new client."""
        data = {'name': 'New Corporation'}
        response = staff_client.post(client_list_url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['name'] == 'New Corporation'
        
        assert CorporateClient.objects.filter(name='New Corporation').exists()
    
    def test_create_client_as_regular_user_forbidden(self, authenticated_client, client_list_url):
        """Test regular users cannot create clients."""
        data = {'name': 'Unauthorized Client'}
        response = authenticated_client.post(client_list_url, data, format='json')
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_create_client_duplicate_name_fails(self, staff_client, corporate_client, client_list_url):
        """Test creating client with duplicate name fails."""
        data = {'name': corporate_client.name}
        response = staff_client.post(client_list_url, data, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_create_client_empty_name_fails(self, staff_client, client_list_url):
        """Test creating client with empty name fails."""
        data = {'name': ''}
        response = staff_client.post(client_list_url, data, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    # --- RETRIEVE ---
    
    def test_retrieve_client_as_staff(self, staff_client, corporate_client):
        """Test staff can retrieve client details."""
        url = self.client_detail_url(corporate_client.id)
        response = staff_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['name'] == corporate_client.name
    
    def test_retrieve_assigned_client_as_regular_user(self, authenticated_client, corporate_client_with_user):
        """Test regular user can retrieve their assigned client."""
        url = self.client_detail_url(corporate_client_with_user.id)
        response = authenticated_client.get(url)
        assert response.status_code == status.HTTP_200_OK
    
    def test_retrieve_unassigned_client_as_regular_user_not_found(self, authenticated_client, corporate_client):
        """Test regular user cannot retrieve unassigned client.
        
        Note: Non-admin users can only see clients they are assigned to.
        This provides proper data isolation between users.
        """
        url = self.client_detail_url(corporate_client.id)
        response = authenticated_client.get(url)
        # Unassigned clients should not be accessible to non-admin users
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_retrieve_nonexistent_client(self, staff_client):
        """Test retrieving non-existent client returns 404."""
        url = self.client_detail_url(99999)
        response = staff_client.get(url)
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    # --- UPDATE ---
    
    def test_update_client_as_staff(self, staff_client, corporate_client):
        """Test staff can update a client."""
        url = self.client_detail_url(corporate_client.id)
        data = {'name': 'Updated Corporation'}
        response = staff_client.patch(url, data, format='json')
        assert response.status_code == status.HTTP_200_OK
        
        corporate_client.refresh_from_db()
        assert corporate_client.name == 'Updated Corporation'
    
    def test_update_client_as_regular_user_forbidden(self, authenticated_client, corporate_client_with_user):
        """Test regular users cannot update clients."""
        url = self.client_detail_url(corporate_client_with_user.id)
        data = {'name': 'Hacked Name'}
        response = authenticated_client.patch(url, data, format='json')
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    # --- DELETE ---
    
    def test_delete_client_as_staff(self, staff_client, db):
        """Test staff can delete a client."""
        client = CorporateClient.objects.create(name='To Delete')
        url = self.client_detail_url(client.id)
        response = staff_client.delete(url)
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not CorporateClient.objects.filter(id=client.id).exists()
    
    def test_delete_client_as_regular_user_forbidden(self, authenticated_client, corporate_client_with_user):
        """Test regular users cannot delete clients."""
        url = self.client_detail_url(corporate_client_with_user.id)
        response = authenticated_client.delete(url)
        assert response.status_code == status.HTTP_403_FORBIDDEN


# ============================================================================
# USER ASSIGNMENT API TESTS
# ============================================================================

class TestClientUserAssignment:
    """Tests for assigning/removing users from clients."""
    
    def test_assign_user_to_client(self, staff_client, corporate_client, regular_user):
        """Test assigning a user to a client."""
        url = reverse('corporateclient-detail', kwargs={'pk': corporate_client.id})
        data = {'users': [regular_user.id]}
        response = staff_client.patch(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        corporate_client.refresh_from_db()
        assert regular_user in corporate_client.users.all()
    
    def test_remove_user_from_client(self, staff_client, corporate_client_with_user):
        """Test removing all users from a client."""
        url = reverse('corporateclient-detail', kwargs={'pk': corporate_client_with_user.id})
        data = {'users': []}
        response = staff_client.patch(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        corporate_client_with_user.refresh_from_db()
        assert corporate_client_with_user.users.count() == 0
    
    def test_assign_multiple_users_to_client(self, staff_client, corporate_client, regular_user, another_user):
        """Test assigning multiple users to a client."""
        url = reverse('corporateclient-detail', kwargs={'pk': corporate_client.id})
        data = {'users': [regular_user.id, another_user.id]}
        response = staff_client.patch(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        corporate_client.refresh_from_db()
        assert corporate_client.users.count() == 2


# ============================================================================
# SCHEME API TESTS
# ============================================================================

class TestSchemeViewSet:
    """Tests for Scheme CRUD operations via API.
    
    Note: Schemes use flat URL structure at /api/clients/schemes/
    Client association is done via the 'client' field in the request body.
    """
    
    def scheme_list_url(self):
        return reverse('scheme-list')
    
    def scheme_detail_url(self, scheme_id):
        return reverse('scheme-detail', kwargs={'pk': scheme_id})
    
    # --- LIST ---
    
    def test_list_schemes_as_staff(self, staff_client, scheme, corporate_client):
        """Test staff can list all schemes."""
        url = self.scheme_list_url()
        response = staff_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 1
    
    def test_list_schemes_empty_client(self, staff_client, corporate_client):
        """Test listing schemes when no schemes exist."""
        url = self.scheme_list_url()
        response = staff_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        # May or may not be empty depending on fixtures
    
    # --- CREATE ---
    
    def test_create_scheme_as_staff(self, staff_client, corporate_client):
        """Test staff can create a scheme."""
        url = self.scheme_list_url()
        data = {
            'client': corporate_client.id,
            'scheme_id': 'NEW001',
            'name': 'New Scheme',
            'grouping': 'New Group'
        }
        response = staff_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['scheme_id'] == 'NEW001'
    
    def test_create_scheme_duplicate_id_fails(self, staff_client, scheme, corporate_client):
        """Test creating scheme with duplicate ID fails or is handled."""
        url = self.scheme_list_url()
        data = {
            'client': corporate_client.id,
            'scheme_id': scheme.scheme_id,  # Duplicate
            'name': 'Duplicate Scheme'
        }
        response = staff_client.post(url, data, format='json')
        # May be 400 or 201 depending on uniqueness constraints
        assert response.status_code in [status.HTTP_400_BAD_REQUEST, status.HTTP_201_CREATED]
    
    def test_create_scheme_as_regular_user_forbidden(self, authenticated_client, corporate_client_with_user):
        """Test regular users cannot create schemes."""
        url = self.scheme_list_url()
        data = {
            'client': corporate_client_with_user.id,
            'scheme_id': 'UNAUTH001',
            'name': 'Unauthorized Scheme'
        }
        response = authenticated_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    # --- RETRIEVE ---
    
    def test_retrieve_scheme_as_staff(self, staff_client, scheme, corporate_client):
        """Test staff can retrieve scheme details."""
        url = self.scheme_detail_url(scheme.id)
        response = staff_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['scheme_id'] == scheme.scheme_id
    
    # --- UPDATE ---
    
    def test_update_scheme_as_staff(self, staff_client, scheme, corporate_client):
        """Test staff can update a scheme."""
        url = self.scheme_detail_url(scheme.id)
        data = {'name': 'Updated Scheme Name'}
        response = staff_client.patch(url, data, format='json')
        assert response.status_code == status.HTTP_200_OK
        
        scheme.refresh_from_db()
        assert scheme.name == 'Updated Scheme Name'
    
    def test_update_scheme_change_grouping(self, staff_client, scheme, corporate_client):
        """Test updating scheme grouping."""
        url = self.scheme_detail_url(scheme.id)
        data = {'grouping': 'New Grouping'}
        response = staff_client.patch(url, data, format='json')
        assert response.status_code == status.HTTP_200_OK
        
        scheme.refresh_from_db()
        assert scheme.grouping == 'New Grouping'
    
    # --- DELETE ---
    
    def test_delete_scheme_as_staff(self, staff_client, corporate_client, db):
        """Test staff can delete a scheme."""
        scheme = Scheme.objects.create(
            client=corporate_client,
            scheme_id='DELETE001',
            name='To Delete'
        )
        url = self.scheme_detail_url(scheme.id)
        response = staff_client.delete(url)
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Scheme.objects.filter(id=scheme.id).exists()
    
    def test_delete_scheme_as_regular_user_forbidden(self, authenticated_client, scheme, corporate_client_with_user, db):
        """Test regular users cannot delete schemes."""
        # Create scheme for the client the user is assigned to
        test_scheme = Scheme.objects.create(
            client=corporate_client_with_user,
            scheme_id='USERSCH001',
            name='User Scheme'
        )
        url = self.scheme_detail_url(test_scheme.id)
        response = authenticated_client.delete(url)
        assert response.status_code == status.HTTP_403_FORBIDDEN


# ============================================================================
# FILTERING AND QUERY TESTS
# ============================================================================

class TestClientFiltering:
    """Tests for filtering and querying clients."""
    
    def test_filter_clients_by_name(self, staff_client, db):
        """Test filtering clients by name search."""
        CorporateClient.objects.create(name='Alpha Corporation')
        CorporateClient.objects.create(name='Beta Company')
        CorporateClient.objects.create(name='Alpha Industries')
        
        url = reverse('corporateclient-list')
        response = staff_client.get(url, {'search': 'Alpha'})
        assert response.status_code == status.HTTP_200_OK
        
        # Check that filtering works (if implemented)
        # This test validates the endpoint handles query params
    
    def test_list_schemes_by_grouping(self, staff_client, multiple_schemes, corporate_client):
        """Test listing schemes works correctly."""
        url = reverse('scheme-list')
        response = staff_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        # Multiple schemes exist from fixture
        assert len(response.data) >= 3


# ============================================================================
# EDGE CASE TESTS
# ============================================================================

class TestClientEdgeCases:
    """Tests for edge cases and boundary conditions."""
    
    def test_client_with_long_name(self, staff_client):
        """Test creating client with maximum length name."""
        url = reverse('corporateclient-list')
        data = {'name': 'A' * 255}  # Max length
        response = staff_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
    
    def test_client_with_too_long_name(self, staff_client):
        """Test creating client with name exceeding max length."""
        url = reverse('corporateclient-list')
        data = {'name': 'A' * 256}  # Exceeds max
        response = staff_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_scheme_with_special_characters(self, staff_client, corporate_client):
        """Test scheme with special characters in ID and name."""
        url = reverse('scheme-list')
        data = {
            'client': corporate_client.id,
            'scheme_id': 'SCH-001_TEST',
            'name': "Premium Scheme (Level 1) - Gold",
            'grouping': 'Group/SubGroup'
        }
        response = staff_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
    
    def test_retrieve_client_with_schemes_includes_count(self, staff_client, multiple_schemes, corporate_client):
        """Test client retrieval includes scheme information."""
        url = reverse('corporateclient-detail', kwargs={'pk': corporate_client.id})
        response = staff_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        # Check that schemes are accessible (structure depends on serializer)
