"""
Test that simulates the full cleansing task workflow with continue mode.
"""
import pytest
from django.test import TestCase
from clients.models import CorporateClient
from rules.models import Rule, RuleGroup
from jobs.models import ConciergeItem
from cleanser.models import CleanseRun
from cleanser.tasks import cleanse_dataset_task
from datetime import date
import copy


class FullCleansingWorkflowTest(TestCase):
    """Test the complete cleansing workflow with continue mode to ensure no duplicates."""
    
    def setUp(self):
        """Create test data."""
        self.client = CorporateClient.objects.create(name="Test Client")
        
        # Create a rule group
        self.group = RuleGroup.objects.create(
            client=self.client,
            name="Test Group",
            is_active=True
        )
        
        # Create highlight rule
        self.highlight_rule = Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Highlight Pending",
            rule_type='STANDARD',
            conditions={
                "field": "CONCIERGE ITEM STATUS",
                "operator": "equals",
                "value": "Pending"
            },
            action={
                "type": "highlight",
                "color": "yellow"
            },
            is_active=True,
            order=1
        )
        
        # Create an update rule
        self.update_rule = Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Update Phone Call to Phone",
            rule_type='STANDARD',
            conditions={
                "field": "BRIEF_METHOD_NAME",
                "operator": "equals",
                "value": "Phone Call"
            },
            action={
                "type": "update",
                "updates": [{
                    "field": "BRIEF_METHOD_NAME",
                    "value": "Phone"
                }]
            },
            is_active=True,
            order=2
        )
        
        # Create test concierge items
        self.item1 = ConciergeItem.objects.create(
            client=self.client,
            summary_id="1",
            concierge_item_id="CI001",
            task_id="T001",
            raw_data={
                "CONCIERGE ITEM STATUS": "Pending",
                "CONCIERGE ITEM SUBJECT": "Test Item 1",
                "BRIEF_METHOD_NAME": "Phone Call",
                "CONCIERGE ITEM CREATED TIME EST": "15/06/2025 10:00:00"
            },
            is_cleansed=False,
            is_deleted=False
        )
        
        self.item2 = ConciergeItem.objects.create(
            client=self.client,
            summary_id="2",
            concierge_item_id="CI002",
            task_id="T002",
            raw_data={
                "CONCIERGE ITEM STATUS": "Completed",
                "CONCIERGE ITEM SUBJECT": "Test Item 2",
                "BRIEF_METHOD_NAME": "Email",
                "CONCIERGE ITEM CREATED TIME EST": "15/06/2025 11:00:00"
            },
            is_cleansed=False,
            is_deleted=False
        )
    
    def test_three_consecutive_cleanse_runs_no_duplicates(self):
        """Test that running cleanse 3 times in continue mode doesn't create duplicates."""
        
        # First run
        run1 = CleanseRun.objects.create(
            client=self.client,
            dataset_type='concierge',
            start_date=date(2025, 1, 1),
            end_date=date(2025, 12, 31),
            mode='replace',
            status='pending'
        )
        
        result1 = cleanse_dataset_task(
            client_id=self.client.id,
            rule_group_ids=[self.group.id],
            dataset_type='concierge',
            start_date='2025-01-01',
            end_date='2025-12-31',
            mode='replace',
            cleanse_run_id=run1.id
        )
        
        # Verify first run
        self.item1.refresh_from_db()
        self.assertEqual(result1['status'], 'completed')
        self.assertEqual(len(self.item1.cleansed_data.get('_highlights', [])), 1)
        self.assertEqual(self.item1.cleansed_data['BRIEF_METHOD_NAME'], 'Phone')
        initial_log_count = len(self.item1.cleansing_log)
        self.assertEqual(initial_log_count, 2)  # 1 highlight + 1 update
        
        # Second run (continue mode)
        run2 = CleanseRun.objects.create(
            client=self.client,
            dataset_type='concierge',
            start_date=date(2025, 1, 1),
            end_date=date(2025, 12, 31),
            mode='continue',
            status='pending'
        )
        
        result2 = cleanse_dataset_task(
            client_id=self.client.id,
            rule_group_ids=[self.group.id],
            dataset_type='concierge',
            start_date='2025-01-01',
            end_date='2025-12-31',
            mode='continue',
            cleanse_run_id=run2.id
        )
        
        # Verify second run - NO duplicates
        self.item1.refresh_from_db()
        self.assertEqual(result2['status'], 'completed')
        self.assertEqual(len(self.item1.cleansed_data.get('_highlights', [])), 1, 
                        "Should still have only 1 highlight after second run")
        self.assertEqual(self.item1.cleansed_data['BRIEF_METHOD_NAME'], 'Phone')
        # Log should NOT grow because nothing changed
        self.assertEqual(len(self.item1.cleansing_log), initial_log_count,
                        "Cleansing log should not grow when nothing changes")
        # cleanse_run_id should NOT be updated to run2 since no changes occurred
        self.assertEqual(self.item1.cleanse_run_id, run1.id,
                        "cleanse_run_id should remain from first run when no changes occur")
        # Stats should show items were skipped (both item1 with no changes and item2 with no matches)
        self.assertEqual(result2['skipped'], 2, "Should show 2 items skipped when no changes")
        self.assertEqual(result2['changes'], 0, "Should show 0 changes when duplicates skipped")
        
        # Third run (continue mode)
        run3 = CleanseRun.objects.create(
            client=self.client,
            dataset_type='concierge',
            start_date=date(2025, 1, 1),
            end_date=date(2025, 12, 31),
            mode='continue',
            status='pending'
        )
        
        result3 = cleanse_dataset_task(
            client_id=self.client.id,
            rule_group_ids=[self.group.id],
            dataset_type='concierge',
            start_date='2025-01-01',
            end_date='2025-12-31',
            mode='continue',
            cleanse_run_id=run3.id
        )
        
        # Verify third run - STILL no duplicates
        self.item1.refresh_from_db()
        self.assertEqual(result3['status'], 'completed')
        self.assertEqual(len(self.item1.cleansed_data.get('_highlights', [])), 1,
                        "Should STILL have only 1 highlight after third run")
        self.assertEqual(self.item1.cleansed_data['BRIEF_METHOD_NAME'], 'Phone')
        self.assertEqual(len(self.item1.cleansing_log), initial_log_count,
                        "Cleansing log should STILL not grow on third run")
        # cleanse_run_id should STILL be from the first run
        self.assertEqual(self.item1.cleanse_run_id, run1.id,
                        "cleanse_run_id should STILL remain from first run")
        self.assertEqual(result3['skipped'], 2, "Should show 2 items skipped on third run")
        self.assertEqual(result3['changes'], 0, "Should show 0 changes on third run")
        
        # Verify the highlight is the original one
        highlight = self.item1.cleansed_data['_highlights'][0]
        self.assertEqual(highlight['rule'], 'Highlight Pending')
        self.assertEqual(highlight['color'], 'yellow')
    
    def test_item_without_highlight_not_affected(self):
        """Test that items not matching highlight rule are not affected."""
        
        # Run cleanse
        run1 = CleanseRun.objects.create(
            client=self.client,
            dataset_type='concierge',
            start_date=date(2025, 1, 1),
            end_date=date(2025, 12, 31),
            mode='replace',
            status='pending'
        )
        
        cleanse_dataset_task(
            client_id=self.client.id,
            rule_group_ids=[self.group.id],
            dataset_type='concierge',
            start_date='2025-01-01',
            end_date='2025-12-31',
            mode='replace',
            cleanse_run_id=run1.id
        )
        
        # Item 2 should not be highlighted (status is Completed, not Pending)
        self.item2.refresh_from_db()
        self.assertEqual(len(self.item2.cleansed_data.get('_highlights', [])), 0)
        # But should have update rule applied if BRIEF_METHOD_NAME was Phone Call
        # In this case it's Email, so no changes
        self.assertEqual(len(self.item2.cleansing_log), 0)
