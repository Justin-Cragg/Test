from django.test import TestCase
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from rest_framework.test import APIClient
from rest_framework import status
from clients.models import CorporateClient, Scheme

User = get_user_model()

class ClientManagementTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin_user = User.objects.create_superuser(
            username='admin', email='admin@example.com', password='password123'
        )
        self.regular_user = User.objects.create_user(
            username='user', email='user@example.com', password='password123'
        )
        self.corporate_client = CorporateClient.objects.create(name="Test Client")
        self.scheme = Scheme.objects.create(
            client=self.corporate_client, scheme_id="SCH001", name="Test Scheme"
        )

    def test_admin_can_create_client(self):
        self.client.force_authenticate(user=self.admin_user)
        data = {'name': 'New Client'}
        response = self.client.post('/api/clients/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(CorporateClient.objects.filter(name='New Client').exists())

    def test_regular_user_cannot_create_client(self):
        self.client.force_authenticate(user=self.regular_user)
        data = {'name': 'Hacked Client'}
        response = self.client.post('/api/clients/', data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_update_client_add_user(self):
        self.client.force_authenticate(user=self.admin_user)
        data = {'users': [self.regular_user.id]}
        response = self.client.patch(f'/api/clients/{self.corporate_client.id}/', data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(self.corporate_client.users.filter(id=self.regular_user.id).exists())

    def test_regular_user_cannot_update_client(self):
        self.client.force_authenticate(user=self.regular_user)
        data = {'name': 'Hacked Name'}
        response = self.client.patch(f'/api/clients/{self.corporate_client.id}/', data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_delete_client(self):
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.delete(f'/api/clients/{self.corporate_client.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(CorporateClient.objects.filter(id=self.corporate_client.id).exists())

    def test_regular_user_cannot_delete_client(self):
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.delete(f'/api/clients/{self.corporate_client.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_create_scheme(self):
        self.client.force_authenticate(user=self.admin_user)
        data = {
            'client': self.corporate_client.id,
            'scheme_id': 'SCH002',
            'name': 'New Scheme'
        }
        response = self.client.post('/api/clients/schemes/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Scheme.objects.filter(scheme_id='SCH002').exists())

    def test_regular_user_cannot_create_scheme(self):
        self.client.force_authenticate(user=self.regular_user)
        data = {
            'client': self.corporate_client.id,
            'scheme_id': 'SCH003',
            'name': 'Hacked Scheme'
        }
        response = self.client.post('/api/clients/schemes/', data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class CaseInsensitiveClientNameTests(TestCase):
    """Tests for case-insensitive duplicate client name prevention"""
    
    def setUp(self):
        self.client = APIClient()
        self.admin_user = User.objects.create_superuser(
            username='admin', email='admin@example.com', password='password123'
        )
        self.corporate_client = CorporateClient.objects.create(name="Test Client")

    def test_cannot_create_client_with_same_name_different_case(self):
        """Test that creating a client with the same name but different case fails"""
        self.client.force_authenticate(user=self.admin_user)
        data = {'name': 'test client'}  # lowercase version
        response = self.client.post('/api/clients/', data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(CorporateClient.objects.filter(name__iexact='test client').count(), 1)

    def test_cannot_create_client_all_uppercase_duplicate(self):
        """Test that creating a client with all uppercase version of existing name fails"""
        self.client.force_authenticate(user=self.admin_user)
        data = {'name': 'TEST CLIENT'}  # uppercase version
        response = self.client.post('/api/clients/', data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(CorporateClient.objects.filter(name__iexact='test client').count(), 1)

    def test_cannot_create_client_mixed_case_duplicate(self):
        """Test that creating a client with different mixed case version fails"""
        self.client.force_authenticate(user=self.admin_user)
        data = {'name': 'tEsT cLiEnT'}  # mixed case version
        response = self.client.post('/api/clients/', data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(CorporateClient.objects.filter(name__iexact='test client').count(), 1)

    def test_can_create_client_with_different_name(self):
        """Test that creating a client with a different name succeeds"""
        self.client.force_authenticate(user=self.admin_user)
        data = {'name': 'Different Client'}
        response = self.client.post('/api/clients/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(CorporateClient.objects.filter(name='Different Client').exists())

    def test_cannot_update_client_to_duplicate_name_different_case(self):
        """Test that updating a client name to duplicate (different case) fails"""
        CorporateClient.objects.create(name="Existing Client")
        self.client.force_authenticate(user=self.admin_user)
        data = {'name': 'existing client'}  # try to rename to lowercase version
        response = self.client.patch(f'/api/clients/{self.corporate_client.id}/', data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        # Verify the original client still has its original name
        self.corporate_client.refresh_from_db()
        self.assertEqual(self.corporate_client.name, 'Test Client')

    def test_can_update_client_to_same_case_insensitive_name_for_same_client(self):
        """Test that a client can update to its own name (case-insensitive)"""
        self.client.force_authenticate(user=self.admin_user)
        # Attempting to "update" to the same name in different case should work (it's the same client)
        data = {'name': 'test client'}  # lowercase version of same name
        response = self.client.patch(f'/api/clients/{self.corporate_client.id}/', data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.corporate_client.refresh_from_db()
        self.assertEqual(self.corporate_client.name, 'test client')

    def test_can_update_client_name_to_new_name(self):
        """Test that updating a client name to a genuinely new name succeeds"""
        self.client.force_authenticate(user=self.admin_user)
        data = {'name': 'Updated Client Name'}
        response = self.client.patch(f'/api/clients/{self.corporate_client.id}/', data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.corporate_client.refresh_from_db()
        self.assertEqual(self.corporate_client.name, 'Updated Client Name')

    def test_model_validation_prevents_case_insensitive_duplicate_on_direct_creation(self):
        """Test that model-level validation prevents case-insensitive duplicates even when not using API"""
        from django.core.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            client = CorporateClient(name='test client')  # lowercase of existing
            client.full_clean()

    def test_multiple_legitimate_clients_with_similar_names(self):
        """Test that clients with sufficiently different names can be created"""
        self.client.force_authenticate(user=self.admin_user)
        
        # Create first additional client
        data1 = {'name': 'Test Client A'}
        response1 = self.client.post('/api/clients/', data1)
        self.assertEqual(response1.status_code, status.HTTP_201_CREATED)
        
        # Create second additional client
        data2 = {'name': 'Test Client B'}
        response2 = self.client.post('/api/clients/', data2)
        self.assertEqual(response2.status_code, status.HTTP_201_CREATED)
        
        # Verify both exist
        self.assertEqual(
            CorporateClient.objects.filter(name__in=['Test Client A', 'Test Client B']).count(),
            2
        )


class UniqueSchemeIdTests(TestCase):
    """Tests for globally unique scheme_id constraint"""

    def setUp(self):
        self.client = APIClient()
        self.admin_user = User.objects.create_superuser(
            username='admin', email='admin@example.com', password='password123'
        )
        self.client_a = CorporateClient.objects.create(name="Client A")
        self.client_b = CorporateClient.objects.create(name="Client B")
        self.scheme_a = Scheme.objects.create(
            client=self.client_a, scheme_id="SCH_UNIQUE_001", name="Scheme A"
        )

    def test_cannot_create_scheme_with_duplicate_id_different_client(self):
        """Test that creating a scheme with duplicate scheme_id for different client fails at DB level"""
        self.client.force_authenticate(user=self.admin_user)
        data = {
            'client': self.client_b.id,
            'scheme_id': 'SCH_UNIQUE_001',  # Same as scheme_a
            'name': 'Scheme B'
        }
        response = self.client.post('/api/clients/schemes/', data)
        # Should fail with 400 Bad Request or 409 Conflict
        self.assertIn(response.status_code, [status.HTTP_400_BAD_REQUEST, status.HTTP_409_CONFLICT])

    def test_can_create_scheme_with_unique_id_different_client(self):
        """Test that creating a scheme with unique scheme_id for different client succeeds"""
        self.client.force_authenticate(user=self.admin_user)
        data = {
            'client': self.client_b.id,
            'scheme_id': 'SCH_UNIQUE_002',  # Different from scheme_a
            'name': 'Scheme B'
        }
        response = self.client.post('/api/clients/schemes/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Scheme.objects.filter(scheme_id='SCH_UNIQUE_002', client=self.client_b).exists())

    def test_can_create_multiple_schemes_same_client(self):
        """Test that multiple schemes can be created for the same client with different IDs"""
        self.client.force_authenticate(user=self.admin_user)
        data = {
            'client': self.client_a.id,
            'scheme_id': 'SCH_UNIQUE_003',
            'name': 'Scheme A2'
        }
        response = self.client.post('/api/clients/schemes/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Scheme.objects.filter(client=self.client_a).count(), 2)

    def test_model_constraint_prevents_duplicate_scheme_id(self):
        """Test that the model-level unique constraint prevents duplicate scheme_id"""
        with self.assertRaises(IntegrityError):
            Scheme.objects.create(
                client=self.client_b,
                scheme_id='SCH_UNIQUE_001',  # Duplicate
                name='Scheme B'
            )

    def test_get_or_create_respects_unique_constraint(self):
        """Test that get_or_create finds existing scheme instead of creating duplicate"""
        scheme, created = Scheme.objects.get_or_create(
            scheme_id='SCH_UNIQUE_001',
            defaults={'client': self.client_a, 'name': 'Scheme A'}
        )
        self.assertFalse(created)
        self.assertEqual(scheme.id, self.scheme_a.id)
