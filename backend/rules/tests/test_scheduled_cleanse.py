"""
Tests for scheduled cleanse functionality.

Tests cover:
- Model creation and relationships
- API endpoints for CRUD operations
- Scheduled cleanse service triggering
- Integration with upload and ingestion
"""
import pytest
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from unittest.mock import patch, MagicMock

from rules.models import (
    Rule, 
    RuleGroup, 
    ScheduledCleanse, 
    ScheduledCleanseRuleGroup,
    ScheduledCleanseDisabledRule,
    ScheduledCleanseRun
)
from rules.domain.scheduled_cleanse_service import ScheduledCleanseService
from clients.models import CorporateClient
from cleanser.models import CleanseRun

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user(db):
    return User.objects.create_user(
        username='testuser',
        email='test@example.com',
        password='testpass123'
    )


@pytest.fixture
def admin_user(db):
    return User.objects.create_superuser(
        username='admin',
        email='admin@example.com',
        password='adminpass123'
    )


@pytest.fixture
def client_obj(db, user):
    client = CorporateClient.objects.create(name='Test Client')
    client.users.add(user)
    return client


@pytest.fixture
def rule_group(db, client_obj, user):
    return RuleGroup.objects.create(
        client=client_obj,
        name='Test Rule Group',
        description='A test rule group',
        is_active=True,
        created_by=user
    )


@pytest.fixture
def rule(db, client_obj, rule_group):
    return Rule.objects.create(
        client=client_obj,
        group=rule_group,
        name='Test Rule',
        description='A test rule',
        rule_type='STANDARD',
        conditions={'field': 'status', 'operator': 'equals', 'value': 'done'},
        action={'type': 'highlight', 'color': 'yellow'},
        is_active=True
    )


@pytest.fixture
def scheduled_cleanse(db, client_obj, user):
    return ScheduledCleanse.objects.create(
        client=client_obj,
        name='Test Scheduled Cleanse',
        dataset_type='job',
        is_enabled=True,
        created_by=user
    )


# Model Tests
class TestScheduledCleanseModel:
    """Tests for ScheduledCleanse model."""
    
    def test_create_scheduled_cleanse(self, db, client_obj, user):
        """Test creating a scheduled cleanse."""
        sc = ScheduledCleanse.objects.create(
            client=client_obj,
            name='Job Schedule',
            dataset_type='job',
            is_enabled=True,
            created_by=user
        )
        assert sc.id is not None
        assert sc.client == client_obj
        assert sc.dataset_type == 'job'
        assert sc.is_enabled == True
    
    def test_unique_client_dataset_type(self, db, client_obj, user):
        """Test that client + dataset_type combination is unique."""
        ScheduledCleanse.objects.create(
            client=client_obj,
            name='Job Schedule',
            dataset_type='job',
            created_by=user
        )
        
        with pytest.raises(Exception):  # IntegrityError
            ScheduledCleanse.objects.create(
                client=client_obj,
                name='Another Job Schedule',
                dataset_type='job',
                created_by=user
            )
    
    def test_str_representation(self, scheduled_cleanse):
        """Test string representation."""
        expected = f"{scheduled_cleanse.client.name} - Jobs Scheduled Cleanse"
        assert str(scheduled_cleanse) == expected


class TestScheduledCleanseRuleGroupModel:
    """Tests for ScheduledCleanseRuleGroup model."""
    
    def test_create_rule_group_config(self, db, scheduled_cleanse, rule_group):
        """Test creating a rule group configuration."""
        config = ScheduledCleanseRuleGroup.objects.create(
            scheduled_cleanse=scheduled_cleanse,
            rule_group=rule_group,
            order=0,
            is_enabled=True
        )
        assert config.id is not None
        assert config.scheduled_cleanse == scheduled_cleanse
        assert config.rule_group == rule_group
    
    def test_ordering(self, db, scheduled_cleanse, client_obj, user):
        """Test that rule group configs are ordered correctly."""
        rg1 = RuleGroup.objects.create(client=client_obj, name='Group 1', created_by=user)
        rg2 = RuleGroup.objects.create(client=client_obj, name='Group 2', created_by=user)
        
        ScheduledCleanseRuleGroup.objects.create(
            scheduled_cleanse=scheduled_cleanse,
            rule_group=rg2,
            order=1
        )
        ScheduledCleanseRuleGroup.objects.create(
            scheduled_cleanse=scheduled_cleanse,
            rule_group=rg1,
            order=0
        )
        
        configs = list(scheduled_cleanse.rule_group_configs.all())
        assert configs[0].rule_group == rg1
        assert configs[1].rule_group == rg2


class TestScheduledCleanseDisabledRuleModel:
    """Tests for ScheduledCleanseDisabledRule model."""
    
    def test_disable_rule(self, db, scheduled_cleanse, rule_group, rule):
        """Test disabling a specific rule."""
        config = ScheduledCleanseRuleGroup.objects.create(
            scheduled_cleanse=scheduled_cleanse,
            rule_group=rule_group
        )
        
        disabled = ScheduledCleanseDisabledRule.objects.create(
            rule_group_config=config,
            rule=rule
        )
        
        assert disabled.id is not None
        assert disabled.rule == rule
        assert disabled.rule_group_config == config


# API Tests
@pytest.mark.django_db
class TestScheduledCleanseAPI:
    """Tests for ScheduledCleanse API endpoints."""
    
    def test_list_scheduled_cleanses(self, api_client, user, client_obj, scheduled_cleanse):
        """Test listing scheduled cleanses."""
        api_client.force_authenticate(user=user)
        
        response = api_client.get('/api/rules/scheduled_cleanses/')
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 1
    
    def test_get_for_client(self, api_client, user, client_obj, scheduled_cleanse):
        """Test getting scheduled cleanses for a specific client."""
        api_client.force_authenticate(user=user)
        
        response = api_client.get(
            '/api/rules/scheduled_cleanses/for_client/',
            {'client_id': client_obj.id}
        )
        assert response.status_code == status.HTTP_200_OK
    
    def test_create_scheduled_cleanse(self, api_client, user, client_obj, rule_group):
        """Test creating a new scheduled cleanse."""
        api_client.force_authenticate(user=user)
        
        # First delete any existing for this client/type
        ScheduledCleanse.objects.filter(
            client=client_obj, 
            dataset_type='concierge'
        ).delete()
        
        data = {
            'client': client_obj.id,
            'name': 'Concierge Schedule',
            'dataset_type': 'concierge',
            'is_enabled': False,
            'rule_groups': [
                {
                    'rule_group_id': rule_group.id,
                    'order': 0,
                    'is_enabled': True,
                    'disabled_rule_ids': []
                }
            ]
        }
        
        response = api_client.post(
            '/api/rules/scheduled_cleanses/',
            data,
            format='json'
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['dataset_type'] == 'concierge'
    
    def test_update_scheduled_cleanse(self, api_client, user, scheduled_cleanse):
        """Test updating a scheduled cleanse."""
        api_client.force_authenticate(user=user)
        
        data = {
            'client': scheduled_cleanse.client.id,
            'name': 'Updated Schedule',
            'dataset_type': 'job',
            'is_enabled': True
        }
        
        response = api_client.put(
            f'/api/rules/scheduled_cleanses/{scheduled_cleanse.id}/',
            data,
            format='json'
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.data['name'] == 'Updated Schedule'
    
    def test_toggle_enabled(self, api_client, user, scheduled_cleanse):
        """Test toggling enabled status."""
        api_client.force_authenticate(user=user)
        
        original_status = scheduled_cleanse.is_enabled
        
        response = api_client.post(
            f'/api/rules/scheduled_cleanses/{scheduled_cleanse.id}/toggle/'
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.data['is_enabled'] != original_status
    
    def test_delete_scheduled_cleanse(self, api_client, user, scheduled_cleanse):
        """Test deleting a scheduled cleanse."""
        api_client.force_authenticate(user=user)
        sc_id = scheduled_cleanse.id
        
        response = api_client.delete(f'/api/rules/scheduled_cleanses/{sc_id}/')
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not ScheduledCleanse.objects.filter(id=sc_id).exists()
    
    def test_unauthorized_access(self, api_client, client_obj):
        """Test that unauthenticated requests are rejected."""
        response = api_client.get('/api/rules/scheduled_cleanses/')
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


# Service Tests
@pytest.mark.django_db
class TestScheduledCleanseService:
    """Tests for ScheduledCleanseService."""
    
    @patch('rules.domain.scheduled_cleanse_service.cleanse_dataset_task.delay')
    def test_trigger_scheduled_cleanse(self, mock_task, client_obj, scheduled_cleanse, rule_group, rule):
        """Test triggering a scheduled cleanse."""
        # Set up rule group config
        ScheduledCleanseRuleGroup.objects.create(
            scheduled_cleanse=scheduled_cleanse,
            rule_group=rule_group,
            order=0,
            is_enabled=True
        )
        
        service = ScheduledCleanseService()
        run = service.trigger_scheduled_cleanse(
            client=client_obj,
            dataset_type='job',
            trigger_type='manual_upload',
            trigger_details={'filename': 'test.csv'}
        )
        
        assert run is not None
        assert run.status == 'running'
        assert run.trigger_type == 'manual_upload'
        mock_task.assert_called_once()
    
    def test_no_trigger_when_disabled(self, client_obj, user):
        """Test that disabled schedules don't trigger."""
        sc = ScheduledCleanse.objects.create(
            client=client_obj,
            dataset_type='job',
            is_enabled=False,
            created_by=user
        )
        
        service = ScheduledCleanseService()
        run = service.trigger_scheduled_cleanse(
            client=client_obj,
            dataset_type='job',
            trigger_type='manual_upload'
        )
        
        assert run is None
    
    def test_no_trigger_without_rule_groups(self, client_obj, scheduled_cleanse):
        """Test that schedules without rule groups don't trigger."""
        service = ScheduledCleanseService()
        run = service.trigger_scheduled_cleanse(
            client=client_obj,
            dataset_type='job',
            trigger_type='manual_upload'
        )
        
        assert run is None
    
    @patch('rules.domain.scheduled_cleanse_service.cleanse_dataset_task.delay')
    def test_trigger_for_multiple_clients(self, mock_task, db, user):
        """Test triggering for multiple clients."""
        client1 = CorporateClient.objects.create(name='Client 1')
        client2 = CorporateClient.objects.create(name='Client 2')
        
        rg1 = RuleGroup.objects.create(client=client1, name='RG1', created_by=user)
        rg2 = RuleGroup.objects.create(client=client2, name='RG2', created_by=user)
        
        sc1 = ScheduledCleanse.objects.create(
            client=client1,
            dataset_type='job',
            is_enabled=True,
            created_by=user
        )
        ScheduledCleanseRuleGroup.objects.create(
            scheduled_cleanse=sc1,
            rule_group=rg1
        )
        
        sc2 = ScheduledCleanse.objects.create(
            client=client2,
            dataset_type='job',
            is_enabled=True,
            created_by=user
        )
        ScheduledCleanseRuleGroup.objects.create(
            scheduled_cleanse=sc2,
            rule_group=rg2
        )
        
        service = ScheduledCleanseService()
        runs = service.trigger_for_clients(
            client_ids=[client1.id, client2.id],
            dataset_type='job',
            trigger_type='snowflake_ingestion'
        )
        
        assert len(runs) == 2
        assert mock_task.call_count == 2


@pytest.mark.django_db
class TestScheduledCleanseRunAPI:
    """Tests for ScheduledCleanseRun API endpoints."""
    
    def test_list_runs(self, api_client, user, scheduled_cleanse):
        """Test listing scheduled cleanse runs."""
        api_client.force_authenticate(user=user)
        
        # Create a run
        ScheduledCleanseRun.objects.create(
            scheduled_cleanse=scheduled_cleanse,
            status='completed',
            trigger_type='manual_upload'
        )
        
        response = api_client.get('/api/rules/scheduled_cleanse_runs/')
        assert response.status_code == status.HTTP_200_OK
    
    def test_filter_runs_by_client(self, api_client, user, client_obj, scheduled_cleanse):
        """Test filtering runs by client."""
        api_client.force_authenticate(user=user)
        
        ScheduledCleanseRun.objects.create(
            scheduled_cleanse=scheduled_cleanse,
            status='completed',
            trigger_type='manual_upload'
        )
        
        response = api_client.get(
            '/api/rules/scheduled_cleanse_runs/',
            {'client_id': client_obj.id}
        )
        assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
class TestScheduledCleanseWithItemIds:
    """Tests for scheduled cleanse with specific item IDs."""
    
    @patch('rules.domain.scheduled_cleanse_service.cleanse_dataset_task.delay')
    def test_trigger_with_item_ids(self, mock_task, client_obj, scheduled_cleanse, rule_group, rule):
        """Test that item_ids are correctly passed to the cleanse task."""
        # Set up rule group config
        ScheduledCleanseRuleGroup.objects.create(
            scheduled_cleanse=scheduled_cleanse,
            rule_group=rule_group,
            order=0,
            is_enabled=True
        )
        
        # Simulate item IDs from an upload
        item_ids = ['JOB001', 'JOB002', 'JOB003']
        
        service = ScheduledCleanseService()
        run = service.trigger_scheduled_cleanse(
            client=client_obj,
            dataset_type='job',
            trigger_type='manual_upload',
            trigger_details={'filename': 'test.csv', 'records_imported': 3},
            item_ids=item_ids
        )
        
        assert run is not None
        assert run.status == 'running'
        
        # Verify the task was called with the item_ids
        mock_task.assert_called_once()
        call_kwargs = mock_task.call_args.kwargs
        assert call_kwargs['job_ids'] == item_ids
        assert call_kwargs['client_id'] == client_obj.id
        assert call_kwargs['dataset_type'] == 'job'
    
    @patch('rules.domain.scheduled_cleanse_service.cleanse_dataset_task.delay')
    def test_trigger_without_item_ids_uses_dates(self, mock_task, client_obj, scheduled_cleanse, rule_group, rule):
        """Test that when no item_ids are provided, dates are set."""
        # Set up rule group config
        ScheduledCleanseRuleGroup.objects.create(
            scheduled_cleanse=scheduled_cleanse,
            rule_group=rule_group,
            order=0,
            is_enabled=True
        )
        
        service = ScheduledCleanseService()
        run = service.trigger_scheduled_cleanse(
            client=client_obj,
            dataset_type='job',
            trigger_type='manual_upload',
            trigger_details={'filename': 'test.csv'}
        )
        
        assert run is not None
        
        # Verify the task was called without specific item_ids
        mock_task.assert_called_once()
        call_kwargs = mock_task.call_args.kwargs
        assert call_kwargs['job_ids'] is None
        # Dates should be set (defaulting to today)
        assert call_kwargs['start_date'] is not None
        assert call_kwargs['end_date'] is not None
    
    @patch('rules.domain.scheduled_cleanse_service.cleanse_dataset_task.delay')
    def test_trigger_with_empty_item_ids_uses_dates(self, mock_task, client_obj, scheduled_cleanse, rule_group, rule):
        """Test that empty item_ids list is treated as no specific items."""
        # Set up rule group config
        ScheduledCleanseRuleGroup.objects.create(
            scheduled_cleanse=scheduled_cleanse,
            rule_group=rule_group,
            order=0,
            is_enabled=True
        )
        
        service = ScheduledCleanseService()
        run = service.trigger_scheduled_cleanse(
            client=client_obj,
            dataset_type='job',
            trigger_type='manual_upload',
            trigger_details={'filename': 'test.csv'},
            item_ids=[]  # Empty list
        )
        
        assert run is not None
        
        # Verify the task was called with empty list
        mock_task.assert_called_once()
        call_kwargs = mock_task.call_args.kwargs
        assert call_kwargs['job_ids'] == []
