import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from datetime import date, timedelta
from clients.models import CorporateClient
from cleanser.models import CleanseRun
from users.models import CustomUser

@pytest.mark.django_db
class TestDownloadView:
    def setup_method(self):
        self.client = APIClient()
        self.user = CustomUser.objects.create_user(
            username='testuser', 
            password='testpassword',
            email='test@example.com'
        )
        self.corporate_client = CorporateClient.objects.create(
            name="Test Client"
        )
        self.user.corporate_clients.add(self.corporate_client)
        self.client.force_authenticate(user=self.user)
        
        self.run = CleanseRun.objects.create(
            client=self.corporate_client,
            dataset_type="job",
            start_date=date.today(),
            end_date=date.today(),
            status="completed"
        )
        
        # Need to ensure dataset_type matches
        # The view defaults to 'Jobs' if not specified

    def test_download_single_run_xlsx(self):
        url = reverse('download', args=[self.corporate_client.id])
        response = self.client.get(url, {'run_id': self.run.id, 'type': 'Jobs'})
        
        assert response.status_code == status.HTTP_200_OK
        assert response['Content-Type'] == 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        assert '.xlsx"' in response['Content-Disposition']

    def test_download_aggregated_run_xlsx(self):
        url = reverse('download', args=[self.corporate_client.id])
        start_date = date.today() - timedelta(days=1)
        end_date = date.today() + timedelta(days=1)
        
        response = self.client.get(url, {
            'start_date': start_date.strftime('%Y-%m-%d'),
            'end_date': end_date.strftime('%Y-%m-%d'),
            'type': 'Jobs'
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert response['Content-Type'] == 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        assert '.xlsx"' in response['Content-Disposition']

    def test_permission_denied_for_unauthorized_client(self):
        other_client = CorporateClient.objects.create(name="Other Client")
        url = reverse('download', args=[other_client.id])
        response = self.client.get(url)
        assert response.status_code == status.HTTP_403_FORBIDDEN
