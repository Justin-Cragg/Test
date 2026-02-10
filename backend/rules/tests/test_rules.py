import pytest
from rules.domain.services import RuleEngine
from rules.models import Rule

class MockRule:
    def __init__(self, conditions, action, rule_type='STANDARD', name='Test Rule'):
        self.conditions = conditions
        self.action = action
        self.rule_type = rule_type
        self.name = name

def test_rule_engine_evaluate_simple():
    engine = RuleEngine()
    rule = MockRule(
        conditions={"field": "status", "operator": "equals", "value": "done"},
        action={"type": "highlight"}
    )
    
    row = {"status": "done", "id": 1}
    assert engine.evaluate(rule, row) == True
    
    row_fail = {"status": "pending", "id": 2}
    assert engine.evaluate(rule, row_fail) == False

def test_rule_engine_evaluate_contains():
    engine = RuleEngine()
    rule = MockRule(
        conditions={"field": "desc", "operator": "contains", "value": "urgent"},
        action={"type": "highlight"}
    )
    
    row = {"desc": "This is urgent request"}
    assert engine.evaluate(rule, row) == True
    
    row_fail = {"desc": "Normal request"}
    assert engine.evaluate(rule, row_fail) == False

def test_rule_engine_apply_action_highlight():
    engine = RuleEngine()
    rule = MockRule(
        conditions={},
        action={"type": "highlight", "color": "red"}
    )
    row = {"status": "done"}
    
    new_row, report = engine.apply_action(rule, row)
    assert new_row['_highlights'][0]['color'] == 'red'
    assert report['action_type'] == 'highlight'

def test_rule_engine_apply_action_delete():
    engine = RuleEngine()
    rule = MockRule(
        conditions={},
        action={"type": "delete"}
    )
    row = {"status": "done"}
    
    new_row, report = engine.apply_action(rule, row)
    assert new_row is None
    assert report['action_type'] == 'delete'
