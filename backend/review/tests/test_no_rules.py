"""
Test the review module's ability to show items with no rules applied.
Tests multi-select filtering and data display for items without rules.
"""
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from jobs.models import Job, ConciergeItem
from clients.models import CorporateClient
from cleanser.models import CleanseRun
from datetime import date, timedelta
import json

User = get_user_model()


class ReviewNoRulesTest(TestCase):
    """Test showing items with no rules applied in the review module."""
    
    def setUp(self):
        """Set up test data."""
        # Create test user
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # Create test client
        self.corporate_client = CorporateClient.objects.create(
            name='Test Client'
        )
        
        # Create test dates
        self.start_date = date.today() - timedelta(days=7)
        self.end_date = date.today()
        
        # Create concierge items - some with rules, some without
        self.item_with_highlight = ConciergeItem.objects.create(
            client=self.corporate_client,
            concierge_item_id='ITEM001',
            is_cleansed=True,
            raw_data={'field1': 'value1', 'field2': 'value2'},
            cleansed_data={'field1': 'value1', 'field2': 'value2'},
            cleansing_log=[{
                'run_id': 1,
                'action_type': 'highlight',
                'rule_name': 'Test Rule 1',
                'details': 'Applied test rule'
            }]
        )
        
        self.item_with_delete = ConciergeItem.objects.create(
            client=self.corporate_client,
            concierge_item_id='ITEM002',
            is_cleansed=True,
            is_deleted=True,
            raw_data={'field1': 'deleted_value'},
            cleansed_data={'field1': 'deleted_value'},
            cleansing_log=[{
                'run_id': 1,
                'action_type': 'delete',
                'rule_name': 'Test Rule 2',
                'details': 'Marked for deletion'
            }]
        )
        
        self.item_without_rules = ConciergeItem.objects.create(
            client=self.corporate_client,
            concierge_item_id='ITEM003',
            is_cleansed=True,
            raw_data={'field1': 'no_rules_value', 'field2': 'test'},
            cleansed_data={},  # Empty cleansed_data
            cleansing_log=[]  # No rules applied
        )
        
        self.item_without_log = ConciergeItem.objects.create(
            client=self.corporate_client,
            concierge_item_id='ITEM004',
            is_cleansed=True,
            raw_data={'field1': 'null_log_value'},
            cleansed_data={}  # Empty dict instead of None
            # cleansing_log is None by default
        )
        
        # Create a cleanse run
        self.cleanse_run = CleanseRun.objects.create(
            client=self.corporate_client,
            dataset_type='concierge',
            start_date=self.start_date,
            end_date=self.end_date,
            status='completed'
        )
        
        # Set up API client
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
    
    def test_items_with_no_rules_always_included(self):
        """Test that items with no rules are always included (no separate checkbox needed)."""
        response = self.client.get('/api/review/items/', {
            'client_id': self.corporate_client.id,
            'type': 'concierge',
            'run_ids': str(self.cleanse_run.id)
        })
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        # Should return all items (2 with rules + 2 without)
        self.assertEqual(len(data['items']), 4)
        
        # Verify the item IDs
        item_ids = {item['item_id'] for item in data['items']}
        self.assertEqual(item_ids, {'ITEM001', 'ITEM002', 'ITEM003', 'ITEM004'})
    
    def test_filter_options_include_none(self):
        """Test that filter options always include 'none' for rule type."""
        response = self.client.get('/api/review/items/', {
            'client_id': self.corporate_client.id,
            'type': 'concierge',
            'run_ids': str(self.cleanse_run.id)
        })
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        # Check that 'none' is in the rule_types filter options
        self.assertIn('none', data['filter_options']['rule_types'])
    
    def test_multi_select_rule_types_filter(self):
        """Test multi-select filtering by rule types."""
        # Filter for 'none' only
        response = self.client.get('/api/review/items/', {
            'client_id': self.corporate_client.id,
            'type': 'concierge',
            'run_ids': str(self.cleanse_run.id),
            'rule_types': 'none'
        })
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        # Should only return items with no rules
        self.assertEqual(len(data['items']), 2)
        for item in data['items']:
            self.assertEqual(item['rule_type'], 'none')
    
    def test_multi_select_multiple_rule_types(self):
        """Test filtering with multiple rule types selected."""
        # Filter for both 'highlight' and 'delete'
        response = self.client.get('/api/review/items/', {
            'client_id': self.corporate_client.id,
            'type': 'concierge',
            'run_ids': str(self.cleanse_run.id),
            'rule_types': 'highlight,delete'
        })
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        # Should return items with highlight or delete rules
        self.assertEqual(len(data['items']), 2)
        rule_types = {item['rule_type'] for item in data['items']}
        self.assertEqual(rule_types, {'highlight', 'delete'})
    
    def test_items_without_rules_have_data(self):
        """Test that items without rules show their raw_data in cleansed_data."""
        response = self.client.get('/api/review/items/', {
            'client_id': self.corporate_client.id,
            'type': 'concierge',
            'run_ids': str(self.cleanse_run.id),
            'rule_types': 'none'
        })
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        # Find items with no rules
        for item in data['items']:
            # cleansed_data should fall back to raw_data
            self.assertIsNotNone(item['cleansed_data'])
            self.assertTrue(len(item['cleansed_data']) > 0)
            # The data should match raw_data
            self.assertEqual(item['cleansed_data'], item['raw_data'])
    
    def test_commit_functionality_for_no_rules_items(self):
        """Test that commit/approve functionality works for items with no rules."""
        # Commit an item with no rules
        response = self.client.post('/api/review/approve/', {
            'item_ids': [self.item_without_rules.id],
            'item_type': 'concierge',
            'approve': True
        })
        
        self.assertEqual(response.status_code, 200)
        
        # Verify the item is now committed
        self.item_without_rules.refresh_from_db()
        self.assertTrue(self.item_without_rules.is_approved)
    
    def test_uncommit_functionality_for_no_rules_items(self):
        """Test that uncommit functionality works for items with no rules."""
        # First commit the item
        self.item_without_rules.is_approved = True
        self.item_without_rules.save()
        
        # Then uncommit
        response = self.client.post('/api/review/approve/', {
            'item_ids': [self.item_without_rules.id],
            'item_type': 'concierge',
            'approve': False
        })
        
        self.assertEqual(response.status_code, 200)
        
        # Verify the item is now uncommitted
        self.item_without_rules.refresh_from_db()
        self.assertFalse(self.item_without_rules.is_approved)
