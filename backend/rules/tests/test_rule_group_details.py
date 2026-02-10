"""
Tests for rule group detail API and individual rule toggling
"""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from clients.models import CorporateClient
from rules.data.models import Rule, RuleGroup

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
        description='This is a test rule group for validation',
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
class TestRuleGroupDetailsAPI:
    """Test the rule group detail API endpoint"""
    
    def test_get_rule_group_with_rules(self, api_client, test_user, test_rule_group, test_rules):
        """Test fetching rule group with nested rules"""
        api_client.force_authenticate(user=test_user)
        
        response = api_client.get(f'/api/rules/rule_groups/{test_rule_group.id}/with_rules/')
        
        assert response.status_code == 200
        data = response.data
        
        # Check group fields
        assert data['name'] == 'Test Rule Group'
        assert data['description'] == 'This is a test rule group for validation'
        assert data['is_active'] is True
        
        # Check nested rules
        assert 'rules' in data
        assert len(data['rules']) == 3
        
        # Verify rule details
        for i, rule_data in enumerate(data['rules']):
            assert rule_data['name'] == f'Test Rule {i+1}'
            assert rule_data['description'] == f'Description for rule {i+1}'
            assert rule_data['is_active'] is True
            assert rule_data['order'] == i
    
    def test_get_rule_group_without_authentication(self, api_client, test_rule_group):
        """Test that unauthenticated requests are rejected"""
        response = api_client.get(f'/api/rules/rule_groups/{test_rule_group.id}/with_rules/')
        assert response.status_code == 401
    
    def test_get_nonexistent_rule_group(self, api_client, test_user):
        """Test fetching a non-existent rule group"""
        api_client.force_authenticate(user=test_user)
        response = api_client.get('/rules/rule_groups/99999/with_rules/')
        assert response.status_code == 404


@pytest.mark.django_db
class TestRuleGroupDetailSerializer:
    """Test the RuleGroupDetailSerializer"""
    
    def test_serializer_includes_all_rules(self, test_rule_group, test_rules):
        """Test that serializer includes all rules in the group"""
        from rules.interface.serializers import RuleGroupDetailSerializer
        
        serializer = RuleGroupDetailSerializer(test_rule_group)
        data = serializer.data
        
        assert 'rules' in data
        assert len(data['rules']) == 3
        
        # Check that all rule IDs are present
        rule_ids = [rule['id'] for rule in data['rules']]
        expected_ids = [rule.id for rule in test_rules]
        assert set(rule_ids) == set(expected_ids)
    
    def test_serializer_with_inactive_rules(self, test_rule_group, test_rules):
        """Test serializer includes inactive rules as well"""
        from rules.interface.serializers import RuleGroupDetailSerializer
        
        # Mark one rule as inactive
        test_rules[1].is_active = False
        test_rules[1].save()
        
        serializer = RuleGroupDetailSerializer(test_rule_group)
        data = serializer.data
        
        # Should still include all rules, including inactive ones
        assert len(data['rules']) == 3
        
        # Check that inactive flag is properly serialized
        inactive_rule = next(r for r in data['rules'] if r['id'] == test_rules[1].id)
        assert inactive_rule['is_active'] is False
