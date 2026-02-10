import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from django.contrib.auth import get_user_model

User = get_user_model()

@pytest.mark.django_db
class TestUserManagementAPI:
    def setup_method(self):
        self.client = APIClient()
        self.admin = User.objects.create_superuser(username='admin', password='password')
        self.user = User.objects.create_user(username='user', password='password')

    def test_list_users_admin(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('user-list')
        response = self.client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 2

    def test_create_user_admin(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('user-list')
        data = {
            "username": "newuser",
            "email": "new@example.com",
            "password": "newpassword123"
        }
        response = self.client.post(url, data)
        assert response.status_code == status.HTTP_201_CREATED
        assert User.objects.filter(username="newuser").exists()

    def test_list_users_forbidden_for_non_admin(self):
        self.client.force_authenticate(user=self.user)
        url = reverse('user-list')
        response = self.client.get(url)
        assert response.status_code == status.HTTP_403_FORBIDDEN
