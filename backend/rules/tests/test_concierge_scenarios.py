
import csv
import os
import pytest
from django.test import TestCase
from rules.models import Rule, RuleGroup
from clients.models import CorporateClient
from jobs.models import ConciergeItem
from cleanser.services import CleanserService

@pytest.mark.skip(reason="Test references CSV file from old project structure that no longer exists")
class ConciergeScenariosTest(TestCase):
    def setUp(self):
        self.client = CorporateClient.objects.create(name="Test Client")
        self.group = RuleGroup.objects.create(client=self.client, name="Test Group")
        self.service = CleanserService()
        
        # Load CSV Data
        csv_path = os.path.join(os.path.dirname(__file__), '../../data/concierge_item_uploads/test_concierge_items.csv')
        # If the file doesn't exist in the test environment relative path, try absolute or mock it.
        # Since we are in the workspace, we can read the file from the known path.
        base_path = r"c:\Users\JustinCragg\OneDrive - Ten Group\Documents\Transformations Team\Coding Projects\Q4 Projects\corporate_job_cleanser_v2\data\concierge_item_uploads\test_concierge_items.csv"
        
        with open(base_path, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Map CSV fields to Model fields
                # Basic mapping: lowercase and replace spaces with underscores
                model_data = {}
                for key, value in row.items():
                    field_name = key.lower().replace(' ', '_').replace('-', '_').replace('__', '_')
                    # Handle specific mismatches if any
                    if field_name == 'summary_id': model_data['summary_id'] = value
                    elif field_name == 'concierge_item_id': model_data['concierge_item_id'] = value
                    elif field_name == 'task_id': model_data['task_id'] = value
                    # Add other fields dynamically if they match model fields
                    # For this test, we'll store everything in raw_data and map specific fields needed for rules
                    
                    # Map known fields to model attributes for querying/filtering if needed, 
                    # though the cleanser service works on raw_data mostly?
                    # Looking at CleanserService._process_items:
                    # current_row = item.raw_data.copy()
                    # So we must populate raw_data correctly.
                    
                # We also need to populate the model fields because the service might use them or the rules might?
                # The RuleEngine evaluates `row_data`. `CleanserService` passes `item.raw_data`.
                # So populating `raw_data` with the CSV row keys (as they appear in CSV or normalized?)
                # Usually raw_data keys should match what the rules expect.
                # The rules in the prompt use field names like "concierge_item_status_name".
                # The CSV header is "CONCIERGE ITEM STATUS NAME".
                # We should normalize the keys in raw_data to match the snake_case expected by the rules?
                # Or do the rules expect the original CSV headers?
                # In `test_comprehensive_rules.py`, we used snake_case keys.
                # Let's assume the ingestion process normalizes keys to snake_case.
                
                normalized_row = {}
                for k, v in row.items():
                    norm_k = k.lower().replace(' ', '_').replace('-', '_').replace('__', '_')
                    # Fix double underscores if any
                    while '__' in norm_k:
                        norm_k = norm_k.replace('__', '_')
                    normalized_row[norm_k] = v
                
                ConciergeItem.objects.create(
                    client=self.client,
                    summary_id=normalized_row.get('summary_id', ''),
                    concierge_item_id=normalized_row.get('concierge_item_id', ''),
                    task_id=normalized_row.get('task_id', ''),
                    concierge_item_status_name=normalized_row.get('concierge_item_status_name', ''),
                    concierge_item_subject=normalized_row.get('concierge_item_subject', ''),
                    brief_method_name=normalized_row.get('brief_method_name', ''),
                    concierge_item_category=normalized_row.get('concierge_item_category', ''),
                    ci_created_employee_team=normalized_row.get('ci_created_employee_team', ''),
                    raw_data=normalized_row
                )

    def test_concierge_scenarios(self):
        # Rule 1: Delete Pending & In Progress
        # "Concierge item status - Pending & In Progress"
        rule_delete = Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Delete Pending/InProgress",
            rule_type="STANDARD",
            order=1,
            conditions={
                "operator": "OR",
                "conditions": [
                    {"field": "concierge_item_status_name", "operator": "equals", "value": "Pending"},
                    {"field": "concierge_item_status_name", "operator": "equals", "value": "In Progress"}
                ]
            },
            action={"type": "delete"}
        )

        # Rule 2: Highlight specific subject
        rule_highlight = Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Highlight Info",
            rule_type="STANDARD",
            order=2,
            conditions={
                "field": "concierge_item_subject",
                "operator": "equals",
                "value": "InformationAndSupport-No Date-Location: -Adults: U-Children: U"
            },
            action={"type": "highlight", "color": "yellow"}
        )

        # Rule 3: Change rule for Technology Team
        rule_update_tech = Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Update Tech Team",
            rule_type="STANDARD",
            order=3,
            conditions={
                "field": "ci_created_employee_team",
                "operator": "equals",
                "value": "Technology"
            },
            action={
                "type": "update",
                "updates": [
                    {"field": "ci_created_employee_region", "value": "Americas"},
                    {"field": "ci_created_employee_subregion", "value": "North America"},
                    {"field": "ci_created_employee_team", "value": "NAM Service"},
                    {"field": "ci_created_employee_subteam", "value": "NAM Visa"},
                    {"field": "ci_created_employee_office", "value": "Remote"},
                    {"field": "ci_assigned_employee_region", "value": "Americas"},
                    {"field": "ci_assigned_employee_subregion", "value": "North America"},
                    {"field": "ci_assigned_employee_team", "value": "NAM Service"},
                    {"field": "ci_assigned_employee_subteam", "value": "NAM Visa"},
                    {"field": "ci_assigned_employee_office", "value": "Remote"},
                    {"field": "ci_assigned_employee_finance_code", "value": "DSTNYC"},
                ]
            }
        )

        # Rule 4: Split rule
        # "Where CONCIERGE ITEM SUBJECT contains hotel and dining"
        rule_split = Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Split Hotel Dining",
            rule_type="STANDARD",
            order=4,
            conditions={
                "operator": "AND",
                "conditions": [
                    {"field": "concierge_item_subject", "operator": "contains", "value": "hotel"},
                    {"field": "concierge_item_subject", "operator": "contains", "value": "dining"}
                ]
            },
            action={"type": "split", "count": 2}
        )

        # Rule 5: Update Brief Method
        # "Update - BRIEF_METHOD_NAME from Phone Call to Phone"
        rule_update_phone = Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Update Phone",
            rule_type="STANDARD",
            order=5,
            conditions={
                "field": "brief_method_name",
                "operator": "equals",
                "value": "Phone Call"
            },
            action={
                "type": "update",
                "updates": [
                    {"field": "brief_method_name", "value": "Phone"}
                ]
            }
        )

        # Run Cleansing
        results = self.service.run_cleansing(self.client)
        
        # --- Assertions ---

        # 1. Check Deletions (Summary IDs 3, 4, 5, 7)
        deleted_ids = ['3', '4', '5', '7']
        for sid in deleted_ids:
            item = ConciergeItem.objects.get(summary_id=sid)
            self.assertTrue(item.is_deleted, f"Summary ID {sid} should be deleted")
            self.assertTrue(item.is_cleansed)

        # 2. Check Highlights (Summary IDs 1, 8)
        highlight_ids = ['1', '8']
        for sid in highlight_ids:
            item = ConciergeItem.objects.get(summary_id=sid)
            self.assertFalse(item.is_deleted, f"Summary ID {sid} should not be deleted")
            highlights = item.cleansed_data.get('_highlights', [])
            self.assertTrue(any(h['rule'] == 'Highlight Info' for h in highlights), f"Summary ID {sid} should be highlighted")

        # 3. Check Update Tech Team (Summary ID 9)
        item_9 = ConciergeItem.objects.get(summary_id='9')
        self.assertEqual(item_9.cleansed_data.get('ci_created_employee_region'), 'Americas')
        self.assertEqual(item_9.cleansed_data.get('ci_created_employee_team'), 'NAM Service')
        self.assertEqual(item_9.cleansed_data.get('ci_assigned_employee_finance_code'), 'DSTNYC')

        # 4. Check Split (Summary ID 21)
        item_21 = ConciergeItem.objects.get(summary_id='21')
        self.assertIn('_split_rows', item_21.cleansed_data)
        self.assertEqual(len(item_21.cleansed_data['_split_rows']), 2)

        # 5. Check Update Phone (Summary IDs 1, 6, 8, 11-21 excluding deleted)
        # Note: ID 4 is Email, so it wouldn't be updated even if not deleted.
        # IDs 3, 5, 7 are deleted.
        
        # Check ID 1 (Should be updated)
        item_1 = ConciergeItem.objects.get(summary_id='1')
        self.assertEqual(item_1.cleansed_data.get('brief_method_name'), 'Phone')

        # Check ID 6 (Should be updated)
        item_6 = ConciergeItem.objects.get(summary_id='6')
        self.assertEqual(item_6.cleansed_data.get('brief_method_name'), 'Phone')

        # Check ID 4 (Was Email, and Deleted. If we check raw_data it's Email)
        # Since it's deleted, cleansed_data might be empty or marked.
        item_4 = ConciergeItem.objects.get(summary_id='4')
        self.assertTrue(item_4.is_deleted)
        
        # Check ID 2 (Email - Should NOT be updated)
        item_2 = ConciergeItem.objects.get(summary_id='2')
        self.assertEqual(item_2.cleansed_data.get('brief_method_name'), 'Email')

