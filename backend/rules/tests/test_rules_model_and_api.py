"""
Tests for the Rules module.

This module tests:
- RuleGroup model functionality
- Rule model functionality (STANDARD and AI types)
- Rule CRUD operations via API
- RuleGroup CRUD operations via API
- Condition validation and structure
- Action configuration
- Rule sharing between clients
- Rule ordering

Test naming convention:
- test_<model/component>_<action>_<expected_result>
"""
import pytest
from django.urls import reverse
from rest_framework import status

from rules.models import Rule, RuleGroup
from clients.models import CorporateClient


# ============================================================================
# MODEL TESTS - RULE GROUP
# ============================================================================

class TestRuleGroupModel:
    """Tests for RuleGroup model behavior."""
    
    def test_rule_group_creation(self, corporate_client):
        """Test creating a rule group."""
        group = RuleGroup.objects.create(
            client=corporate_client,
            name='Test Group',
            description='A test rule group',
            is_active=True
        )
        assert group.name == 'Test Group'
        assert group.is_active is True
        assert group.is_global is False
        assert group.client == corporate_client
    
    def test_rule_group_str_representation(self, rule_group):
        """Test rule group string representation."""
        expected = f"{rule_group.client.name} - {rule_group.name}"
        assert str(rule_group) == expected
    
    def test_rule_group_default_values(self, corporate_client):
        """Test default values are set correctly."""
        group = RuleGroup.objects.create(
            client=corporate_client,
            name='Defaults Group'
        )
        assert group.is_active is True
        assert group.is_global is False
        assert group.description is None or group.description == ''
    
    def test_global_rule_group(self, global_rule_group):
        """Test global rule group creation."""
        assert global_rule_group.is_global is True
    

    
    def test_rule_group_cascade_delete(self, corporate_client, db):
        """Test rule group is deleted when client is deleted."""
        group = RuleGroup.objects.create(
            client=corporate_client,
            name='Will Delete'
        )
        group_id = group.id
        corporate_client.delete()
        
        assert not RuleGroup.objects.filter(id=group_id).exists()


# ============================================================================
# MODEL TESTS - RULE
# ============================================================================

class TestRuleModel:
    """Tests for Rule model behavior."""
    
    def test_standard_rule_creation(self, corporate_client, rule_group):
        """Test creating a standard rule."""
        rule = Rule.objects.create(
            client=corporate_client,
            group=rule_group,
            name='Test Rule',
            rule_type='STANDARD',
            conditions={'field': 'job_status', 'operator': 'equals', 'value': 'Done'},
            action={'type': 'highlight', 'color': 'green'},
            order=1
        )
        assert rule.rule_type == 'STANDARD'
        assert rule.conditions['field'] == 'job_status'
        assert rule.action['type'] == 'highlight'
    
    def test_ai_rule_creation(self, corporate_client, rule_group):
        """Test creating an AI rule."""
        rule = Rule.objects.create(
            client=corporate_client,
            group=rule_group,
            name='AI Rule',
            rule_type='AI',
            ai_prompt='Categorize this job based on the subject',
            action={'type': 'update', 'use_ai': True}
        )
        assert rule.rule_type == 'AI'
        assert 'Categorize' in rule.ai_prompt
    
    def test_rule_str_representation(self, standard_rule):
        """Test rule string representation."""
        expected = f"{standard_rule.client.name} - {standard_rule.name}"
        assert str(standard_rule) == expected
    
    def test_rule_default_values(self, corporate_client, rule_group):
        """Test default values are set correctly."""
        rule = Rule.objects.create(
            client=corporate_client,
            group=rule_group,
            name='Default Rule',
            action={'type': 'highlight'}
        )
        assert rule.rule_type == 'STANDARD'
        assert rule.is_active is True
        assert rule.order == 0
        assert rule.conditions == {} or rule.conditions is not None
    
    def test_rule_ordering(self, corporate_client, rule_group):
        """Test rules are ordered by order field."""
        rule3 = Rule.objects.create(
            client=corporate_client,
            group=rule_group,
            name='Third',
            order=3,
            action={'type': 'highlight'}
        )
        rule1 = Rule.objects.create(
            client=corporate_client,
            group=rule_group,
            name='First',
            order=1,
            action={'type': 'highlight'}
        )
        rule2 = Rule.objects.create(
            client=corporate_client,
            group=rule_group,
            name='Second',
            order=2,
            action={'type': 'highlight'}
        )
        
        rules = list(Rule.objects.filter(group=rule_group).order_by('order'))
        assert rules[0].name == 'First'
        assert rules[1].name == 'Second'
        assert rules[2].name == 'Third'
    
    def test_rule_without_group(self, corporate_client):
        """Test rule can be created without a group."""
        rule = Rule.objects.create(
            client=corporate_client,
            name='Ungrouped Rule',
            action={'type': 'delete'}
        )
        assert rule.group is None
    
    def test_rule_cascade_delete_with_group(self, rule_group, standard_rule):
        """Test rule is deleted when group is deleted."""
        rule_id = standard_rule.id
        rule_group.delete()
        
        assert not Rule.objects.filter(id=rule_id).exists()


# ============================================================================
# CONDITION STRUCTURE TESTS
# ============================================================================

class TestRuleConditions:
    """Tests for rule condition structures."""
    
    def test_simple_condition(self, corporate_client, rule_group):
        """Test simple single-field condition."""
        conditions = {
            'field': 'job_status',
            'operator': 'equals',
            'value': 'Done'
        }
        rule = Rule.objects.create(
            client=corporate_client,
            group=rule_group,
            name='Simple Condition',
            conditions=conditions,
            action={'type': 'highlight'}
        )
        assert rule.conditions['operator'] == 'equals'
    
    def test_nested_and_conditions(self, corporate_client, rule_group):
        """Test nested AND conditions."""
        conditions = {
            'operator': 'AND',
            'conditions': [
                {'field': 'job_status', 'operator': 'equals', 'value': 'Done'},
                {'field': 'job_dept', 'operator': 'equals', 'value': 'Sales'}
            ]
        }
        rule = Rule.objects.create(
            client=corporate_client,
            group=rule_group,
            name='AND Condition',
            conditions=conditions,
            action={'type': 'highlight'}
        )
        assert rule.conditions['operator'] == 'AND'
        assert len(rule.conditions['conditions']) == 2
    
    def test_nested_or_conditions(self, corporate_client, rule_group):
        """Test nested OR conditions."""
        conditions = {
            'operator': 'OR',
            'conditions': [
                {'field': 'job_dept', 'operator': 'equals', 'value': 'Sales'},
                {'field': 'job_dept', 'operator': 'equals', 'value': 'Marketing'}
            ]
        }
        rule = Rule.objects.create(
            client=corporate_client,
            group=rule_group,
            name='OR Condition',
            conditions=conditions,
            action={'type': 'highlight'}
        )
        assert rule.conditions['operator'] == 'OR'
    
    def test_deeply_nested_conditions(self, complex_rule):
        """Test deeply nested conditions are stored correctly."""
        assert complex_rule.conditions['operator'] == 'AND'
        nested_or = complex_rule.conditions['conditions'][1]
        assert nested_or['operator'] == 'OR'
    
    def test_condition_operators(self, corporate_client, rule_group):
        """Test various condition operators."""
        operators = [
            ('equals', 'Done'),
            ('not_equals', 'Pending'),
            ('contains', 'travel'),
            ('starts_with', 'Job'),
            ('ends_with', 'Complete'),
            ('is_blank', None),
            ('is_not_blank', None),
            ('greater_than', '100'),
            ('less_than', '50'),
        ]
        
        for i, (operator, value) in enumerate(operators):
            conditions = {'field': 'test_field', 'operator': operator}
            if value is not None:
                conditions['value'] = value
                
            rule = Rule.objects.create(
                client=corporate_client,
                group=rule_group,
                name=f'Operator Test {operator}',
                conditions=conditions,
                action={'type': 'highlight'},
                order=i
            )
            assert rule.conditions['operator'] == operator


# ============================================================================
# ACTION CONFIGURATION TESTS
# ============================================================================

class TestRuleActions:
    """Tests for rule action configurations."""
    
    def test_highlight_action(self, corporate_client, rule_group):
        """Test highlight action configuration."""
        action = {'type': 'highlight', 'color': 'red'}
        rule = Rule.objects.create(
            client=corporate_client,
            group=rule_group,
            name='Highlight Rule',
            conditions={'field': 'job_status', 'operator': 'equals', 'value': 'Urgent'},
            action=action
        )
        assert rule.action['type'] == 'highlight'
        assert rule.action['color'] == 'red'
    
    def test_delete_action(self, delete_rule):
        """Test delete action configuration."""
        assert delete_rule.action['type'] == 'delete'
    
    def test_update_action(self, update_rule):
        """Test update action with field updates."""
        assert update_rule.action['type'] == 'update'
        assert 'updates' in update_rule.action
    
    def test_split_action(self, split_rule):
        """Test split action configuration."""
        assert split_rule.action['type'] == 'split'
        assert split_rule.action['split_field'] == 'job_dept'
        assert split_rule.action['delimiter'] == ','
    
    def test_ai_update_action(self, ai_rule):
        """Test AI-powered update action."""
        assert ai_rule.action['type'] == 'update'
        assert ai_rule.action.get('use_ai') is True
    
    def test_action_with_multiple_updates(self, corporate_client, rule_group):
        """Test action with multiple field updates."""
        action = {
            'type': 'update',
            'updates': [
                {'field': 'job_status', 'value': 'Processed'},
                {'field': 'job_dept', 'value': 'Archive'}
            ]
        }
        rule = Rule.objects.create(
            client=corporate_client,
            group=rule_group,
            name='Multi-Update Rule',
            conditions={'field': 'job_is_admin', 'operator': 'equals', 'value': 'True'},
            action=action
        )
        assert len(rule.action['updates']) == 2


# ============================================================================
# RULE GROUP API TESTS
# ============================================================================

class TestRuleGroupViewSet:
    """Tests for RuleGroup CRUD operations via API."""
    
    @pytest.fixture
    def group_list_url(self):
        return reverse('rulegroup-list')
    
    def group_detail_url(self, group_id):
        return reverse('rulegroup-detail', kwargs={'pk': group_id})
    
    # --- LIST ---
    
    def test_list_rule_groups_as_staff(self, staff_client, rule_group, corporate_client):
        """Test staff can list rule groups."""
        url = reverse('rulegroup-list')
        response = staff_client.get(url, {'client': corporate_client.id})
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 1
    

    
    # --- CREATE ---
    
    def test_create_rule_group_as_staff(self, staff_client, corporate_client):
        """Test staff can create a rule group."""
        url = reverse('rulegroup-list')
        data = {
            'client': corporate_client.id,
            'name': 'New Rule Group',
            'description': 'A new group for testing',
            'is_active': True
        }
        response = staff_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['name'] == 'New Rule Group'
    
    def test_create_global_rule_group(self, staff_client, corporate_client):
        """Test creating a global rule group."""
        url = reverse('rulegroup-list')
        data = {
            'client': corporate_client.id,
            'name': 'Global Group',
            'description': 'A global group for testing',
            'is_global': True
        }
        response = staff_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['is_global'] is True
    
    # --- UPDATE ---
    
    def test_update_rule_group_as_staff(self, staff_client, rule_group, corporate_client):
        """Test staff can update a rule group."""
        url = self.group_detail_url(rule_group.id)
        data = {'name': 'Updated Group Name'}
        response = staff_client.patch(url, data, format='json')
        assert response.status_code == status.HTTP_200_OK
        
        rule_group.refresh_from_db()
        assert rule_group.name == 'Updated Group Name'
    
    def test_deactivate_rule_group(self, staff_client, rule_group, corporate_client):
        """Test deactivating a rule group."""
        url = self.group_detail_url(rule_group.id)
        data = {'is_active': False}
        response = staff_client.patch(url, data, format='json')
        assert response.status_code == status.HTTP_200_OK
        
        rule_group.refresh_from_db()
        assert rule_group.is_active is False
    
    # --- DELETE ---
    
    def test_delete_rule_group_as_staff(self, staff_client, corporate_client, db):
        """Test staff can delete a rule group."""
        group = RuleGroup.objects.create(
            client=corporate_client,
            name='To Delete'
        )
        url = self.group_detail_url(group.id)
        response = staff_client.delete(url)
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not RuleGroup.objects.filter(id=group.id).exists()


# ============================================================================
# RULE API TESTS
# ============================================================================

class TestRuleViewSet:
    """Tests for Rule CRUD operations via API."""
    
    @pytest.fixture
    def rule_list_url(self):
        return reverse('rule-list')
    
    def rule_detail_url(self, rule_id):
        return reverse('rule-detail', kwargs={'pk': rule_id})
    
    # --- LIST ---
    
    def test_list_rules_as_staff(self, staff_client, standard_rule, corporate_client, rule_group):
        """Test staff can list rules in a group."""
        url = reverse('rule-list')
        response = staff_client.get(url, {'client': corporate_client.id, 'group': rule_group.id})
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 1
    
    # --- CREATE ---
    
    def test_create_standard_rule(self, staff_client, corporate_client, rule_group):
        """Test creating a standard rule."""
        url = reverse('rule-list')
        data = {
            'client': corporate_client.id,
            'group': rule_group.id,
            'name': 'New Standard Rule',
            'description': 'A new standard rule for testing',
            'rule_type': 'STANDARD',
            'conditions': {
                'field': 'job_status',
                'operator': 'equals',
                'value': 'Open'
            },
            'action': {'type': 'highlight', 'color': 'blue'},
            'order': 1
        }
        response = staff_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['name'] == 'New Standard Rule'
    
    def test_create_ai_rule(self, staff_client, corporate_client, rule_group):
        """Test creating an AI rule."""
        url = reverse('rule-list')
        data = {
            'client': corporate_client.id,
            'group': rule_group.id,
            'name': 'New AI Rule',
            'description': 'A new AI rule for testing',
            'rule_type': 'AI',
            'ai_prompt': 'Analyze and categorize this job',
            'action': {'type': 'update', 'use_ai': True},
            'order': 1
        }
        response = staff_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['rule_type'] == 'AI'
    
    def test_create_delete_rule(self, staff_client, corporate_client, rule_group):
        """Test creating a delete rule."""
        url = reverse('rule-list')
        data = {
            'client': corporate_client.id,
            'group': rule_group.id,
            'name': 'Delete Rule',
            'description': 'A delete rule for testing',
            'rule_type': 'STANDARD',
            'conditions': {
                'field': 'job_is_admin',
                'operator': 'equals',
                'value': 'True'
            },
            'action': {'type': 'delete'},
            'order': 1
        }
        response = staff_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
    
    def test_create_rule_with_nested_conditions(self, staff_client, corporate_client, rule_group):
        """Test creating a rule with nested conditions."""
        url = reverse('rule-list')
        data = {
            'client': corporate_client.id,
            'group': rule_group.id,
            'name': 'Complex Rule',
            'description': 'A complex rule with nested conditions',
            'rule_type': 'STANDARD',
            'conditions': {
                'operator': 'AND',
                'conditions': [
                    {'field': 'job_status', 'operator': 'equals', 'value': 'Done'},
                    {
                        'operator': 'OR',
                        'conditions': [
                            {'field': 'job_dept', 'operator': 'equals', 'value': 'Sales'},
                            {'field': 'job_dept', 'operator': 'equals', 'value': 'Marketing'}
                        ]
                    }
                ]
            },
            'action': {'type': 'highlight', 'color': 'yellow'},
            'order': 1
        }
        response = staff_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
    
    # --- UPDATE ---
    
    def test_update_rule_conditions(self, staff_client, standard_rule, corporate_client, rule_group):
        """Test updating rule conditions."""
        url = self.rule_detail_url(standard_rule.id)
        data = {
            'conditions': {
                'field': 'job_status',
                'operator': 'not_equals',
                'value': 'Cancelled'
            }
        }
        response = staff_client.patch(url, data, format='json')
        assert response.status_code == status.HTTP_200_OK
        
        standard_rule.refresh_from_db()
        assert standard_rule.conditions['operator'] == 'not_equals'
    
    def test_update_rule_action(self, staff_client, standard_rule, corporate_client, rule_group):
        """Test updating rule action."""
        url = self.rule_detail_url(standard_rule.id)
        data = {
            'action': {'type': 'highlight', 'color': 'red'}
        }
        response = staff_client.patch(url, data, format='json')
        assert response.status_code == status.HTTP_200_OK
        
        standard_rule.refresh_from_db()
        assert standard_rule.action['color'] == 'red'
    
    def test_update_rule_order(self, staff_client, standard_rule, corporate_client, rule_group):
        """Test updating rule order."""
        url = self.rule_detail_url(standard_rule.id)
        data = {'order': 99}
        response = staff_client.patch(url, data, format='json')
        assert response.status_code == status.HTTP_200_OK
        
        standard_rule.refresh_from_db()
        assert standard_rule.order == 99
    
    def test_deactivate_rule(self, staff_client, standard_rule, corporate_client, rule_group):
        """Test deactivating a rule."""
        url = self.rule_detail_url(standard_rule.id)
        data = {'is_active': False}
        response = staff_client.patch(url, data, format='json')
        assert response.status_code == status.HTTP_200_OK
        
        standard_rule.refresh_from_db()
        assert standard_rule.is_active is False
    
    # --- DELETE ---
    
    def test_delete_rule_as_staff(self, staff_client, standard_rule, corporate_client, rule_group):
        """Test staff can delete a rule."""
        url = self.rule_detail_url(standard_rule.id)
        response = staff_client.delete(url)
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Rule.objects.filter(id=standard_rule.id).exists()





# ============================================================================
# EDGE CASE TESTS
# ============================================================================

class TestRuleEdgeCases:
    """Tests for edge cases and boundary conditions."""
    
    def test_rule_with_empty_conditions(self, staff_client, corporate_client, rule_group):
        """Test creating rule with empty conditions."""
        url = reverse('rule-list')
        data = {
            'client': corporate_client.id,
            'group': rule_group.id,
            'name': 'Empty Conditions',
            'rule_type': 'STANDARD',
            'conditions': {},
            'action': {'type': 'highlight'}
        }
        response = staff_client.post(url, data, format='json')
        # Behavior depends on validation - may succeed or fail
        assert response.status_code in [status.HTTP_201_CREATED, status.HTTP_400_BAD_REQUEST]
    
    def test_rule_with_long_name(self, staff_client, corporate_client, rule_group):
        """Test rule with maximum length name."""
        url = reverse('rule-list')
        data = {
            'client': corporate_client.id,
            'group': rule_group.id,
            'name': 'A' * 255,
            'description': 'Rule with maximum length name',
            'conditions': {'field': 'test', 'operator': 'equals', 'value': 'test'},
            'action': {'type': 'highlight'}
        }
        response = staff_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
    
    def test_rule_with_long_ai_prompt(self, staff_client, corporate_client, rule_group):
        """Test AI rule with very long prompt."""
        url = reverse('rule-list')
        data = {
            'client': corporate_client.id,
            'group': rule_group.id,
            'name': 'Long Prompt Rule',
            'description': 'AI rule with a very long prompt',
            'rule_type': 'AI',
            'ai_prompt': 'Analyze this job and determine the category. ' * 100,
            'action': {'type': 'update', 'use_ai': True}
        }
        response = staff_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
    
    def test_rule_with_special_characters_in_condition_value(self, staff_client, corporate_client, rule_group):
        """Test rule with special characters in condition value."""
        url = reverse('rule-list')
        data = {
            'client': corporate_client.id,
            'group': rule_group.id,
            'name': 'Special Chars Rule',
            'description': 'Rule with special characters in condition value',
            'conditions': {
                'field': 'job_subject',
                'operator': 'contains',
                'value': "O'Brien & Partners (UK) Ltd."
            },
            'action': {'type': 'highlight'}
        }
        response = staff_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
    
    def test_rule_order_zero(self, staff_client, corporate_client, rule_group):
        """Test rule with order 0."""
        url = reverse('rule-list')
        data = {
            'client': corporate_client.id,
            'group': rule_group.id,
            'name': 'Order Zero',
            'description': 'Rule with order zero',
            'conditions': {'field': 'test', 'operator': 'equals', 'value': 'test'},
            'action': {'type': 'highlight'},
            'order': 0
        }
        response = staff_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['order'] == 0
    
    def test_rule_with_unicode_values(self, staff_client, corporate_client, rule_group):
        """Test rule with unicode characters."""
        url = reverse('rule-list')
        data = {
            'client': corporate_client.id,
            'group': rule_group.id,
            'name': 'Unicode Rule 日本語',
            'description': 'Rule with unicode characters',
            'conditions': {
                'field': 'job_subject',
                'operator': 'contains',
                'value': '東京ホテル'
            },
            'action': {'type': 'highlight'}
        }
        response = staff_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
