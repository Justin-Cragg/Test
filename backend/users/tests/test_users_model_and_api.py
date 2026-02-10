"""
Tests for the Users module.

This module tests:
- User model functionality
- User authentication (login/logout)
- User CRUD operations via API
- Permission checks (admin-only operations)
- Password handling
- Superuser behavior

Test naming convention:
- test_<model/component>_<action>_<expected_result>
"""
import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status

User = get_user_model()


# ============================================================================
# MODEL TESTS
# ============================================================================

class TestCustomUserModel:
    """Tests for CustomUser model behavior."""
    
    def test_user_creation_basic(self, db):
        """Test creating a basic user."""
        user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        assert user.username == 'testuser'
        assert user.email == 'test@example.com'
        assert user.is_active is True
        assert user.is_staff is False
        assert user.is_superuser is False
    
    def test_user_str_representation(self, regular_user):
        """Test user string representation returns email."""
        assert str(regular_user) == regular_user.email
    
    def test_superuser_auto_sets_staff(self, db):
        """Test that superusers are automatically made staff."""
        user = User.objects.create_user(
            username='supertest',
            email='supertest@example.com',
            password='testpass123',
            is_superuser=True,
            is_staff=False  # Explicitly set to False
        )
        # After save, superuser should have is_staff=True
        assert user.is_superuser is True
        assert user.is_staff is True
    
    def test_superuser_staff_sync_on_save(self, db):
        """Test that saving a superuser syncs staff status."""
        user = User.objects.create_user(
            username='stafftest',
            email='stafftest@example.com',
            password='testpass123'
        )
        user.is_superuser = True
        user.is_staff = False
        user.save()
        
        # Refresh from database
        user.refresh_from_db()
        assert user.is_staff is True
    
    def test_regular_user_not_auto_staff(self, db):
        """Test that regular users don't become staff automatically."""
        user = User.objects.create_user(
            username='regular',
            email='regular@test.com',
            password='testpass123',
            is_staff=False
        )
        assert user.is_staff is False
    
    def test_user_password_is_hashed(self, db):
        """Test that passwords are properly hashed."""
        user = User.objects.create_user(
            username='hashtest',
            email='hash@example.com',
            password='mypassword123'
        )
        assert user.password != 'mypassword123'
        assert user.check_password('mypassword123') is True
        assert user.check_password('wrongpassword') is False


# ============================================================================
# AUTHENTICATION TESTS
# ============================================================================

class TestUserAuthentication:
    """Tests for user authentication endpoints."""
    
    def test_login_success(self, api_client, regular_user):
        """Test successful login."""
        response = api_client.post(
            reverse('rest_login'),
            {'email': regular_user.email, 'password': 'testpass123'},
            format='json'
        )
        assert response.status_code == status.HTTP_200_OK
        assert 'key' in response.data or 'access' in response.data or 'token' in response.data
    
    def test_login_invalid_credentials(self, api_client, regular_user):
        """Test login with invalid credentials."""
        response = api_client.post(
            reverse('rest_login'),
            {'email': regular_user.email, 'password': 'wrongpassword'},
            format='json'
        )
        assert response.status_code in [status.HTTP_400_BAD_REQUEST, status.HTTP_401_UNAUTHORIZED]
    
    def test_login_nonexistent_user(self, api_client, db):
        """Test login with non-existent user."""
        response = api_client.post(
            reverse('rest_login'),
            {'email': 'nonexistent@example.com', 'password': 'testpass123'},
            format='json'
        )
        assert response.status_code in [status.HTTP_400_BAD_REQUEST, status.HTTP_401_UNAUTHORIZED]
    
    def test_logout_authenticated_user(self, authenticated_client):
        """Test logout for authenticated user."""
        response = authenticated_client.post(reverse('rest_logout'))
        assert response.status_code == status.HTTP_200_OK
    
    def test_get_current_user(self, authenticated_client, regular_user):
        """Test getting current user info."""
        response = authenticated_client.get(reverse('rest_user_details'))
        assert response.status_code == status.HTTP_200_OK
        assert response.data['email'] == regular_user.email
    
    def test_get_current_user_unauthenticated(self, api_client):
        """Test getting current user without authentication."""
        response = api_client.get(reverse('rest_user_details'))
        assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]


# ============================================================================
# USER CRUD TESTS (ADMIN ONLY)
# ============================================================================

class TestUserViewSet:
    """Tests for User CRUD operations via API."""
    
    @pytest.fixture
    def user_list_url(self):
        return reverse('user-list')
    
    def user_detail_url(self, user_id):
        return reverse('user-detail', kwargs={'pk': user_id})
    
    # --- LIST ---
    
    def test_list_users_as_staff(self, staff_client, regular_user, user_list_url):
        """Test staff can list all users."""
        response = staff_client.get(user_list_url)
        assert response.status_code == status.HTTP_200_OK
        # Should contain at least the staff user and regular user
        assert len(response.data) >= 2
    
    def test_list_users_as_regular_user_forbidden(self, authenticated_client, user_list_url):
        """Test regular users cannot list users."""
        response = authenticated_client.get(user_list_url)
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_list_users_unauthenticated_forbidden(self, api_client, user_list_url):
        """Test unauthenticated users cannot list users."""
        response = api_client.get(user_list_url)
        assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]
    
    # --- CREATE ---
    
    def test_create_user_as_staff(self, staff_client, user_list_url):
        """Test staff can create a new user."""
        data = {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password': 'newpass123',
            'is_staff': False
        }
        response = staff_client.post(user_list_url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['email'] == 'newuser@example.com'
        
        # Verify user was created
        assert User.objects.filter(email='newuser@example.com').exists()
    
    def test_create_user_as_regular_user_forbidden(self, authenticated_client, user_list_url):
        """Test regular users cannot create users."""
        data = {
            'username': 'unauthorized',
            'email': 'unauthorized@example.com',
            'password': 'testpass123'
        }
        response = authenticated_client.post(user_list_url, data, format='json')
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_create_staff_user_as_staff(self, staff_client, user_list_url):
        """Test staff can create another staff user."""
        data = {
            'username': 'newstaff',
            'email': 'newstaff@example.com',
            'password': 'staffpass123',
            'is_staff': True
        }
        response = staff_client.post(user_list_url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        
        new_user = User.objects.get(email='newstaff@example.com')
        assert new_user.is_staff is True
    
    def test_create_user_duplicate_email_fails(self, staff_client, regular_user, user_list_url):
        """Test creating user with duplicate email fails."""
        data = {
            'username': 'duplicate',
            'email': regular_user.email,  # Already exists
            'password': 'testpass123'
        }
        response = staff_client.post(user_list_url, data, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'email' in response.data
    
    def test_create_user_missing_required_fields(self, staff_client, user_list_url):
        """Test creating user without required fields fails."""
        data = {'username': 'incomplete'}
        response = staff_client.post(user_list_url, data, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        # Should have validation errors for email and password
        assert 'email' in response.data or 'password' in response.data
    
    # --- RETRIEVE ---
    
    def test_retrieve_user_as_staff(self, staff_client, regular_user):
        """Test staff can retrieve user details."""
        url = self.user_detail_url(regular_user.id)
        response = staff_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['email'] == regular_user.email
    
    def test_retrieve_user_as_regular_user_forbidden(self, authenticated_client, staff_user):
        """Test regular users cannot retrieve other user details."""
        url = self.user_detail_url(staff_user.id)
        response = authenticated_client.get(url)
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_retrieve_nonexistent_user(self, staff_client):
        """Test retrieving non-existent user returns 404."""
        url = self.user_detail_url(99999)
        response = staff_client.get(url)
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    # --- UPDATE ---
    
    def test_update_user_as_staff(self, staff_client, regular_user):
        """Test staff can update a user."""
        url = self.user_detail_url(regular_user.id)
        data = {'email': 'updated@example.com'}
        response = staff_client.patch(url, data, format='json')
        assert response.status_code == status.HTTP_200_OK
        
        regular_user.refresh_from_db()
        assert regular_user.email == 'updated@example.com'
    
    def test_update_user_as_regular_user_forbidden(self, authenticated_client, another_user):
        """Test regular users cannot update other users."""
        url = self.user_detail_url(another_user.id)
        data = {'email': 'hacked@example.com'}
        response = authenticated_client.patch(url, data, format='json')
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_update_user_full_update(self, staff_client, regular_user):
        """Test full user update (PUT)."""
        url = self.user_detail_url(regular_user.id)
        data = {
            'username': 'fullyupdated',
            'email': 'fullyupdated@example.com',
            'is_staff': False
        }
        response = staff_client.put(url, data, format='json')
        assert response.status_code == status.HTTP_200_OK
        
        regular_user.refresh_from_db()
        assert regular_user.username == 'fullyupdated'
    
    # --- DELETE ---
    
    def test_delete_user_as_staff(self, staff_client, another_user):
        """Test staff can delete a user."""
        url = self.user_detail_url(another_user.id)
        response = staff_client.delete(url)
        assert response.status_code == status.HTTP_204_NO_CONTENT
        
        assert not User.objects.filter(id=another_user.id).exists()
    
    def test_delete_user_as_regular_user_forbidden(self, authenticated_client, another_user):
        """Test regular users cannot delete users."""
        url = self.user_detail_url(another_user.id)
        response = authenticated_client.delete(url)
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_delete_self_as_staff(self, staff_client, staff_user):
        """Test staff can delete their own account."""
        url = self.user_detail_url(staff_user.id)
        response = staff_client.delete(url)
        # This behavior depends on business logic - might be allowed or prevented
        assert response.status_code in [status.HTTP_204_NO_CONTENT, status.HTTP_400_BAD_REQUEST]


# ============================================================================
# PASSWORD TESTS
# ============================================================================

class TestPasswordHandling:
    """Tests for password-related functionality."""
    
    def test_password_not_returned_in_api_response(self, staff_client, regular_user):
        """Test that password is never returned in API responses."""
        url = reverse('user-detail', kwargs={'pk': regular_user.id})
        response = staff_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert 'password' not in response.data
    
    def test_password_set_on_create(self, staff_client):
        """Test password is properly set when creating user."""
        url = reverse('user-list')
        data = {
            'username': 'passtest',
            'email': 'passtest@example.com',
            'password': 'newpassword123'
        }
        response = staff_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        
        user = User.objects.get(email='passtest@example.com')
        assert user.check_password('newpassword123')


# ============================================================================
# EDGE CASE TESTS
# ============================================================================

class TestUserEdgeCases:
    """Tests for edge cases and boundary conditions."""
    
    def test_create_user_with_long_username(self, staff_client):
        """Test creating user with very long username."""
        url = reverse('user-list')
        data = {
            'username': 'a' * 150,  # Max length is typically 150
            'email': 'longname@example.com',
            'password': 'testpass123'
        }
        response = staff_client.post(url, data, format='json')
        # Should succeed at boundary
        assert response.status_code == status.HTTP_201_CREATED
    
    def test_create_user_with_too_long_username(self, staff_client):
        """Test creating user with username exceeding max length."""
        url = reverse('user-list')
        data = {
            'username': 'a' * 151,  # Exceeds max length
            'email': 'toolong@example.com',
            'password': 'testpass123'
        }
        response = staff_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_create_user_with_special_characters_in_email(self, staff_client):
        """Test creating user with special characters in email."""
        url = reverse('user-list')
        data = {
            'username': 'specialemail',
            'email': 'user+tag@example.com',
            'password': 'testpass123'
        }
        response = staff_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
    
    def test_create_user_with_invalid_email(self, staff_client):
        """Test creating user with invalid email format."""
        url = reverse('user-list')
        data = {
            'username': 'invalidemail',
            'email': 'not-an-email',
            'password': 'testpass123'
        }
        response = staff_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_empty_password_on_create(self, staff_client):
        """Test creating user with empty password."""
        url = reverse('user-list')
        data = {
            'username': 'emptypass',
            'email': 'emptypass@example.com',
            'password': ''
        }
        response = staff_client.post(url, data, format='json')
        # Should fail - password required
        assert response.status_code == status.HTTP_400_BAD_REQUEST
