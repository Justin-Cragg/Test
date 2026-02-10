"""
Tests for AI rule cleansing workflow.

These tests specifically cover:
1. AI rules with different action types (delete, update, split, highlight)
2. Fix for the "list index out of range" error when processing AI rules
3. Ensuring AI evaluation is only called once per rule (avoiding double API calls)
"""
import pytest
from unittest.mock import patch, MagicMock
from django.test import TestCase
from clients.models import CorporateClient
from rules.models import Rule, RuleGroup
from jobs.models import ConciergeItem
from cleanser.models import CleanseRun
from cleanser.tasks import cleanse_dataset_task
from cleanser.ai_service import (
    CleansingDecision, 
    BatchCleansingDecision, 
    RowDecision,
    reset_ai_service
)
from datetime import date


def create_batch_response(decisions_list):
    """
    Helper to create a BatchCleansingDecision response from a list of (applies, reason) tuples.
    
    Args:
        decisions_list: List of tuples (applies: bool, reason: str) for each row
    
    Returns:
        MagicMock with output_parsed set to BatchCleansingDecision
    """
    mock_response = MagicMock()
    mock_response.output_parsed = BatchCleansingDecision(
        decisions=[
            RowDecision(row_index=i, applies=applies, reason=reason)
            for i, (applies, reason) in enumerate(decisions_list)
        ]
    )
    return mock_response


class AIRuleCleansingTest(TestCase):
    """
    Test AI rule cleansing workflow.
    
    These tests verify that AI rules work correctly with all action types
    and that the bug with "list index out of range" has been fixed.
    """
    
    def setUp(self):
        """Create test data with AI rules."""
        # Reset singleton to ensure clean state for mocking
        reset_ai_service()
        
        self.client = CorporateClient.objects.create(name="Test AI Client")
        
        # Create a rule group
        self.group = RuleGroup.objects.create(
            client=self.client,
            name="AI Test Group",
            is_active=True
        )
        
        # Create AI delete rule (no conditions - only ai_prompt)
        self.ai_delete_rule = Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Delete To Do Items",
            description="Delete items that are pending or not closed",
            rule_type='AI',
            conditions={},  # Empty conditions for AI rules
            ai_prompt="If the job status is pending or the concierge item is not closed yet.",
            action={"type": "delete"},
            is_active=True,
            order=1
        )
        
        # Create AI update rule
        self.ai_update_rule = Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Change Tech Jobs",
            rule_type='AI',
            conditions={},  # Empty conditions
            ai_prompt="Any job that was assigned by the Technology Team.",
            action={
                "type": "update",
                "updates": [{
                    "field": "CI ASSIGNED EMPLOYEE TEAM",
                    "value": "Updated Team"
                }]
            },
            is_active=True,
            order=2
        )
        
        # Create AI split rule
        self.ai_split_rule = Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Split Multi-Component Jobs",
            description="Split jobs with multiple booking components",
            rule_type='AI',
            conditions={},  # Empty conditions
            ai_prompt="If the job is made up of multiple booking components.",
            action={
                "type": "split",
                "is_ai_split": True,
                "ai_split_prompt": "Split based on the number of components."
            },
            is_active=True,
            order=3
        )
        
        # Create AI highlight rule
        self.ai_highlight_rule = Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Highlight Cancelled Jobs",
            description="Highlight jobs that have a cancel type",
            rule_type='AI',
            conditions={},  # Empty conditions
            ai_prompt="Any job that has a cancel type.",
            action={"type": "highlight", "color": "yellow"},
            is_active=True,
            order=4
        )
        
        # Create a cleanse run
        self.cleanse_run = CleanseRun.objects.create(
            client=self.client,
            dataset_type='concierge',
            start_date=date(2025, 1, 1),
            end_date=date(2025, 12, 31),
            status='pending'
        )
        
        # Create test concierge items
        self.pending_item = ConciergeItem.objects.create(
            client=self.client,
            summary_id="1",
            concierge_item_id="CI001",
            task_id="T001",
            raw_data={
                "CONCIERGE ITEM STATUS": "Pending",
                "CONCIERGE ITEM SUBJECT": "Test Item 1",
                "CI ASSIGNED EMPLOYEE TEAM": "Technology Team",
                "CONCIERGE ITEM CREATED TIME EST": "15/01/2025 10:00:00"
            },
            is_cleansed=False,
            is_deleted=False
        )
        
        self.completed_item = ConciergeItem.objects.create(
            client=self.client,
            summary_id="2",
            concierge_item_id="CI002",
            task_id="T002",
            raw_data={
                "CONCIERGE ITEM STATUS": "Completed",
                "CONCIERGE ITEM SUBJECT": "Test Item 2",
                "CI ASSIGNED EMPLOYEE TEAM": "Sales Team",
                "CONCIERGE ITEM CREATED TIME EST": "15/01/2025 11:00:00"
            },
            is_cleansed=False,
            is_deleted=False
        )

    @patch('cleanser.ai_service.AzureOpenAI')
    def test_ai_rule_with_empty_conditions_no_index_error(self, MockAzureOpenAI):
        """
        Test that AI rules with empty conditions don't cause IndexError.
        
        This test specifically reproduces the bug where:
        - rule.conditions was an empty dict {}
        - The debug logging code tried to access conditions.get('conditions', [{}])[0]
        - When conditions.get('conditions') returned an empty list [], [0] raised IndexError
        """
        mock_client = MagicMock()
        MockAzureOpenAI.return_value = mock_client
        
        # AI returns batch response with no matches (rule doesn't apply)
        mock_client.responses.parse.return_value = create_batch_response([
            (False, "No match"),
            (False, "No match"),
        ])
        
        # This should not raise IndexError
        result = cleanse_dataset_task(
            client_id=self.client.id,
            rule_group_ids=[self.group.id],
            dataset_type='concierge',
            start_date='2025-01-01',
            end_date='2025-12-31',
            mode='replace',
            cleanse_run_id=self.cleanse_run.id
        )
        
        # Should complete without error
        self.assertEqual(result['status'], 'completed')

    @patch('cleanser.ai_service.AzureOpenAI')
    def test_ai_rule_with_conditions_empty_list_no_index_error(self, MockAzureOpenAI):
        """
        Test that AI rules with conditions having empty list don't cause IndexError.
        
        This specifically tests the case where conditions = {"conditions": []}
        """
        mock_client = MagicMock()
        MockAzureOpenAI.return_value = mock_client
        
        # Update rule to have conditions with empty list
        self.ai_delete_rule.conditions = {"conditions": []}
        self.ai_delete_rule.save()
        
        mock_client.responses.parse.return_value = create_batch_response([
            (False, "No match"),
            (False, "No match"),
        ])
        
        # This should not raise IndexError
        result = cleanse_dataset_task(
            client_id=self.client.id,
            rule_group_ids=[self.group.id],
            dataset_type='concierge',
            start_date='2025-01-01',
            end_date='2025-12-31',
            mode='replace',
            cleanse_run_id=self.cleanse_run.id
        )
        
        self.assertEqual(result['status'], 'completed')

    @patch('cleanser.ai_service.AzureOpenAI')
    def test_ai_evaluate_called_once_per_rule(self, MockAzureOpenAI):
        """
        Test that AI evaluation is only called once per rule.
        
        Previously, there was a bug where evaluate() was called twice:
        once for debug logging and once for actual evaluation.
        This wastes API calls and can cause inconsistent behavior.
        
        With batching, we expect one API call per rule (not per item).
        """
        mock_client = MagicMock()
        MockAzureOpenAI.return_value = mock_client
        
        # Disable all rules except one to test call count precisely
        self.ai_update_rule.is_active = False
        self.ai_update_rule.save()
        self.ai_split_rule.is_active = False
        self.ai_split_rule.save()
        self.ai_highlight_rule.is_active = False
        self.ai_highlight_rule.save()
        
        # Batch response for 2 items
        mock_client.responses.parse.return_value = create_batch_response([
            (False, "No match"),
            (False, "No match"),
        ])
        
        cleanse_dataset_task(
            client_id=self.client.id,
            rule_group_ids=[self.group.id],
            dataset_type='concierge',
            start_date='2025-01-01',
            end_date='2025-12-31',
            mode='replace',
            cleanse_run_id=self.cleanse_run.id
        )
        
        # With batching, AI should be called exactly once per rule (not per item)
        # 1 rule with 2 items = 1 batch API call
        self.assertEqual(mock_client.responses.parse.call_count, 1)

    @patch('cleanser.ai_service.AzureOpenAI')
    def test_ai_delete_rule_applies(self, MockAzureOpenAI):
        """Test that AI delete rule correctly marks items for deletion."""
        mock_client = MagicMock()
        MockAzureOpenAI.return_value = mock_client
        
        # Disable other rules
        self.ai_update_rule.is_active = False
        self.ai_update_rule.save()
        self.ai_split_rule.is_active = False
        self.ai_split_rule.save()
        self.ai_highlight_rule.is_active = False
        self.ai_highlight_rule.save()
        
        # Batch response: first item (pending) matches, second (completed) doesn't
        mock_client.responses.parse.return_value = create_batch_response([
            (True, "Item is pending"),
            (False, "Item is not pending"),
        ])
        
        result = cleanse_dataset_task(
            client_id=self.client.id,
            rule_group_ids=[self.group.id],
            dataset_type='concierge',
            start_date='2025-01-01',
            end_date='2025-12-31',
            mode='replace',
            cleanse_run_id=self.cleanse_run.id
        )
        
        self.assertEqual(result['status'], 'completed')
        
        # Refresh items
        self.pending_item.refresh_from_db()
        self.completed_item.refresh_from_db()
        
        # At least one item should be deleted (pending one)
        deleted_items = [self.pending_item.is_deleted, self.completed_item.is_deleted]
        self.assertTrue(any(deleted_items), "At least one item should be marked as deleted")

    @patch('cleanser.ai_service.AzureOpenAI')
    def test_ai_highlight_rule_applies(self, MockAzureOpenAI):
        """Test that AI highlight rule correctly adds highlights."""
        mock_client = MagicMock()
        MockAzureOpenAI.return_value = mock_client
        
        # Disable other rules
        self.ai_delete_rule.is_active = False
        self.ai_delete_rule.save()
        self.ai_update_rule.is_active = False
        self.ai_update_rule.save()
        self.ai_split_rule.is_active = False
        self.ai_split_rule.save()
        
        # AI returns True for all items in batch
        mock_client.responses.parse.return_value = create_batch_response([
            (True, "Item has cancel type"),
            (True, "Item has cancel type"),
        ])
        
        result = cleanse_dataset_task(
            client_id=self.client.id,
            rule_group_ids=[self.group.id],
            dataset_type='concierge',
            start_date='2025-01-01',
            end_date='2025-12-31',
            mode='replace',
            cleanse_run_id=self.cleanse_run.id
        )
        
        self.assertEqual(result['status'], 'completed')
        
        # Refresh items
        self.pending_item.refresh_from_db()
        self.completed_item.refresh_from_db()
        
        # Both items should have highlights
        self.assertIn('_highlights', self.pending_item.cleansed_data)
        self.assertIn('_highlights', self.completed_item.cleansed_data)

    @patch('cleanser.ai_service.AzureOpenAI')
    def test_ai_update_rule_applies(self, MockAzureOpenAI):
        """Test that AI update rule correctly updates field values."""
        mock_client = MagicMock()
        MockAzureOpenAI.return_value = mock_client
        
        # Disable other rules
        self.ai_delete_rule.is_active = False
        self.ai_delete_rule.save()
        self.ai_split_rule.is_active = False
        self.ai_split_rule.save()
        self.ai_highlight_rule.is_active = False
        self.ai_highlight_rule.save()
        
        # Batch response: first item (tech team) matches, second (sales team) doesn't
        mock_client.responses.parse.return_value = create_batch_response([
            (True, "Item from tech team"),
            (False, "Not from tech team"),
        ])
        
        result = cleanse_dataset_task(
            client_id=self.client.id,
            rule_group_ids=[self.group.id],
            dataset_type='concierge',
            start_date='2025-01-01',
            end_date='2025-12-31',
            mode='replace',
            cleanse_run_id=self.cleanse_run.id
        )
        
        self.assertEqual(result['status'], 'completed')
        
        # Refresh items
        self.pending_item.refresh_from_db()
        self.completed_item.refresh_from_db()
        
        # At least one item should be updated
        team_values = [
            self.pending_item.cleansed_data.get('CI ASSIGNED EMPLOYEE TEAM'),
            self.completed_item.cleansed_data.get('CI ASSIGNED EMPLOYEE TEAM')
        ]
        self.assertIn('Updated Team', team_values, "At least one item should have updated team")

    @patch('cleanser.ai_service.AzureOpenAI')
    def test_multiple_ai_rules_in_sequence(self, MockAzureOpenAI):
        """
        Test that multiple AI rules process correctly in sequence.
        
        This test verifies the full workflow with all 4 AI rule types.
        """
        mock_client = MagicMock()
        MockAzureOpenAI.return_value = mock_client
        
        # Return batch response with no matches for all rules
        mock_client.responses.parse.return_value = create_batch_response([
            (False, "No match"),
            (False, "No match"),
        ])
        
        result = cleanse_dataset_task(
            client_id=self.client.id,
            rule_group_ids=[self.group.id],
            dataset_type='concierge',
            start_date='2025-01-01',
            end_date='2025-12-31',
            mode='replace',
            cleanse_run_id=self.cleanse_run.id
        )
        
        # Should complete without error
        self.assertEqual(result['status'], 'completed')
        
        # With batching and 4 AI rules, AI should be called 4 times (once per rule)
        self.assertEqual(mock_client.responses.parse.call_count, 4)


class AIRuleConditionsEdgeCasesTest(TestCase):
    """Test edge cases for AI rule conditions handling."""
    
    def setUp(self):
        """Create test data."""
        reset_ai_service()
        self.client = CorporateClient.objects.create(name="Edge Case Client")
        self.group = RuleGroup.objects.create(
            client=self.client,
            name="Edge Case Group",
            is_active=True
        )
        self.cleanse_run = CleanseRun.objects.create(
            client=self.client,
            dataset_type='concierge',
            start_date=date(2025, 1, 1),
            end_date=date(2025, 12, 31),
            status='pending'
        )
        self.item = ConciergeItem.objects.create(
            client=self.client,
            summary_id="1",
            concierge_item_id="CI001",
            task_id="T001",
            raw_data={
                "CONCIERGE ITEM STATUS": "Pending",
                "CONCIERGE ITEM CREATED TIME EST": "15/01/2025 10:00:00"
            },
            is_cleansed=False,
            is_deleted=False
        )

    @patch('cleanser.ai_service.AzureOpenAI')
    def test_ai_rule_with_empty_dict_conditions(self, MockAzureOpenAI):
        """Test AI rule when conditions is empty dict {}."""
        Rule.objects.create(
            client=self.client,
            group=self.group,
            name="AI Rule Empty Dict",
            rule_type='AI',
            conditions={},  # Empty dict
            ai_prompt="Test prompt",
            action={"type": "delete"},
            is_active=True,
            order=1
        )
        
        mock_client = MagicMock()
        MockAzureOpenAI.return_value = mock_client
        mock_response = MagicMock()
        mock_response.output_parsed = CleansingDecision(
            applies=False, action="none", reason="No match"
        )
        mock_client.responses.parse.return_value = mock_response
        
        result = cleanse_dataset_task(
            client_id=self.client.id,
            rule_group_ids=[self.group.id],
            dataset_type='concierge',
            start_date='2025-01-01',
            end_date='2025-12-31',
            mode='replace',
            cleanse_run_id=self.cleanse_run.id
        )
        
        self.assertEqual(result['status'], 'completed')

    @patch('cleanser.ai_service.AzureOpenAI')
    def test_ai_rule_with_empty_conditions_list(self, MockAzureOpenAI):
        """Test AI rule when conditions has empty conditions list."""
        Rule.objects.create(
            client=self.client,
            group=self.group,
            name="AI Rule Empty List",
            rule_type='AI',
            conditions={"operator": "AND", "conditions": []},  # Empty conditions list
            ai_prompt="Test prompt",
            action={"type": "highlight", "color": "blue"},
            is_active=True,
            order=1
        )
        
        mock_client = MagicMock()
        MockAzureOpenAI.return_value = mock_client
        mock_response = MagicMock()
        mock_response.output_parsed = CleansingDecision(
            applies=False, action="none", reason="No match"
        )
        mock_client.responses.parse.return_value = mock_response
        
        result = cleanse_dataset_task(
            client_id=self.client.id,
            rule_group_ids=[self.group.id],
            dataset_type='concierge',
            start_date='2025-01-01',
            end_date='2025-12-31',
            mode='replace',
            cleanse_run_id=self.cleanse_run.id
        )
        
        self.assertEqual(result['status'], 'completed')


class StandardRuleDebugLoggingTest(TestCase):
    """Test that standard rules debug logging works correctly."""
    
    def setUp(self):
        """Create test data with standard rules."""
        reset_ai_service()
        self.client = CorporateClient.objects.create(name="Standard Rule Client")
        self.group = RuleGroup.objects.create(
            client=self.client,
            name="Standard Group",
            is_active=True
        )
        self.cleanse_run = CleanseRun.objects.create(
            client=self.client,
            dataset_type='concierge',
            start_date=date(2025, 1, 1),
            end_date=date(2025, 12, 31),
            status='pending'
        )
        self.item = ConciergeItem.objects.create(
            client=self.client,
            summary_id="1",
            concierge_item_id="CI001",
            task_id="T001",
            raw_data={
                "CONCIERGE ITEM STATUS": "Completed",
                "CONCIERGE ITEM CREATED TIME EST": "15/01/2025 10:00:00"
            },
            is_cleansed=False,
            is_deleted=False
        )

    def test_standard_rule_with_proper_conditions(self):
        """Test standard rule with proper conditions structure."""
        Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Standard Highlight",
            rule_type='STANDARD',
            conditions={
                "operator": "AND",
                "conditions": [
                    {"field": "CONCIERGE ITEM STATUS", "operator": "equals", "value": "Pending"}
                ]
            },
            action={"type": "highlight", "color": "red"},
            is_active=True,
            order=1
        )
        
        result = cleanse_dataset_task(
            client_id=self.client.id,
            rule_group_ids=[self.group.id],
            dataset_type='concierge',
            start_date='2025-01-01',
            end_date='2025-12-31',
            mode='replace',
            cleanse_run_id=self.cleanse_run.id
        )
        
        self.assertEqual(result['status'], 'completed')

    def test_standard_rule_with_simple_condition(self):
        """Test standard rule with simple condition (no nested conditions array)."""
        Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Simple Rule",
            rule_type='STANDARD',
            conditions={"field": "CONCIERGE ITEM STATUS", "operator": "equals", "value": "Pending"},
            action={"type": "delete"},
            is_active=True,
            order=1
        )
        
        result = cleanse_dataset_task(
            client_id=self.client.id,
            rule_group_ids=[self.group.id],
            dataset_type='concierge',
            start_date='2025-01-01',
            end_date='2025-12-31',
            mode='replace',
            cleanse_run_id=self.cleanse_run.id
        )
        
        self.assertEqual(result['status'], 'completed')

    def test_standard_rule_with_empty_conditions(self):
        """Test standard rule with empty conditions (applies to all)."""
        Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Apply to All",
            rule_type='STANDARD',
            conditions={},  # Empty - applies to all
            action={"type": "highlight", "color": "green"},
            is_active=True,
            order=1
        )
        
        result = cleanse_dataset_task(
            client_id=self.client.id,
            rule_group_ids=[self.group.id],
            dataset_type='concierge',
            start_date='2025-01-01',
            end_date='2025-12-31',
            mode='replace',
            cleanse_run_id=self.cleanse_run.id
        )
        
        self.assertEqual(result['status'], 'completed')
        
        # Item should be highlighted since rule applies to all
        self.item.refresh_from_db()
        self.assertIn('_highlights', self.item.cleansed_data)


class AIRuleActionTypeMismatchTest(TestCase):
    """
    Test that AI rules use the CONFIGURED action, not the AI's suggested action.
    
    This addresses the bug where:
    - A rule was configured with action "delete"
    - AI returned applies=True but suggested action="highlight"
    - The system incorrectly used "highlight" instead of "delete"
    """
    
    def setUp(self):
        """Create test data."""
        reset_ai_service()
        self.client = CorporateClient.objects.create(name="Action Mismatch Client")
        self.group = RuleGroup.objects.create(
            client=self.client,
            name="Action Test Group",
            is_active=True
        )
        self.cleanse_run = CleanseRun.objects.create(
            client=self.client,
            dataset_type='concierge',
            start_date=date(2025, 1, 1),
            end_date=date(2025, 12, 31),
            status='pending'
        )
        self.item = ConciergeItem.objects.create(
            client=self.client,
            summary_id="1",
            concierge_item_id="CI001",
            task_id="T001",
            raw_data={
                "CONCIERGE ITEM STATUS": "Pending",
                "CI ASSIGNED EMPLOYEE TEAM": "Technology",
                "CONCIERGE ITEM CREATED TIME EST": "15/01/2025 10:00:00"
            },
            is_cleansed=False,
            is_deleted=False
        )

    @patch('cleanser.ai_service.AzureOpenAI')
    def test_ai_delete_rule_ignores_ai_suggested_action(self, MockAzureOpenAI):
        """
        Test that when AI suggests 'highlight' but rule is configured for 'delete',
        the system uses 'delete' (the configured action).
        """
        # Create a DELETE rule
        Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Delete Rule",
            rule_type='AI',
            conditions={},
            ai_prompt="Delete pending items",
            action={"type": "delete"},  # Configured as DELETE
            is_active=True,
            order=1
        )
        
        mock_client = MagicMock()
        MockAzureOpenAI.return_value = mock_client
        
        # AI returns batch response with applies=True
        # The action suggested doesn't matter - we use configured action
        mock_client.responses.parse.return_value = create_batch_response([
            (True, "Item is pending"),
        ])
        
        result = cleanse_dataset_task(
            client_id=self.client.id,
            rule_group_ids=[self.group.id],
            dataset_type='concierge',
            start_date='2025-01-01',
            end_date='2025-12-31',
            mode='replace',
            cleanse_run_id=self.cleanse_run.id
        )
        
        self.assertEqual(result['status'], 'completed')
        
        # Item should be DELETED (configured action), not highlighted (AI suggestion)
        self.item.refresh_from_db()
        self.assertTrue(self.item.is_deleted, "Item should be deleted per rule config, not highlighted")

    @patch('cleanser.ai_service.AzureOpenAI')
    def test_ai_update_rule_uses_configured_updates(self, MockAzureOpenAI):
        """
        Test that AI update rules apply the configured field updates,
        not what AI suggests.
        """
        # Create an UPDATE rule with specific field updates
        Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Update Team Rule",
            rule_type='AI',
            conditions={},
            ai_prompt="Update tech team items",
            action={
                "type": "update",
                "updates": [
                    {"field": "CI ASSIGNED EMPLOYEE TEAM", "value": "Updated Team"},
                    {"field": "CI ASSIGNED EMPLOYEE SUBTEAM", "value": "Updated Subteam"}
                ]
            },
            is_active=True,
            order=1
        )
        
        mock_client = MagicMock()
        MockAzureOpenAI.return_value = mock_client
        
        # AI returns batch response with applies=True
        mock_client.responses.parse.return_value = create_batch_response([
            (True, "Item from tech team"),
        ])
        
        result = cleanse_dataset_task(
            client_id=self.client.id,
            rule_group_ids=[self.group.id],
            dataset_type='concierge',
            start_date='2025-01-01',
            end_date='2025-12-31',
            mode='replace',
            cleanse_run_id=self.cleanse_run.id
        )
        
        self.assertEqual(result['status'], 'completed')
        
        # Item should have UPDATED fields per rule config
        self.item.refresh_from_db()
        self.assertEqual(
            self.item.cleansed_data.get('CI ASSIGNED EMPLOYEE TEAM'),
            'Updated Team',
            "Team should be updated per rule config"
        )
        self.assertEqual(
            self.item.cleansed_data.get('CI ASSIGNED EMPLOYEE SUBTEAM'),
            'Updated Subteam',
            "Subteam should be updated per rule config"
        )
        # Should NOT be highlighted
        self.assertNotIn('_highlights', self.item.cleansed_data)

    @patch('cleanser.ai_service.AzureOpenAI')
    def test_ai_highlight_rule_uses_configured_color(self, MockAzureOpenAI):
        """
        Test that AI highlight rules use the configured color,
        not what AI suggests.
        """
        # Create a HIGHLIGHT rule with specific color
        Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Highlight Red Rule",
            rule_type='AI',
            conditions={},
            ai_prompt="Highlight pending items",
            action={"type": "highlight", "color": "red"},  # Configured as RED
            is_active=True,
            order=1
        )
        
        mock_client = MagicMock()
        MockAzureOpenAI.return_value = mock_client
        
        # AI returns batch response with applies=True
        # The color suggested doesn't matter - we use configured color
        mock_client.responses.parse.return_value = create_batch_response([
            (True, "Item is pending"),
        ])
        
        result = cleanse_dataset_task(
            client_id=self.client.id,
            rule_group_ids=[self.group.id],
            dataset_type='concierge',
            start_date='2025-01-01',
            end_date='2025-12-31',
            mode='replace',
            cleanse_run_id=self.cleanse_run.id
        )
        
        self.assertEqual(result['status'], 'completed')
        
        # Item should be highlighted with RED (configured), not yellow (AI suggestion)
        self.item.refresh_from_db()
        self.assertIn('_highlights', self.item.cleansed_data)
        highlights = self.item.cleansed_data['_highlights']
        self.assertEqual(len(highlights), 1)
        self.assertEqual(highlights[0]['color'], 'red', "Should use configured color 'red', not AI's 'yellow'")

    @patch('cleanser.ai_service.AzureOpenAI')
    def test_cleansing_log_shows_correct_action_type(self, MockAzureOpenAI):
        """
        Test that the cleansing log records the correct action type
        (from rule config, not AI suggestion).
        """
        # Create a DELETE rule
        Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Delete Rule",
            rule_type='AI',
            conditions={},
            ai_prompt="Delete pending items",
            action={"type": "delete"},
            is_active=True,
            order=1
        )
        
        mock_client = MagicMock()
        MockAzureOpenAI.return_value = mock_client
        
        # AI returns batch response - action type is determined by rule config, not AI
        mock_client.responses.parse.return_value = create_batch_response([
            (True, "Item needs attention"),
        ])
        
        cleanse_dataset_task(
            client_id=self.client.id,
            rule_group_ids=[self.group.id],
            dataset_type='concierge',
            start_date='2025-01-01',
            end_date='2025-12-31',
            mode='replace',
            cleanse_run_id=self.cleanse_run.id
        )
        
        self.item.refresh_from_db()
        
        # Check cleansing log has correct action type
        self.assertTrue(len(self.item.cleansing_log) > 0)
        log_entry = self.item.cleansing_log[0]
        self.assertEqual(
            log_entry['action_type'], 
            'delete',
            "Log should show 'delete' (configured), not 'highlight' (AI suggestion)"
        )
        # AI's reason should still be preserved
        self.assertEqual(log_entry['details'], "Item needs attention")
