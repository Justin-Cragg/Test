"""
Test rule engine enhanced functionality.
Migrated from backend/test_rules_enhanced.py
"""
import pytest
from unittest.mock import MagicMock
from rules.domain.services import RuleEngine


class MockRule:
    """Mock rule for testing RuleEngine without database."""
    def __init__(self, name, rule_type, conditions, action, ai_prompt=''):
        self.name = name
        self.rule_type = rule_type
        self.conditions = conditions
        self.action = action
        self.ai_prompt = ai_prompt


def test_rule_engine_update_multiple_fields():
    """Test that update action can modify multiple fields."""
    engine = RuleEngine()
    
    row_data = {
        "Job_Status": "Done",
        "Description": "Booking for 2 pax: John Doe and Jane Smith. Hotel: Hilton London.",
        "Passenger_Count": "2"
    }
    
    rule_update = MockRule(
        name="Update Status",
        rule_type="STANDARD",
        conditions={"field": "Job_Status", "operator": "equals", "value": "Done"},
        action={
            "type": "update",
            "updates": [
                {"field": "Job_Status", "value": "Completed"},
                {"field": "Verified", "value": "Yes"}
            ]
        }
    )
    
    # Rule should evaluate to True
    assert engine.evaluate(rule_update, row_data) is True
    
    # Apply action
    new_row, report = engine.apply_action(rule_update, row_data.copy())
    
    assert new_row['Job_Status'] == "Completed", "Job_Status should be updated"
    assert new_row['Verified'] == "Yes", "Verified field should be added"


def test_rule_engine_split_with_updates():
    """Test split action creates multiple rows with updates applied."""
    engine = RuleEngine()
    
    row_data = {
        "Job_Status": "Done",
        "Description": "Booking for 2 pax",
        "Passenger_Count": "2"
    }
    
    rule_split = MockRule(
        name="Split Pax",
        rule_type="STANDARD",
        conditions=None,
        action={
            "type": "split",
            "count": 2,
            "updates": [
                {"field": "Is_Split", "value": "True"}
            ]
        }
    )
    
    new_rows, report = engine.apply_action(rule_split, row_data.copy())
    
    assert len(new_rows) == 2, "Split should create 2 rows"
    assert new_rows[0]['Is_Split'] == "True", "Split rows should have Is_Split field"
    assert new_rows[0]['_split_index'] == 1, "First row should have split index 1"
    assert new_rows[1]['_split_index'] == 2, "Second row should have split index 2"


def test_rule_engine_ai_update_mocked():
    """Test AI update action with mocked AI service."""
    engine = RuleEngine()
    
    row_data = {
        "Job_Status": "Done",
        "Description": "Booking for 2 pax: John Doe and Jane Smith. Hotel: Hilton London.",
    }
    
    # Mock the AI service
    mock_ai_service = MagicMock()
    mock_ai_service.evaluate_row.return_value = MagicMock(applies=False) 
    mock_ai_service.get_update_value.return_value = "Hilton London"
    mock_ai_service.get_split_data.return_value = [{"field": "value"}]
    
    engine.ai_service = mock_ai_service
    
    rule_ai_update = MockRule(
        name="Extract Hotel",
        rule_type="STANDARD",
        conditions=None,
        action={
            "type": "update",
            "updates": [
                {"field": "Hotel_Name", "is_ai": True, "ai_prompt": "Extract hotel name"}
            ]
        }
    )
    
    new_row, report = engine.apply_action(rule_ai_update, row_data.copy())
    
    assert "Hotel_Name" in new_row, "AI update should add the specified field"


def test_rule_engine_update_mode_replace():
    """Test update action with replace mode (default behavior)."""
    engine = RuleEngine()
    
    row_data = {
        "Job_Status": "Pending",
        "Notes": "Original note"
    }
    
    rule_update = MockRule(
        name="Update with Replace",
        rule_type="STANDARD",
        conditions=None,
        action={
            "type": "update",
            "updates": [
                {"field": "Job_Status", "value": "Completed", "update_mode": "replace"},
                {"field": "Notes", "value": "New note"}  # Should default to replace
            ]
        }
    )
    
    new_row, report = engine.apply_action(rule_update, row_data.copy())
    
    assert new_row['Job_Status'] == "Completed", "Should replace with new value"
    assert new_row['Notes'] == "New note", "Should replace with new value (default mode)"


def test_rule_engine_update_mode_append():
    """Test update action with append mode."""
    engine = RuleEngine()
    
    row_data = {
        "Notes": "Original note"
    }
    
    rule_update = MockRule(
        name="Update with Append",
        rule_type="STANDARD",
        conditions=None,
        action={
            "type": "update",
            "updates": [
                {"field": "Notes", "value": " - Appended text", "update_mode": "append"}
            ]
        }
    )
    
    new_row, report = engine.apply_action(rule_update, row_data.copy())
    
    assert new_row['Notes'] == "Original note - Appended text", "Should append to existing value"


def test_rule_engine_update_mode_prepend():
    """Test update action with prepend mode."""
    engine = RuleEngine()
    
    row_data = {
        "Notes": "Original note"
    }
    
    rule_update = MockRule(
        name="Update with Prepend",
        rule_type="STANDARD",
        conditions=None,
        action={
            "type": "update",
            "updates": [
                {"field": "Notes", "value": "Prepended text - ", "update_mode": "prepend"}
            ]
        }
    )
    
    new_row, report = engine.apply_action(rule_update, row_data.copy())
    
    assert new_row['Notes'] == "Prepended text - Original note", "Should prepend to existing value"


def test_rule_engine_update_mode_with_ai():
    """Test AI update action respects update mode."""
    engine = RuleEngine()
    
    row_data = {
        "Description": "Booking for 2 pax: John Doe and Jane Smith. Hotel: Hilton London.",
        "Hotel_Name": "Existing Hotel"
    }
    
    # Mock the AI service
    mock_ai_service = MagicMock()
    mock_ai_service.get_update_value.return_value = " + Hilton London"
    engine.ai_service = mock_ai_service
    
    rule_ai_update_append = MockRule(
        name="Extract Hotel with Append",
        rule_type="STANDARD",
        conditions=None,
        action={
            "type": "update",
            "updates": [
                {"field": "Hotel_Name", "is_ai": True, "ai_prompt": "Extract hotel name", "update_mode": "append"}
            ]
        }
    )
    
    new_row, report = engine.apply_action(rule_ai_update_append, row_data.copy())
    
    assert new_row['Hotel_Name'] == "Existing Hotel + Hilton London", "AI update should append to existing value"


def test_rule_engine_update_mode_with_empty_field():
    """Test update modes work correctly when field is empty."""
    engine = RuleEngine()
    
    row_data = {
        "Notes": ""
    }
    
    # Test append with empty field
    rule_append = MockRule(
        name="Append to Empty",
        rule_type="STANDARD",
        conditions=None,
        action={
            "type": "update",
            "updates": [
                {"field": "Notes", "value": "New text", "update_mode": "append"}
            ]
        }
    )
    
    new_row, report = engine.apply_action(rule_append, row_data.copy())
    assert new_row['Notes'] == "New text", "Append to empty should result in just the new value"
    
    # Test prepend with empty field
    row_data2 = {"Notes": ""}
    rule_prepend = MockRule(
        name="Prepend to Empty",
        rule_type="STANDARD",
        conditions=None,
        action={
            "type": "update",
            "updates": [
                {"field": "Notes", "value": "New text", "update_mode": "prepend"}
            ]
        }
    )
    
    new_row2, report2 = engine.apply_action(rule_prepend, row_data2.copy())
    assert new_row2['Notes'] == "New text", "Prepend to empty should result in just the new value"


def test_rule_engine_split_with_update_modes():
    """Test split action respects update modes in field updates."""
    engine = RuleEngine()
    
    row_data = {
        "Job_Status": "Done",
        "Notes": "Original"
    }
    
    rule_split = MockRule(
        name="Split with Update Modes",
        rule_type="STANDARD",
        conditions=None,
        action={
            "type": "split",
            "count": 2,
            "updates": [
                {"field": "Notes", "value": " - Split", "update_mode": "append"},
                {"field": "Job_Status", "value": "Split-", "update_mode": "prepend"}
            ]
        }
    )
    
    new_rows, report = engine.apply_action(rule_split, row_data.copy())
    
    assert len(new_rows) == 2, "Split should create 2 rows"
    assert new_rows[0]['Notes'] == "Original - Split", "Split row should append to Notes"
    assert new_rows[0]['Job_Status'] == "Split-Done", "Split row should prepend to Job_Status"
    assert new_rows[1]['Notes'] == "Original - Split", "Both split rows should have same updates"
    assert new_rows[1]['Job_Status'] == "Split-Done", "Both split rows should have same updates"


def test_rule_engine_update_mode_with_zero_and_false():
    """Test update modes work correctly with 0 and False values."""
    engine = RuleEngine()
    
    # Test with numeric 0
    row_data = {
        "Count": 0
    }
    
    rule_append_zero = MockRule(
        name="Append to Zero",
        rule_type="STANDARD",
        conditions=None,
        action={
            "type": "update",
            "updates": [
                {"field": "Count", "value": " items", "update_mode": "append"}
            ]
        }
    )
    
    new_row, report = engine.apply_action(rule_append_zero, row_data.copy())
    assert new_row['Count'] == "0 items", f"Should append to '0', got '{new_row['Count']}'"
    
    # Test with boolean False
    row_data = {
        "IsActive": False
    }
    
    rule_prepend_false = MockRule(
        name="Prepend to False",
        rule_type="STANDARD",
        conditions=None,
        action={
            "type": "update",
            "updates": [
                {"field": "IsActive", "value": "Status: ", "update_mode": "prepend"}
            ]
        }
    )
    
    new_row2, report2 = engine.apply_action(rule_prepend_false, row_data.copy())
    assert new_row2['IsActive'] == "Status: False", f"Should prepend to 'False', got '{new_row2['IsActive']}'"
