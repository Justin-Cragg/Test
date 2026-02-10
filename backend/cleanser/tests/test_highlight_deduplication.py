"""
Test that highlight rules don't duplicate highlights when running in continue mode.
"""
import pytest
from django.test import TestCase
from clients.models import CorporateClient
from rules.models import Rule, RuleGroup
from rules.domain.services import RuleEngine
from jobs.models import ConciergeItem
from cleanser.models import CleanseRun
from datetime import date


class HighlightDeduplicationTest(TestCase):
    """Test that highlights are not duplicated when re-running the same rule."""
    
    def setUp(self):
        """Create test client and rules."""
        self.client = CorporateClient.objects.create(
            name="Test Client"
        )
        
        # Create a highlight rule
        self.highlight_rule = Rule.objects.create(
            client=self.client,
            name="Highlight Pending Items",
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
        
        # Create a test concierge item
        self.item = ConciergeItem.objects.create(
            client=self.client,
            concierge_item_id="TEST001",
            raw_data={
                "CONCIERGE ITEM STATUS": "Pending",
                "CONCIERGE ITEM SUBJECT": "Test Item"
            },
            is_cleansed=False,
            is_deleted=False
        )
    
    def test_highlight_not_duplicated_on_continue(self):
        """Test that running the same highlight rule twice doesn't duplicate highlights."""
        engine = RuleEngine()
        
        # First run - should add highlight
        current_data = self.item.raw_data.copy()
        
        if engine.evaluate(self.highlight_rule, current_data):
            new_data, report = engine.apply_action(self.highlight_rule, current_data)
            self.item.cleansed_data = new_data
            self.item.cleansing_log = [report]
            self.item.is_cleansed = True
            self.item.save()
        
        # Verify first highlight was added
        self.assertIn('_highlights', self.item.cleansed_data)
        self.assertEqual(len(self.item.cleansed_data['_highlights']), 1)
        self.assertEqual(self.item.cleansed_data['_highlights'][0]['rule'], "Highlight Pending Items")
        self.assertEqual(self.item.cleansed_data['_highlights'][0]['color'], "yellow")
        
        # Second run (continue mode) - should NOT add duplicate highlight
        current_data = self.item.cleansed_data.copy()
        
        if engine.evaluate(self.highlight_rule, current_data):
            new_data, report = engine.apply_action(self.highlight_rule, current_data)
            self.item.cleansed_data = new_data
            self.item.save()
        
        # Verify NO duplicate highlight was added
        self.assertEqual(len(self.item.cleansed_data['_highlights']), 1)
        self.assertEqual(self.item.cleansed_data['_highlights'][0]['rule'], "Highlight Pending Items")
    
    def test_different_rule_adds_new_highlight(self):
        """Test that a different rule can add its own highlight."""
        engine = RuleEngine()
        
        # First rule - highlight yellow
        current_data = self.item.raw_data.copy()
        
        if engine.evaluate(self.highlight_rule, current_data):
            new_data, report = engine.apply_action(self.highlight_rule, current_data)
            current_data = new_data
        
        # Verify first highlight
        self.assertEqual(len(current_data['_highlights']), 1)
        self.assertEqual(current_data['_highlights'][0]['color'], "yellow")
        
        # Create a second highlight rule with different color
        highlight_rule_2 = Rule.objects.create(
            client=self.client,
            name="Highlight Test Items",
            rule_type='STANDARD',
            conditions={
                "field": "CONCIERGE ITEM SUBJECT",
                "operator": "contains",
                "value": "Test"
            },
            action={
                "type": "highlight",
                "color": "red"
            },
            is_active=True,
            order=2
        )
        
        # Second rule - should add red highlight
        if engine.evaluate(highlight_rule_2, current_data):
            new_data, report = engine.apply_action(highlight_rule_2, current_data)
            current_data = new_data
        
        # Verify BOTH highlights are present
        self.assertEqual(len(current_data['_highlights']), 2)
        colors = [h['color'] for h in current_data['_highlights']]
        self.assertIn('yellow', colors)
        self.assertIn('red', colors)
    
    def test_same_rule_different_color_adds_new_highlight(self):
        """Test that the same rule with a different color adds a new highlight."""
        engine = RuleEngine()
        
        # First run with yellow
        current_data = self.item.raw_data.copy()
        
        if engine.evaluate(self.highlight_rule, current_data):
            new_data, report = engine.apply_action(self.highlight_rule, current_data)
            current_data = new_data
        
        # Verify yellow highlight
        self.assertEqual(len(current_data['_highlights']), 1)
        self.assertEqual(current_data['_highlights'][0]['color'], "yellow")
        
        # Change the rule's color to red
        self.highlight_rule.action = {
            "type": "highlight",
            "color": "red"
        }
        self.highlight_rule.save()
        
        # Second run with red color
        if engine.evaluate(self.highlight_rule, current_data):
            new_data, report = engine.apply_action(self.highlight_rule, current_data)
            current_data = new_data
        
        # Verify BOTH highlights are present (same rule but different color)
        self.assertEqual(len(current_data['_highlights']), 2)
        colors = [h['color'] for h in current_data['_highlights']]
        self.assertEqual(colors.count('yellow'), 1)
        self.assertEqual(colors.count('red'), 1)
