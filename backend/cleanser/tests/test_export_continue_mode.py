"""
Tests for export functionality with continue mode cleansing runs.
Verifies that:
1. Previous run exports show correct data (not blank)
2. Change logs for specific runs only show changes from that run
3. Deleted items appear in change logs
4. Download Results aggregates all runs in the period
"""
import pytest
from django.test import TestCase
from django.contrib.auth import get_user_model
from datetime import date

from clients.models import CorporateClient
from jobs.models import ConciergeItem
from rules.models import RuleGroup, Rule
from cleanser.models import CleanseRun
from cleanser.services import CleanserService


User = get_user_model()


class TestExportWithContinueMode(TestCase):
    """Tests for exporting cleanse run results with continue mode runs."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser', 
            password='testpass123',
            email='test@example.com'
        )
        self.client_obj = CorporateClient.objects.create(
            name='Test Client Export'
        )
        
        # Create rule group with rules
        self.rule_group = RuleGroup.objects.create(
            client=self.client_obj,
            name='Test Rules',
            is_active=True
        )
        
        # Create a highlight rule
        self.highlight_rule = Rule.objects.create(
            client=self.client_obj,
            group=self.rule_group,
            name='Highlight Admin Jobs',
            rule_type='STANDARD',
            conditions={
                'operator': 'AND',
                'conditions': [
                    {'field': 'is_admin', 'operator': 'equals', 'value': 'true'}
                ]
            },
            action={'type': 'highlight', 'color': 'yellow'},
            is_active=True,
            order=1
        )
        
        # Create a delete rule
        self.delete_rule = Rule.objects.create(
            client=self.client_obj,
            group=self.rule_group,
            name='Delete Test Items',
            rule_type='STANDARD',
            conditions={
                'operator': 'AND',
                'conditions': [
                    {'field': 'status', 'operator': 'equals', 'value': 'cancelled'}
                ]
            },
            action={'type': 'delete'},
            is_active=True,
            order=2
        )
        
        # Create first cleanse run
        self.run1 = CleanseRun.objects.create(
            client=self.client_obj,
            dataset_type='concierge',
            start_date=date(2025, 12, 1),
            end_date=date(2025, 12, 31),
            mode='replace',
            status='completed'
        )
        
        # Create second cleanse run (continue mode)
        self.run2 = CleanseRun.objects.create(
            client=self.client_obj,
            dataset_type='concierge',
            start_date=date(2025, 12, 1),
            end_date=date(2025, 12, 31),
            mode='continue',
            status='completed'
        )
        
        # Create concierge items with different states
        # Item 1: Changed in run1, further changed in run2
        self.item1 = ConciergeItem.objects.create(
            client=self.client_obj,
            summary_id='S001',
            concierge_item_id='CI001',
            task_id='T001',
            raw_data={
                'CONCIERGE ITEM CREATED TIME EST': '15/12/2025 10:00:00',
                'is_admin': 'true',
                'status': 'active'
            },
            cleansed_data={
                'CONCIERGE ITEM CREATED TIME EST': '15/12/2025 10:00:00',
                'is_admin': 'true',
                'status': 'active',
                '_highlights': [{'color': 'yellow', 'applied_by': 'Highlight Admin Jobs'}]
            },
            cleansing_log=[
                {
                    'action_type': 'highlight',
                    'rule_name': 'Highlight Admin Jobs',
                    'details': 'Highlighted yellow',
                    'run_id': self.run1.id
                },
                {
                    'action_type': 'update',
                    'rule_name': 'Another Rule',
                    'details': 'Updated some field',
                    'run_id': self.run2.id
                }
            ],
            is_cleansed=True,
            cleanse_run=self.run2  # FK points to most recent run
        )
        
        # Item 2: Only changed in run1
        self.item2 = ConciergeItem.objects.create(
            client=self.client_obj,
            summary_id='S002',
            concierge_item_id='CI002',
            task_id='T002',
            raw_data={
                'CONCIERGE ITEM CREATED TIME EST': '20/12/2025 14:00:00',
                'is_admin': 'false',
                'status': 'active'
            },
            cleansed_data={
                'CONCIERGE ITEM CREATED TIME EST': '20/12/2025 14:00:00',
                'is_admin': 'false',
                'status': 'active',
                'modified': 'yes'
            },
            cleansing_log=[
                {
                    'action_type': 'update',
                    'rule_name': 'Update Rule',
                    'details': 'Modified field',
                    'run_id': self.run1.id
                }
            ],
            is_cleansed=True,
            cleanse_run=self.run1  # FK points to run1
        )
        
        # Item 3: Deleted in run2
        self.item3 = ConciergeItem.objects.create(
            client=self.client_obj,
            summary_id='S003',
            concierge_item_id='CI003',
            task_id='T003',
            raw_data={
                'CONCIERGE ITEM CREATED TIME EST': '25/12/2025 16:00:00',
                'is_admin': 'true',
                'status': 'cancelled'
            },
            cleansed_data={},
            cleansing_log=[
                {
                    'action_type': 'highlight',
                    'rule_name': 'Highlight Admin Jobs',
                    'details': 'Highlighted yellow',
                    'run_id': self.run1.id
                },
                {
                    'action_type': 'delete',
                    'rule_name': 'Delete Test Items',
                    'details': 'Marked for deletion',
                    'run_id': self.run2.id
                }
            ],
            is_cleansed=True,
            is_deleted=True,
            cleanse_run=self.run2
        )
        
        self.service = CleanserService()

    def test_run1_export_shows_changes_from_run1_only(self):
        """Test that exporting run1 shows only changes from run1."""
        files = self.service.generate_output(
            self.client_obj,
            run_id=self.run1.id,
            dataset_type='concierge'
        )
        
        # Read the change log
        import pandas as pd
        df_changes = pd.read_excel(files['change_log'])
        
        # Should have 2 change entries from run1:
        # - Item 1: highlight
        # - Item 2: update
        # (Item 3's run1 highlight should be included)
        assert len(df_changes) >= 2, f"Expected at least 2 changes, got {len(df_changes)}"
        
        # All changes should be from run1 rules
        for _, row in df_changes.iterrows():
            assert row['Rule'] in ['Highlight Admin Jobs', 'Update Rule'], \
                f"Unexpected rule: {row['Rule']}"
    
    def test_run2_export_shows_changes_from_run2_only(self):
        """Test that exporting run2 shows only changes from run2."""
        files = self.service.generate_output(
            self.client_obj,
            run_id=self.run2.id,
            dataset_type='concierge'
        )
        
        import pandas as pd
        df_changes = pd.read_excel(files['change_log'])
        
        # Should have changes from run2 only:
        # - Item 1: update (from Another Rule)
        # - Item 3: deleted
        assert len(df_changes) >= 1, f"Expected at least 1 change, got {len(df_changes)}"
        
        # Verify item 1's run1 highlight is NOT included
        highlight_entries = df_changes[
            (df_changes['Item_ID'] == 'CI001') & 
            (df_changes['Rule'] == 'Highlight Admin Jobs')
        ]
        assert len(highlight_entries) == 0, \
            "Run2 export should not include run1's highlight change"
    
    def test_deleted_items_appear_in_change_log(self):
        """Test that deleted items appear in the change log."""
        files = self.service.generate_output(
            self.client_obj,
            run_id=self.run2.id,
            dataset_type='concierge'
        )
        
        import pandas as pd
        df_changes = pd.read_excel(files['change_log'])
        
        # Item 3 should appear as deleted
        deleted_entries = df_changes[df_changes['Action'] == 'Deleted']
        assert len(deleted_entries) >= 1, "Should have at least 1 deleted entry"
        
        # Check the deleted item is item3
        deleted_item_ids = deleted_entries['Item_ID'].tolist()
        assert 'CI003' in deleted_item_ids, "CI003 should be in deleted items"
    
    def test_period_download_aggregates_all_runs(self):
        """Test that period download includes changes from all runs."""
        files = self.service.generate_output(
            self.client_obj,
            dataset_type='concierge',
            start_date=date(2025, 12, 1),
            end_date=date(2025, 12, 31),
            aggregate_all_runs=True
        )
        
        import pandas as pd
        df_changes = pd.read_excel(files['change_log'])
        
        # Should have all changes from both runs
        # Item 1: 2 changes (run1 + run2)
        # Item 2: 1 change (run1)
        # Item 3: 2 changes (run1 highlight + run2 delete) - but deleted items handled specially
        assert len(df_changes) >= 3, f"Expected at least 3 changes, got {len(df_changes)}"
        
        # Check that rules from both runs are present
        rules = df_changes['Rule'].unique().tolist()
        assert 'Highlight Admin Jobs' in rules, "Should include run1 rule"
    
    def test_clean_data_excludes_deleted_items(self):
        """Test that clean data output excludes deleted items."""
        files = self.service.generate_output(
            self.client_obj,
            dataset_type='concierge',
            start_date=date(2025, 12, 1),
            end_date=date(2025, 12, 31),
            aggregate_all_runs=True
        )
        
        import pandas as pd
        df_clean = pd.read_excel(files['clean_data'])
        
        # Item 3 (CI003) was deleted, should not appear in clean data
        if 'concierge_item_id' in df_clean.columns:
            item_ids = df_clean['concierge_item_id'].tolist()
            assert 'CI003' not in item_ids, "Deleted item CI003 should not be in clean data"
    
    def test_previous_run_export_not_blank(self):
        """
        Test that previous run export is not blank when items have been 
        modified by later runs (the cleanse_run FK points to a later run).
        
        This is the main bug fix being tested.
        """
        # Item 1 has cleanse_run=run2, but also has changes from run1
        # Exporting run1 should still show Item 1's run1 changes
        files = self.service.generate_output(
            self.client_obj,
            run_id=self.run1.id,
            dataset_type='concierge'
        )
        
        import pandas as pd
        df_changes = pd.read_excel(files['change_log'])
        df_clean = pd.read_excel(files['clean_data'])
        
        # Change log should NOT be empty
        assert len(df_changes) > 0, "Change log for run1 should not be empty"
        
        # Should include Item 1's run1 change even though cleanse_run=run2
        item1_changes = df_changes[df_changes['Item_ID'] == 'CI001']
        assert len(item1_changes) > 0, \
            "Item CI001's run1 changes should appear even though its FK points to run2"


class TestExportWithNoChanges(TestCase):
    """Test export behavior when there are no changes."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser2', 
            password='testpass123',
            email='test2@example.com'
        )
        self.client_obj = CorporateClient.objects.create(
            name='Test Client Empty'
        )
        
        self.run = CleanseRun.objects.create(
            client=self.client_obj,
            dataset_type='concierge',
            start_date=date(2025, 12, 1),
            end_date=date(2025, 12, 31),
            mode='replace',
            status='completed'
        )
        
        self.service = CleanserService()
    
    def test_export_empty_run_returns_empty_files(self):
        """Test that exporting a run with no items returns empty but valid files."""
        files = self.service.generate_output(
            self.client_obj,
            run_id=self.run.id,
            dataset_type='concierge'
        )
        
        import pandas as pd
        import os
        
        # Files should exist
        assert os.path.exists(files['clean_data'])
        assert os.path.exists(files['change_log'])
        assert os.path.exists(files['summary'])
        
        # DataFrames should be readable (even if empty)
        df_clean = pd.read_excel(files['clean_data'])
        df_changes = pd.read_excel(files['change_log'])
        df_summary = pd.read_excel(files['summary'])
        
        # Summary should have the structure
        assert 'Total Items Processed' in df_summary.columns
