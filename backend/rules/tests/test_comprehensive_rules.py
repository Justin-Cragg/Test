
from django.test import TestCase
from unittest.mock import MagicMock, patch
from rules.models import Rule, RuleGroup
from clients.models import CorporateClient
from jobs.models import ConciergeItem
from rules.domain.services import RuleEngine

class ComprehensiveRuleTests(TestCase):
    def setUp(self):
        self.client = CorporateClient.objects.create(name="Test Client")
        self.group = RuleGroup.objects.create(client=self.client, name="Test Group")
        self.engine = RuleEngine()

    def test_standard_rule_delete(self):
        """Test that a standard rule can delete an item based on a condition."""
        rule = Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Delete To Do",
            rule_type="STANDARD",
            conditions={
                "field": "concierge_item_status_name",
                "operator": "equals",
                "value": "To do"
            },
            action={"type": "delete"}
        )
        
        row_data = {
            "concierge_item_status_name": "To do",
            "concierge_item_id": "123"
        }
        
        # Evaluate
        self.assertTrue(self.engine.evaluate(rule, row_data))
        
        # Apply Action
        new_row, report = self.engine.apply_action(rule, row_data)
        
        self.assertIsNone(new_row)
        self.assertEqual(report['action_type'], 'delete')

    def test_standard_rule_highlight(self):
        """Test that a standard rule can highlight an item."""
        rule = Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Highlight VIP",
            rule_type="STANDARD",
            conditions={
                "field": "member_scheme_name",
                "operator": "contains",
                "value": "VIP"
            },
            action={"type": "highlight", "color": "red"}
        )
        
        row_data = {
            "member_scheme_name": "Super VIP Scheme",
            "concierge_item_id": "124"
        }
        
        self.assertTrue(self.engine.evaluate(rule, row_data))
        
        new_row, report = self.engine.apply_action(rule, row_data)
        
        self.assertIsNotNone(new_row)
        self.assertIn('_highlights', new_row)
        self.assertEqual(new_row['_highlights'][0]['color'], 'red')
        self.assertEqual(report['action_type'], 'highlight')

    def test_standard_rule_update(self):
        """Test that a standard rule can update a field."""
        rule = Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Update Status",
            rule_type="STANDARD",
            conditions={
                "field": "concierge_item_status_name",
                "operator": "equals",
                "value": "Pending"
            },
            action={
                "type": "update",
                "updates": [
                    {"field": "concierge_item_status_name", "value": "In Progress"}
                ]
            }
        )
        
        row_data = {
            "concierge_item_status_name": "Pending",
            "concierge_item_id": "125"
        }
        
        self.assertTrue(self.engine.evaluate(rule, row_data))
        
        new_row, report = self.engine.apply_action(rule, row_data)
        
        self.assertEqual(new_row['concierge_item_status_name'], "In Progress")
        self.assertEqual(report['action_type'], 'update')

    def test_standard_rule_split(self):
        """Test that a standard rule can split an item."""
        rule = Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Split Item",
            rule_type="STANDARD",
            conditions={
                "field": "concierge_item_category",
                "operator": "equals",
                "value": "Group Booking"
            },
            action={"type": "split", "count": 3}
        )
        
        row_data = {
            "concierge_item_category": "Group Booking",
            "concierge_item_id": "126",
            "amount": 100
        }
        
        self.assertTrue(self.engine.evaluate(rule, row_data))
        
        new_rows, report = self.engine.apply_action(rule, row_data)
        
        self.assertIsInstance(new_rows, list)
        self.assertEqual(len(new_rows), 3)
        self.assertEqual(new_rows[0]['_split_index'], 1)
        self.assertEqual(new_rows[1]['_split_index'], 2)
        self.assertEqual(new_rows[2]['_split_index'], 3)
        self.assertEqual(report['action_type'], 'split')

    def test_complex_conditions_and_or(self):
        """Test nested AND/OR conditions."""
        # (Status='To do' OR Status='Pending') AND (Category='Dining')
        conditions = {
            "operator": "AND",
            "conditions": [
                {
                    "operator": "OR",
                    "conditions": [
                        {"field": "status", "operator": "equals", "value": "To do"},
                        {"field": "status", "operator": "equals", "value": "Pending"}
                    ]
                },
                {"field": "category", "operator": "equals", "value": "Dining"}
            ]
        }
        
        rule = Rule.objects.create(
            client=self.client,
            name="Complex Rule",
            rule_type="STANDARD",
            conditions=conditions,
            action={"type": "highlight"}
        )
        
        # Case 1: Match (To do, Dining)
        self.assertTrue(self.engine.evaluate(rule, {"status": "To do", "category": "Dining"}))
        
        # Case 2: Match (Pending, Dining)
        self.assertTrue(self.engine.evaluate(rule, {"status": "Pending", "category": "Dining"}))
        
        # Case 3: No Match (Complete, Dining)
        self.assertFalse(self.engine.evaluate(rule, {"status": "Complete", "category": "Dining"}))
        
        # Case 4: No Match (To do, Hotel)
        self.assertFalse(self.engine.evaluate(rule, {"status": "To do", "category": "Hotel"}))

    def test_ai_rule_evaluation_and_action(self):
        """Test AI rule evaluation and action application."""
        # Setup Mock
        mock_service_instance = MagicMock()
        
        # Mock decision object
        mock_decision = MagicMock()
        mock_decision.applies = True
        mock_decision.action = 'highlight'
        mock_decision.highlight_color = 'blue'
        mock_decision.reason = "Found sensitive data"
        
        mock_service_instance.evaluate_row.return_value = mock_decision
        
        # Inject mock into engine
        self.engine.ai_service = mock_service_instance

        rule = Rule.objects.create(
            client=self.client,
            name="AI Check",
            rule_type="AI",
            ai_prompt="Check for sensitive data",
            action={'type': 'highlight', 'color': 'blue'}
        )
        
        row_data = {"description": "Some sensitive info"}
        
        # Evaluate
        # Note: In the current implementation, evaluate() calls AI and caches the decision
        self.assertTrue(self.engine.evaluate(rule, row_data))
        
        # Verify AI service was called
        mock_service_instance.evaluate_row.assert_called_with(row_data, "Check for sensitive data")
        
        # Check if decision was cached (implementation detail, but good to verify)
        self.assertIn('_ai_decision', row_data)
        
        # Apply Action
        new_row, report = self.engine.apply_action(rule, row_data)
        
        self.assertIn('_highlights', new_row)
        self.assertEqual(new_row['_highlights'][0]['color'], 'blue')
        self.assertEqual(report['action_type'], 'highlight')
        self.assertEqual(report['details'], "Found sensitive data")

    def test_standard_rule_regex(self):
        """Test regex operator."""
        rule = Rule.objects.create(
            client=self.client,
            name="Regex Rule",
            rule_type="STANDARD",
            conditions={
                "field": "code",
                "operator": "regex",
                "value": r"^[A-Z]{3}-\d{3}$" # Matches ABC-123
            },
            action={"type": "highlight"}
        )
        
        self.assertTrue(self.engine.evaluate(rule, {"code": "ABC-123"}))
        # Regex is case-insensitive by default in the implementation
        self.assertTrue(self.engine.evaluate(rule, {"code": "abc-123"})) 
        self.assertFalse(self.engine.evaluate(rule, {"code": "123-ABC"}))

