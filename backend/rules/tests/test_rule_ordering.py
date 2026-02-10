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
        email='test@example.com',
        is_staff=True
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

@pytest.mark.django_db
class TestRuleOrdering:
    
    def test_create_rule_without_order_appends(self, api_client, test_user, test_client, test_rule_group):
        """Test that creating a rule without explicit order appends it to the end"""
        api_client.force_authenticate(user=test_user)
        
        # Create first rule explicit order 5
        Rule.objects.create(client=test_client, group=test_rule_group, name='R1', order=5, action={'type': 'delete'})
        
        # Create via API without order
        payload = {
            'client': test_client.id,
            'group': test_rule_group.id,
            'name': 'R2',
            'description': 'Test rule R2',
            'rule_type': 'STANDARD',
            'action': {'type': 'delete'}
        }
        
        response = api_client.post('/api/rules/rules/', payload, format='json')
        assert response.status_code == 201
        
        r2 = Rule.objects.get(id=response.data['id'])
        # Should be max(5) + 1 = 6
        assert r2.order == 6

    def test_create_rule_collision_shifts(self, api_client, test_user, test_client, test_rule_group):
        """Test that creating a rule with colliding order shifts existing rules down"""
        api_client.force_authenticate(user=test_user)
        
        # R1: 1, R2: 2, R3: 3
        r1 = Rule.objects.create(client=test_client, group=test_rule_group, name='R1', order=1, action={'type': 'delete'})
        r2 = Rule.objects.create(client=test_client, group=test_rule_group, name='R2', order=2, action={'type': 'delete'})
        r3 = Rule.objects.create(client=test_client, group=test_rule_group, name='R3', order=3, action={'type': 'delete'})
        
        # Insert R4 at order 2
        payload = {
            'client': test_client.id,
            'group': test_rule_group.id,
            'name': 'R4',
            'description': 'Test rule R4',
            'rule_type': 'STANDARD',
            'action': {'type': 'delete'},
            'order': 2
        }
        
        response = api_client.post('/api/rules/rules/', payload, format='json')
        assert response.status_code == 201
        
        # Refresh
        r1.refresh_from_db()
        r2.refresh_from_db()
        r3.refresh_from_db()
        r4 = Rule.objects.get(id=response.data['id'])
        
        assert r4.order == 2
        assert r1.order == 1 # Unchanged
        assert r2.order == 3 # Shifted +1
        assert r3.order == 4 # Shifted +1

    def test_update_rule_collision_shifts(self, api_client, test_user, test_client, test_rule_group):
        """Test that updating a rule order to a colliding value shifts others"""
        api_client.force_authenticate(user=test_user)
        
        # R1: 1, R2: 2, R3: 3
        r1 = Rule.objects.create(client=test_client, group=test_rule_group, name='R1', order=1, action={'type': 'delete'})
        r2 = Rule.objects.create(client=test_client, group=test_rule_group, name='R2', order=2, action={'type': 'delete'})
        r3 = Rule.objects.create(client=test_client, group=test_rule_group, name='R3', order=3, action={'type': 'delete'})
        
        # Move R3 to 1
        # Should shift R1(1) -> 2, R2(2) -> 3
        # R3 becomes 1
        
        payload = {'order': 1}
        response = api_client.patch(f'/api/rules/rules/{r3.id}/', payload, format='json')
        assert response.status_code == 200
        
        r1.refresh_from_db()
        r2.refresh_from_db()
        r3.refresh_from_db()
        
        assert r3.order == 1
        assert r1.order == 2
        assert r2.order == 3

    def test_scope_isolation(self, api_client, test_user, test_client, test_rule_group):
        """Test that reordering only affects the specific group"""
        api_client.force_authenticate(user=test_user)
        
        group2 = RuleGroup.objects.create(client=test_client, name='Group 2')
        
        # R1 in G1 at 1
        r1 = Rule.objects.create(client=test_client, group=test_rule_group, name='R1', order=1, action={'type': 'delete'})
        
        # Create R2 in G2 at 1
        payload = {
            'client': test_client.id,
            'group': group2.id,
            'name': 'R2',
            'description': 'Test rule R2 in group 2',
            'rule_type': 'STANDARD',
            'action': {'type': 'delete'},
            'order': 1
        }
        
        response = api_client.post('/api/rules/rules/', payload, format='json')
        assert response.status_code == 201
        
        r1.refresh_from_db()
        assert r1.order == 1 # Should not change
