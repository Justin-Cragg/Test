import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from clients.models import CorporateClient, Scheme
from django.contrib.auth import get_user_model

User = get_user_model()

@pytest.mark.django_db
class TestSchemeAPI:
    def setup_method(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='testuser', password='password')
        self.admin = User.objects.create_superuser(username='admin', password='password')
        self.corp_client = CorporateClient.objects.create(name="Test Client")
        self.corp_client.users.add(self.user)

    def test_create_scheme_admin(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('scheme-list')
        data = {
            "client": self.corp_client.id,
            "scheme_id": "12345",
            "name": "Test Scheme",
            "grouping": "Test Group"
        }
        response = self.client.post(url, data)
        assert response.status_code == status.HTTP_201_CREATED
        assert Scheme.objects.count() == 1

    def test_list_schemes_user(self):
        Scheme.objects.create(client=self.corp_client, scheme_id="123", name="S1")
        other_client = CorporateClient.objects.create(name="Other Client")
        Scheme.objects.create(client=other_client, scheme_id="456", name="S2")

        self.client.force_authenticate(user=self.user)
        url = reverse('scheme-list')
        response = self.client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1
        assert response.data[0]['scheme_id'] == "123"
