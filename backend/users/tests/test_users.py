import pytest
from django.contrib.auth import get_user_model
from rest_framework import status

User = get_user_model()


@pytest.mark.django_db
class TestUserManagementPermissions:
    """Test user management permissions and operations."""
    
    def test_admin_can_list_users(self, staff_client, staff_user, regular_user):
        """Test admin can list all users."""
        response = staff_client.get('/api/users/')
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 2  # At least staff and regular users
    
    def test_regular_user_cannot_list_users(self, authenticated_client):
        """Test regular users cannot list all users."""
        response = authenticated_client.get('/api/users/')
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_admin_can_create_user(self, staff_client):
        """Test admin can create new users."""
        data = {
            'username': 'newuser',
            'email': 'new@example.com',
            'password': 'password123'
        }
        response = staff_client.post('/api/users/', data)
        assert response.status_code == status.HTTP_201_CREATED
        assert User.objects.filter(username='newuser').exists()
    
    def test_regular_user_cannot_create_user(self, authenticated_client):
        """Test regular users cannot create users."""
        data = {
            'username': 'hacker',
            'email': 'hacker@example.com',
            'password': 'password123'
        }
        response = authenticated_client.post('/api/users/', data)
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_admin_can_update_user(self, staff_client, another_user):
        """Test admin can update user details."""
        data = {'first_name': 'Updated Name'}
        response = staff_client.patch(f'/api/users/{another_user.id}/', data)
        assert response.status_code == status.HTTP_200_OK
        another_user.refresh_from_db()
        assert another_user.first_name == 'Updated Name'
    
    def test_regular_user_cannot_update_user(self, authenticated_client, another_user):
        """Test regular users cannot update other users."""
        data = {'first_name': 'Hacked Name'}
        response = authenticated_client.patch(f'/api/users/{another_user.id}/', data)
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_admin_can_delete_user(self, staff_client, another_user):
        """Test admin can delete users."""
        user_id = another_user.id
        response = staff_client.delete(f'/api/users/{user_id}/')
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not User.objects.filter(id=user_id).exists()
    
    def test_regular_user_cannot_delete_user(self, authenticated_client, another_user):
        """Test regular users cannot delete users."""
        response = authenticated_client.delete(f'/api/users/{another_user.id}/')
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_auth_user_endpoint_returns_admin_flags(self, staff_client, staff_user):
        """Test that staff users have proper flags in auth endpoint."""
        response = staff_client.get('/api/auth/user/')
        assert response.status_code == status.HTTP_200_OK
        assert response.data.get('is_staff') is True
        # Note: staff_user is not necessarily a superuser
        assert 'is_superuser' in response.data
