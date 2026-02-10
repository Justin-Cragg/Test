from django.test import TestCase
from rules.models import Rule, RuleGroup
from rules.domain.services import RuleEngine
from clients.models import CorporateClient
from jobs.models import Job
import json

class RuleEngineVerificationTest(TestCase):
    def setUp(self):
        self.client = CorporateClient.objects.create(name="Test Client")
        self.engine = RuleEngine()
        self.job_data = {
            "Job_Status": "Done",
            "Description": "This is an admin job for a hotel.",
            "Country": "UK",
            "City": "London"
        }

    def test_recursive_conditions(self):
        # Rule: (Status=Done AND Country=UK) OR (City=Paris)
        conditions = {
            "operator": "OR",
            "conditions": [
                {
                    "operator": "AND",
                    "conditions": [
                        {"field": "Job_Status", "operator": "equals", "value": "Done"},
                        {"field": "Country", "operator": "equals", "value": "UK"}
                    ]
                },
                {"field": "City", "operator": "equals", "value": "Paris"}
            ]
        }
        rule = Rule.objects.create(
            client=self.client,
            name="Complex Rule",
            conditions=conditions,
            action={"type": "highlight", "color": "red"}
        )
        
        # Should match (Done + UK)
        self.assertTrue(self.engine.evaluate(rule, self.job_data))
        
        # Change data to fail first part but match second (Paris)
        paris_data = self.job_data.copy()
        paris_data["Country"] = "USA"
        paris_data["City"] = "Paris"
        self.assertTrue(self.engine.evaluate(rule, paris_data))
        
        # Fail both
        fail_data = self.job_data.copy()
        fail_data["Country"] = "USA"
        fail_data["City"] = "New York"
        self.assertFalse(self.engine.evaluate(rule, fail_data))

    def test_action_update(self):
        rule = Rule.objects.create(
            client=self.client,
            name="Update Rule",
            conditions={}, # Always apply
            action={"type": "update", "field": "Job_Status", "value": "Verified"}
        )
        
        new_data, report = self.engine.apply_action(rule, self.job_data.copy())
        self.assertEqual(new_data["Job_Status"], "Verified")
        self.assertIn("Updated: Job_Status", report["details"])

    def test_action_split(self):
        rule = Rule.objects.create(
            client=self.client,
            name="Split Rule",
            conditions={},
            action={"type": "split", "count": 3}
        )
        
        new_rows, report = self.engine.apply_action(rule, self.job_data.copy())
        self.assertIsInstance(new_rows, list)
        self.assertEqual(len(new_rows), 3)
        self.assertEqual(new_rows[0]["_split_index"], 1)
        self.assertEqual(new_rows[2]["_split_index"], 3)

    def test_action_delete(self):
        rule = Rule.objects.create(
            client=self.client,
            name="Delete Rule",
            conditions={},
            action={"type": "delete"}
        )
        
        new_data, report = self.engine.apply_action(rule, self.job_data.copy())
        self.assertIsNone(new_data)
