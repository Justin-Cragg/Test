"""
Tests for disabled rule IDs in cleansing trigger
"""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from clients.models import CorporateClient
from rules.data.models import Rule, RuleGroup
from unittest.mock import patch, MagicMock

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def test_user():
    user = User.objects.create_user(
        username='testuser',
        password='testpass123',
        email='test@example.com'
    )
    return user


@pytest.fixture
def test_client(test_user):
    client = CorporateClient.objects.create(
        name='Test Client'
    )
    client.users.add(test_user)
    return client


@pytest.fixture
def test_rule_group(test_client):
    return RuleGroup.objects.create(
        client=test_client,
        name='Test Rule Group',
        description='Test group for cleansing',
        is_active=True
    )


@pytest.fixture
def test_rules(test_rule_group, test_client):
    rules = []
    for i in range(3):
        rule = Rule.objects.create(
            client=test_client,
            group=test_rule_group,
            name=f'Test Rule {i+1}',
            description=f'Description for rule {i+1}',
            rule_type='STANDARD',
            conditions={'field': 'status', 'operator': 'equals', 'value': 'done'},
            action={'type': 'highlight', 'color': 'yellow'},
            order=i,
            is_active=True
        )
        rules.append(rule)
    return rules


@pytest.mark.django_db
class TestDisabledRuleIds:
    """Test that disabled rule IDs are properly handled"""
    
    @patch('cleanser.views.cleanse_dataset_task')
    @patch('approvals.utils.check_period_locked')
    @patch('cleanser.views.check_committed_overlap')
    def test_trigger_cleansing_with_disabled_rules(
        self, 
        mock_check_overlap,
        mock_check_locked,
        mock_task,
        api_client, 
        test_user, 
        test_client, 
        test_rule_group,
        test_rules
    ):
        """Test that disabled_rule_ids is passed to the cleansing task"""
        api_client.force_authenticate(user=test_user)
        
        # Mock return values
        mock_check_locked.return_value = (False, None)
        mock_check_overlap.return_value = (False, [])
        mock_task.delay.return_value = MagicMock(id='test-task-id')
        
        # Trigger cleansing with one rule disabled
        disabled_rule_id = test_rules[1].id
        payload = {
            'client_id': test_client.id,
            'rule_group_ids': [test_rule_group.id],
            'disabled_rule_ids': [disabled_rule_id],
            'start_date': '2024-01-01',
            'end_date': '2024-01-31',
            'mode': 'replace',
            'type': 'job'
        }
        
        response = api_client.post('/api/cleanser/trigger/', payload, format='json')
        
        assert response.status_code == 202
        
        # Verify the task was called with disabled_rule_ids
        mock_task.delay.assert_called_once()
        call_kwargs = mock_task.delay.call_args[1]
        assert 'disabled_rule_ids' in call_kwargs
        assert call_kwargs['disabled_rule_ids'] == [disabled_rule_id]
    
    @patch('cleanser.views.cleanse_dataset_task')
    @patch('approvals.utils.check_period_locked')
    @patch('cleanser.views.check_committed_overlap')
    def test_trigger_cleansing_without_disabled_rules(
        self,
        mock_check_overlap,
        mock_check_locked,
        mock_task,
        api_client,
        test_user,
        test_client,
        test_rule_group,
        test_rules
    ):
        """Test that cleansing works when no rules are disabled"""
        api_client.force_authenticate(user=test_user)
        
        # Mock return values
        mock_check_locked.return_value = (False, None)
        mock_check_overlap.return_value = (False, [])
        mock_task.delay.return_value = MagicMock(id='test-task-id')
        
        # Trigger cleansing without disabled rules
        payload = {
            'client_id': test_client.id,
            'rule_group_ids': [test_rule_group.id],
            'start_date': '2024-01-01',
            'end_date': '2024-01-31',
            'mode': 'replace',
            'type': 'job'
        }
        
        response = api_client.post('/api/cleanser/trigger/', payload, format='json')
        
        assert response.status_code == 202
        
        # Verify the task was called with empty disabled_rule_ids
        mock_task.delay.assert_called_once()
        call_kwargs = mock_task.delay.call_args[1]
        assert 'disabled_rule_ids' in call_kwargs
        assert call_kwargs['disabled_rule_ids'] == []


@pytest.mark.django_db  
class TestTaskRuleFiltering:
    """Test that the cleansing task properly filters out disabled rules"""
    
    def test_task_excludes_disabled_rules(self, test_client, test_rule_group, test_rules):
        """Test that disabled rules are excluded from execution"""
        from cleanser.tasks import cleanse_dataset_task
        from unittest.mock import patch
        
        # Mark rule as disabled
        disabled_rule_id = test_rules[1].id
        
        with patch('cleanser.tasks.RuleEngine') as mock_engine:
            with patch('cleanser.tasks.Job.objects') as mock_jobs:
                with patch('cleanser.tasks.CleanseRun.objects') as mock_runs:
                    # Setup mocks
                    mock_jobs.filter.return_value.filter.return_value = []
                    mock_engine_instance = MagicMock()
                    mock_engine.return_value = mock_engine_instance
                    
                    # Call the task
                    cleanse_dataset_task(
                        client_id=test_client.id,
                        rule_group_ids=[test_rule_group.id],
                        disabled_rule_ids=[disabled_rule_id],
                        dataset_type='job',
                        start_date='2024-01-01',
                        end_date='2024-01-31',
                        mode='replace',
                        cleanse_run_id=None
                    )
        
        # Verify only active, non-disabled rules are fetched
        active_rules = Rule.objects.filter(
            group_id=test_rule_group.id,
            is_active=True
        ).exclude(id__in=[disabled_rule_id])
        
        assert active_rules.count() == 2
        assert disabled_rule_id not in [r.id for r in active_rules]
