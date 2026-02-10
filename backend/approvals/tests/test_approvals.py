"""
Tests for the Approvals module.
"""
import pytest
from datetime import date, timedelta
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework import status

from users.models import CustomUser
from clients.models import CorporateClient
from jobs.models import Job, ConciergeItem
from approvals.models import ApprovalPeriod, ApprovalSubmission


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def admin_user(db):
    user = CustomUser.objects.create_user(
        username='admin_test',
        email='admin@test.com',
        password='testpassword123',
        is_staff=True
    )
    return user


@pytest.fixture
def regular_user(db):
    user = CustomUser.objects.create_user(
        username='regular_test',
        email='regular@test.com',
        password='testpassword123',
        is_staff=False
    )
    return user


@pytest.fixture
def client_corp(db):
    return CorporateClient.objects.create(name='Test Corporation')


@pytest.fixture
def sample_concierge_item(db, client_corp):
    return ConciergeItem.objects.create(
        client=client_corp,
        summary_id='SUM001',
        concierge_item_id='CI001',
        task_id='TASK001',
        scheme_id='SCHEME001',
        scheme_name='Test Scheme',
        concierge_item_created_time_est='2024-01-15',
        raw_data={'field1': 'value1'},
        is_cleansed=True,
        is_approved=False
    )


@pytest.mark.django_db
class TestApprovalPeriodModel:
    """Tests for the ApprovalPeriod model."""
    
    def test_create_approval_period(self, client_corp, admin_user):
        """Test creating an approval period."""
        period = ApprovalPeriod.objects.create(
            client=client_corp,
            dataset_type='concierge',
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            status='open',
            created_by=admin_user
        )
        
        assert period.id is not None
        assert period.client == client_corp
        assert period.dataset_type == 'concierge'
        assert period.status == 'open'
        assert period.is_locked is False
        assert period.can_be_modified is True
    
    def test_locked_period_properties(self, client_corp, admin_user):
        """Test that locked periods have correct properties."""
        period = ApprovalPeriod.objects.create(
            client=client_corp,
            dataset_type='concierge',
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            status='locked',
            locked_by=admin_user,
            locked_at=timezone.now(),
            created_by=admin_user
        )
        
        assert period.is_locked is True
        assert period.can_be_modified is False
    
    def test_period_str_representation(self, client_corp, admin_user):
        """Test string representation of ApprovalPeriod."""
        period = ApprovalPeriod.objects.create(
            client=client_corp,
            dataset_type='concierge',
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            status='open',
            created_by=admin_user
        )
        
        expected = f"{client_corp.name} - concierge - 2024-01-01 to 2024-01-31 (open)"
        assert str(period) == expected


@pytest.mark.django_db
class TestApprovalPeriodsListView:
    """Tests for ApprovalPeriodsListView."""
    
    def test_list_periods_admin(self, api_client, admin_user, client_corp):
        """Admin can list approval periods."""
        ApprovalPeriod.objects.create(
            client=client_corp,
            dataset_type='concierge',
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            status='open',
            created_by=admin_user
        )
        
        api_client.force_authenticate(user=admin_user)
        response = api_client.get('/api/approvals/periods/')
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1
    
    def test_list_periods_non_admin_forbidden(self, api_client, regular_user):
        """Non-admin users cannot access approval periods."""
        api_client.force_authenticate(user=regular_user)
        response = api_client.get('/api/approvals/periods/')
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_list_periods_unauthenticated(self, api_client):
        """Unauthenticated users cannot access approval periods."""
        response = api_client.get('/api/approvals/periods/')
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_create_period(self, api_client, admin_user, client_corp):
        """Admin can create an approval period."""
        api_client.force_authenticate(user=admin_user)
        
        response = api_client.post('/api/approvals/periods/', {
            'client': client_corp.id,
            'dataset_type': 'concierge',
            'start_date': '2024-01-01',
            'end_date': '2024-01-31'
        })
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['client'] == client_corp.id
        assert response.data['status'] == 'open'
    
    def test_create_period_invalid_dates(self, api_client, admin_user, client_corp):
        """Cannot create period with end_date before start_date."""
        api_client.force_authenticate(user=admin_user)
        
        response = api_client.post('/api/approvals/periods/', {
            'client': client_corp.id,
            'dataset_type': 'concierge',
            'start_date': '2024-01-31',
            'end_date': '2024-01-01'
        })
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestLockPeriodView:
    """Tests for LockPeriodView."""
    
    def test_lock_period(self, api_client, admin_user, client_corp):
        """Admin can lock a period."""
        api_client.force_authenticate(user=admin_user)
        
        response = api_client.post('/api/approvals/lock/', {
            'client_id': client_corp.id,
            'dataset_type': 'concierge',
            'start_date': '2024-01-01',
            'end_date': '2024-01-31',
            'lock_reason': 'End of month processing'
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['status'] == 'locked'
        assert response.data['lock_reason'] == 'End of month processing'
    
    def test_cannot_lock_overlapping_period(self, api_client, admin_user, client_corp):
        """Cannot lock a period that overlaps with an existing locked period."""
        # Create a locked period first
        ApprovalPeriod.objects.create(
            client=client_corp,
            dataset_type='concierge',
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            status='locked',
            locked_by=admin_user,
            locked_at=timezone.now(),
            created_by=admin_user
        )
        
        api_client.force_authenticate(user=admin_user)
        
        # Try to lock an overlapping period
        response = api_client.post('/api/approvals/lock/', {
            'client_id': client_corp.id,
            'dataset_type': 'concierge',
            'start_date': '2024-01-15',
            'end_date': '2024-02-15'
        })
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestUnlockPeriodView:
    """Tests for UnlockPeriodView."""
    
    def test_unlock_period(self, api_client, admin_user, client_corp):
        """Admin can unlock a locked period."""
        period = ApprovalPeriod.objects.create(
            client=client_corp,
            dataset_type='concierge',
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            status='locked',
            locked_by=admin_user,
            locked_at=timezone.now(),
            created_by=admin_user
        )
        
        api_client.force_authenticate(user=admin_user)
        
        response = api_client.post('/api/approvals/unlock/', {
            'period_id': period.id
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['status'] == 'open'
    
    def test_cannot_unlock_submitted_period(self, api_client, admin_user, client_corp):
        """Cannot unlock a period that has been submitted."""
        period = ApprovalPeriod.objects.create(
            client=client_corp,
            dataset_type='concierge',
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            status='submitted',
            locked_by=admin_user,
            locked_at=timezone.now(),
            submitted_by=admin_user,
            submitted_at=timezone.now(),
            created_by=admin_user
        )
        
        api_client.force_authenticate(user=admin_user)
        
        response = api_client.post('/api/approvals/unlock/', {
            'period_id': period.id
        })
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestSubmitPeriodView:
    """Tests for SubmitPeriodView."""
    
    def test_submit_period(self, api_client, admin_user, client_corp, sample_concierge_item):
        """Admin can submit a locked period."""
        period = ApprovalPeriod.objects.create(
            client=client_corp,
            dataset_type='concierge',
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            status='locked',
            locked_by=admin_user,
            locked_at=timezone.now(),
            created_by=admin_user
        )
        
        api_client.force_authenticate(user=admin_user)
        
        response = api_client.post('/api/approvals/submit/', {
            'period_id': period.id,
            'submission_notes': 'Ready for client review',
            'generate_export': False
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['period']['status'] == 'submitted'
        assert 'submission' in response.data
    
    def test_cannot_submit_open_period(self, api_client, admin_user, client_corp):
        """Cannot submit a period that is not locked."""
        period = ApprovalPeriod.objects.create(
            client=client_corp,
            dataset_type='concierge',
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            status='open',
            created_by=admin_user
        )
        
        api_client.force_authenticate(user=admin_user)
        
        response = api_client.post('/api/approvals/submit/', {
            'period_id': period.id
        })
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestApprovePeriodView:
    """Tests for ApprovePeriodView."""
    
    def test_approve_period(self, api_client, admin_user, client_corp):
        """Admin can approve a submitted period."""
        period = ApprovalPeriod.objects.create(
            client=client_corp,
            dataset_type='concierge',
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            status='submitted',
            locked_by=admin_user,
            locked_at=timezone.now(),
            submitted_by=admin_user,
            submitted_at=timezone.now(),
            created_by=admin_user
        )
        
        api_client.force_authenticate(user=admin_user)
        
        response = api_client.post('/api/approvals/approve/', {
            'period_id': period.id,
            'approval_notes': 'Client confirmed'
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['status'] == 'approved'
    
    def test_cannot_approve_locked_period(self, api_client, admin_user, client_corp):
        """Cannot approve a period that is only locked (not submitted)."""
        period = ApprovalPeriod.objects.create(
            client=client_corp,
            dataset_type='concierge',
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            status='locked',
            locked_by=admin_user,
            locked_at=timezone.now(),
            created_by=admin_user
        )
        
        api_client.force_authenticate(user=admin_user)
        
        response = api_client.post('/api/approvals/approve/', {
            'period_id': period.id
        })
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestApprovalDashboardView:
    """Tests for ApprovalDashboardView."""
    
    def test_get_dashboard(self, api_client, admin_user, client_corp, sample_concierge_item):
        """Admin can get dashboard data."""
        api_client.force_authenticate(user=admin_user)
        
        response = api_client.get('/api/approvals/dashboard/', {
            'client_id': client_corp.id,
            'type': 'concierge',
            'start_date': '2024-01-01',
            'end_date': '2024-01-31'
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert 'total_items' in response.data
        assert 'cleansed_items' in response.data
        assert 'warnings' in response.data
    
    def test_dashboard_missing_params(self, api_client, admin_user, client_corp):
        """Dashboard requires all parameters."""
        api_client.force_authenticate(user=admin_user)
        
        # Missing dates should return 400
        response = api_client.get('/api/approvals/dashboard/', {
            'client_id': client_corp.id,
            'type': 'concierge'
        })
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestCheckPeriodLockedView:
    """Tests for CheckPeriodLockedView."""
    
    def test_check_unlocked_period(self, api_client, admin_user, client_corp):
        """Returns is_locked=False when no locked period exists."""
        api_client.force_authenticate(user=admin_user)
        
        response = api_client.get('/api/approvals/check-locked/', {
            'client_id': client_corp.id,
            'type': 'concierge',
            'start_date': '2024-01-01',
            'end_date': '2024-01-31'
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['is_locked'] is False
    
    def test_check_locked_period(self, api_client, admin_user, client_corp):
        """Returns is_locked=True when a locked period exists."""
        ApprovalPeriod.objects.create(
            client=client_corp,
            dataset_type='concierge',
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            status='locked',
            locked_by=admin_user,
            locked_at=timezone.now(),
            created_by=admin_user
        )
        
        api_client.force_authenticate(user=admin_user)
        
        response = api_client.get('/api/approvals/check-locked/', {
            'client_id': client_corp.id,
            'type': 'concierge',
            'start_date': '2024-01-15',
            'end_date': '2024-01-20'
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['is_locked'] is True
        assert response.data['period'] is not None


@pytest.mark.django_db
class TestApprovalSubmissionModel:
    """Tests for the ApprovalSubmission model."""
    
    def test_create_submission(self, client_corp, admin_user):
        """Test creating an approval submission."""
        period = ApprovalPeriod.objects.create(
            client=client_corp,
            dataset_type='concierge',
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            status='locked',
            locked_by=admin_user,
            locked_at=timezone.now(),
            created_by=admin_user
        )
        
        submission = ApprovalSubmission.objects.create(
            approval_period=period,
            total_items=100,
            cleansed_items=80,
            deleted_items=5,
            committed_items=75,
            uncommitted_items=25,
            stats_by_rule_type={'standard': 50, 'ai': 30},
            stats_by_action={'update': 40, 'delete': 5},
            notes='Test submission',
            created_by=admin_user
        )
        
        assert submission.id is not None
        assert submission.total_items == 100
        assert submission.approval_period == period
