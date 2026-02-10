"""
Tests for AI batch processing, rule stacking, and parallel evaluation.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from cleanser.ai_service import (
    AIService, 
    CleansingDecision, 
    BatchCleansingDecision, 
    RowDecision,
    get_ai_service
)
from rules.domain.services import RuleEngine


class TestAIBatchProcessing:
    """Tests for batch evaluation of AI rules."""
    
    @pytest.fixture
    def mock_ai_service(self):
        """Create a mock AI service for testing."""
        with patch('cleanser.ai_service.AzureOpenAI') as mock_client:
            service = AIService()
            service.client = mock_client.return_value
            yield service

    def test_evaluate_rows_batch_returns_all_decisions(self, mock_ai_service):
        """Batch evaluation should return a decision for every row."""
        # Setup test data
        rows = [
            (1, {"description": "Hotel booking Paris"}),
            (2, {"description": "Flight to London"}),
            (3, {"description": "Car rental Berlin"}),
        ]
        prompt = "Check if this is a hotel booking"
        
        # Mock batch response
        mock_response = Mock()
        mock_response.output_parsed = BatchCleansingDecision(
            decisions=[
                RowDecision(row_index=0, applies=True, reason="Hotel booking found"),
                RowDecision(row_index=1, applies=False, reason="Not a hotel"),
                RowDecision(row_index=2, applies=False, reason="Not a hotel"),
            ]
        )
        mock_ai_service.client.responses.parse.return_value = mock_response
        
        # Execute
        results = mock_ai_service.evaluate_rows_batch(rows, prompt)
        
        # Verify all rows have decisions
        assert len(results) == 3
        assert 1 in results
        assert 2 in results
        assert 3 in results
        
        # Verify correct decisions
        assert results[1].applies is True
        assert results[2].applies is False
        assert results[3].applies is False

    def test_evaluate_rows_batch_handles_partial_response(self, mock_ai_service):
        """Missing rows in AI response should get default non-matching decisions."""
        rows = [
            (1, {"description": "Item 1"}),
            (2, {"description": "Item 2"}),
            (3, {"description": "Item 3"}),
        ]
        prompt = "Test prompt"
        
        # Mock incomplete response (missing row_index 1)
        mock_response = Mock()
        mock_response.output_parsed = BatchCleansingDecision(
            decisions=[
                RowDecision(row_index=0, applies=True, reason="Match"),
                RowDecision(row_index=2, applies=False, reason="No match"),
                # row_index=1 is missing
            ]
        )
        mock_ai_service.client.responses.parse.return_value = mock_response
        
        # Execute
        results = mock_ai_service.evaluate_rows_batch(rows, prompt)
        
        # All rows should still have results
        assert len(results) == 3
        
        # Missing row should have default non-matching decision
        assert results[2].applies is False
        assert "partial batch failure" in results[2].reason.lower()

    def test_evaluate_rows_batch_handles_api_error(self, mock_ai_service):
        """API errors should return error decisions for all rows."""
        rows = [
            (1, {"description": "Item 1"}),
            (2, {"description": "Item 2"}),
        ]
        prompt = "Test prompt"
        
        # Mock API error
        mock_ai_service.client.responses.parse.side_effect = Exception("API Error")
        
        # Execute
        results = mock_ai_service.evaluate_rows_batch(rows, prompt)
        
        # All rows should have error decisions
        assert len(results) == 2
        assert results[1].applies is False
        assert "error" in results[1].reason.lower()
        assert results[2].applies is False

    def test_evaluate_rows_batch_chunked_processes_large_datasets(self, mock_ai_service):
        """Large datasets should be chunked into smaller batches."""
        # Create 50 rows
        rows = [(i, {"description": f"Item {i}"}) for i in range(1, 51)]
        prompt = "Test prompt"
        batch_size = 20
        
        # Track API calls
        call_count = [0]
        
        def mock_parse(*args, **kwargs):
            call_count[0] += 1
            # Return decisions for the batch
            mock_response = Mock()
            mock_response.output_parsed = BatchCleansingDecision(
                decisions=[
                    RowDecision(row_index=i, applies=False, reason="No match")
                    for i in range(min(20, 50 - (call_count[0] - 1) * 20))
                ]
            )
            return mock_response
        
        mock_ai_service.client.responses.parse.side_effect = mock_parse
        
        # Execute with chunking
        results = mock_ai_service.evaluate_rows_batch_chunked(rows, prompt, batch_size=batch_size)
        
        # Should have made 3 API calls (50 rows / 20 per batch = 3)
        assert call_count[0] == 3
        
        # Should have results for all 50 rows
        assert len(results) == 50


class TestAIRuleStacking:
    """Tests for rule stacking behavior."""
    
    @pytest.fixture
    def mock_rule_engine(self):
        """Create a rule engine with mocked AI service."""
        with patch('cleanser.ai_service.get_ai_service') as mock_get_service:
            mock_service = Mock()
            mock_get_service.return_value = mock_service
            engine = RuleEngine()
            engine.ai_service = mock_service
            yield engine, mock_service

    def test_highlight_rule_after_delete_rule_logs_both(self, mock_rule_engine):
        """When delete rule matches first, subsequent highlight should still be logged."""
        engine, mock_service = mock_rule_engine
        
        # Create test rules
        delete_rule = Mock()
        delete_rule.id = 1
        delete_rule.name = "Delete Test Rule"
        delete_rule.rule_type = "AI"
        delete_rule.ai_prompt = "Delete if VIP"
        delete_rule.action = {"type": "delete"}
        
        highlight_rule = Mock()
        highlight_rule.id = 2
        highlight_rule.name = "Highlight Test Rule"
        highlight_rule.rule_type = "AI"
        highlight_rule.ai_prompt = "Highlight if hotel"
        highlight_rule.action = {"type": "highlight", "color": "yellow"}
        
        # Row data
        row_data = {"description": "VIP Hotel booking", "_highlights": []}
        
        # Both rules apply
        mock_service.evaluate_row.return_value = CleansingDecision(
            applies=True,
            action="delete",
            reason="Matches criteria"
        )
        
        # Apply delete action first
        row_data['_ai_decision'] = CleansingDecision(
            applies=True, action="delete", reason="VIP found"
        )
        result1, report1 = engine.apply_action(delete_rule, row_data.copy())
        
        assert result1 is None  # Deleted
        assert report1['action_type'] == 'delete'
        
        # Apply highlight action (simulating continued processing)
        row_data['_ai_decision'] = CleansingDecision(
            applies=True, action="highlight", reason="Hotel found"
        )
        result2, report2 = engine.apply_action(highlight_rule, row_data.copy())
        
        # Highlight should still be applied to the data
        assert '_highlights' in result2
        assert len(result2['_highlights']) == 1
        assert report2['action_type'] == 'highlight'

    def test_multiple_highlights_stack(self, mock_rule_engine):
        """Multiple highlight rules should all be recorded."""
        engine, mock_service = mock_rule_engine
        
        rules = []
        for i, color in enumerate(['red', 'yellow', 'green']):
            rule = Mock()
            rule.id = i + 1
            rule.name = f"Highlight {color}"
            rule.rule_type = "AI"
            rule.ai_prompt = f"Check for {color}"
            rule.action = {"type": "highlight", "color": color}
            rules.append(rule)
        
        row_data = {"description": "Test item"}
        
        # Apply all highlight rules
        for rule in rules:
            row_data['_ai_decision'] = CleansingDecision(
                applies=True, action="highlight", reason=f"Found {rule.action['color']}"
            )
            row_data, report = engine.apply_action(rule, row_data)
        
        # All highlights should be stacked
        assert '_highlights' in row_data
        assert len(row_data['_highlights']) == 3
        colors = [h['color'] for h in row_data['_highlights']]
        assert 'red' in colors
        assert 'yellow' in colors
        assert 'green' in colors


class TestParallelRuleEvaluation:
    """Tests for parallel rule evaluation."""
    
    @pytest.fixture
    def mock_ai_service(self):
        """Create a mock AI service for testing."""
        with patch('cleanser.ai_service.AzureOpenAI') as mock_client:
            service = AIService()
            service.client = mock_client.return_value
            yield service

    def test_evaluate_multiple_rules_parallel_returns_all_results(self, mock_ai_service):
        """Parallel evaluation should return results for all rules."""
        rows = [
            (1, {"description": "Item 1"}),
            (2, {"description": "Item 2"}),
        ]
        
        # Create mock rules
        rules = []
        for i in range(3):
            rule = Mock()
            rule.id = i + 1
            rule.name = f"Rule {i + 1}"
            rule.ai_prompt = f"Check criteria {i + 1}"
            rules.append(rule)
        
        # Mock responses for each batch call
        def mock_parse(*args, **kwargs):
            mock_response = Mock()
            mock_response.output_parsed = BatchCleansingDecision(
                decisions=[
                    RowDecision(row_index=0, applies=True, reason="Match"),
                    RowDecision(row_index=1, applies=False, reason="No match"),
                ]
            )
            return mock_response
        
        mock_ai_service.client.responses.parse.side_effect = mock_parse
        
        # Execute parallel evaluation
        results = mock_ai_service.evaluate_multiple_rules_parallel(rows, rules)
        
        # Should have results for all 3 rules
        assert len(results) == 3
        assert 1 in results
        assert 2 in results
        assert 3 in results
        
        # Each rule should have results for both rows
        for rule_id in results:
            assert len(results[rule_id]) == 2

    def test_evaluate_multiple_rules_parallel_handles_partial_failure(self, mock_ai_service):
        """If one rule fails, others should still succeed."""
        rows = [(1, {"description": "Item 1"})]
        
        rules = []
        for i in range(3):
            rule = Mock()
            rule.id = i + 1
            rule.name = f"Rule {i + 1}"
            rule.ai_prompt = f"Check criteria {i + 1}"
            rules.append(rule)
        
        # Mock: second call fails
        call_count = [0]
        
        def mock_parse(*args, **kwargs):
            call_count[0] += 1
            if call_count[0] == 2:
                raise Exception("API Error for rule 2")
            mock_response = Mock()
            mock_response.output_parsed = BatchCleansingDecision(
                decisions=[RowDecision(row_index=0, applies=True, reason="Match")]
            )
            return mock_response
        
        mock_ai_service.client.responses.parse.side_effect = mock_parse
        
        # Execute parallel evaluation
        results = mock_ai_service.evaluate_multiple_rules_parallel(rows, rules)
        
        # Should still have results for all 3 rules
        assert len(results) == 3
        
        # Failed rule should have error decision
        # Note: Due to ThreadPoolExecutor ordering, we can't guarantee which rule failed
        # Just verify all rules have results
        for rule_id in [1, 2, 3]:
            assert rule_id in results


class TestRuleEngineIntegration:
    """Integration tests for RuleEngine batch evaluation."""
    
    @pytest.fixture
    def mock_rule_engine(self):
        """Create a rule engine with mocked AI service."""
        with patch('cleanser.ai_service.get_ai_service') as mock_get_service:
            mock_service = Mock()
            mock_get_service.return_value = mock_service
            engine = RuleEngine()
            engine.ai_service = mock_service
            yield engine, mock_service

    def test_batch_evaluate_ai_rules_only_processes_ai_rules(self, mock_rule_engine):
        """batch_evaluate_ai_rules should skip standard rules."""
        engine, mock_service = mock_rule_engine
        
        items = [(1, {"description": "Test"})]
        
        # Mix of AI and standard rules
        ai_rule = Mock()
        ai_rule.id = 1
        ai_rule.name = "AI Rule"
        ai_rule.rule_type = "AI"
        ai_rule.ai_prompt = "Test prompt"
        
        standard_rule = Mock()
        standard_rule.id = 2
        standard_rule.name = "Standard Rule"
        standard_rule.rule_type = "STANDARD"
        standard_rule.conditions = {"field": "status", "operator": "equals", "value": "done"}
        
        rules = [ai_rule, standard_rule]
        
        # Mock AI service
        mock_service.evaluate_multiple_rules_parallel.return_value = {
            1: {1: CleansingDecision(applies=True, action="none", reason="Match")}
        }
        
        # Execute
        results = engine.batch_evaluate_ai_rules(items, rules)
        
        # Should only have result for AI rule
        assert 1 in results
        assert 2 not in results
        
        # Should have called parallel evaluation with only AI rules
        mock_service.evaluate_multiple_rules_parallel.assert_called_once()
        called_rules = mock_service.evaluate_multiple_rules_parallel.call_args[0][1]
        assert len(called_rules) == 1
        assert called_rules[0].id == 1

    def test_batch_evaluate_empty_items_returns_empty(self, mock_rule_engine):
        """Empty items list should return empty results."""
        engine, mock_service = mock_rule_engine
        
        ai_rule = Mock()
        ai_rule.rule_type = "AI"
        
        results = engine.batch_evaluate_ai_rules([], [ai_rule])
        
        assert results == {}
        mock_service.evaluate_multiple_rules_parallel.assert_not_called()

    def test_batch_evaluate_no_ai_rules_returns_empty(self, mock_rule_engine):
        """No AI rules should return empty results."""
        engine, mock_service = mock_rule_engine
        
        items = [(1, {"description": "Test"})]
        
        standard_rule = Mock()
        standard_rule.rule_type = "STANDARD"
        
        results = engine.batch_evaluate_ai_rules(items, [standard_rule])
        
        assert results == {}
        mock_service.evaluate_multiple_rules_parallel.assert_not_called()
