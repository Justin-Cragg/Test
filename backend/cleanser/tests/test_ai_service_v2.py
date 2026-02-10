import unittest
from unittest.mock import MagicMock, patch
import os
import sys

# Add backend to path so imports work
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cleanser.ai_service import AIService, CleansingDecision, UpdateValueResult, SplitDataResult, RowData, FieldValue

class TestAIServiceV2(unittest.TestCase):
    @patch('cleanser.ai_service.AzureOpenAI')
    def test_evaluate_row(self, MockAzureOpenAI):
        # Setup mock
        mock_client = MagicMock()
        MockAzureOpenAI.return_value = mock_client
        
        # Setup response
        mock_response = MagicMock()
        mock_response.output_parsed = CleansingDecision(
            applies=True,
            action='highlight',
            reason='Test reason',
            highlight_color='red'
        )
        mock_client.responses.parse.return_value = mock_response
        
        service = AIService()
        row_data = {"field": "value"}
        decision = service.evaluate_row(row_data, "Test prompt")
        
        self.assertTrue(decision.applies)
        self.assertEqual(decision.action, 'highlight')
        self.assertEqual(decision.highlight_color, 'red')
        
        # Verify call
        mock_client.responses.parse.assert_called_once()
        call_args = mock_client.responses.parse.call_args
        # Check model if env var not set, it defaults to gpt-4o
        self.assertEqual(call_args.kwargs['text_format'], CleansingDecision)

    @patch('cleanser.ai_service.AzureOpenAI')
    def test_get_update_value(self, MockAzureOpenAI):
        mock_client = MagicMock()
        MockAzureOpenAI.return_value = mock_client
        
        mock_response = MagicMock()
        mock_response.output_parsed = UpdateValueResult(value="New Value")
        mock_client.responses.parse.return_value = mock_response
        
        service = AIService()
        result = service.get_update_value({"field": "old"}, "Update prompt")
        
        self.assertEqual(result, "New Value")
        mock_client.responses.parse.assert_called_once()

    @patch('cleanser.ai_service.AzureOpenAI')
    def test_get_split_data(self, MockAzureOpenAI):
        mock_client = MagicMock()
        MockAzureOpenAI.return_value = mock_client
        
        mock_response = MagicMock()
        mock_response.output_parsed = SplitDataResult(
            rows=[
                RowData(fields=[FieldValue(field="f1", value="v1")]),
                RowData(fields=[FieldValue(field="f1", value="v2")])
            ]
        )
        mock_client.responses.parse.return_value = mock_response
        
        service = AIService()
        result = service.get_split_data({"f1": "v"}, "Split prompt")
        
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]['f1'], 'v1')
        self.assertEqual(result[1]['f1'], 'v2')
        mock_client.responses.parse.assert_called_once()

if __name__ == '__main__':
    unittest.main()
