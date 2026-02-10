import os
import json
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from openai import AzureOpenAI
from pydantic import BaseModel, Field
from typing import Optional, Literal, List, Dict, Any, Tuple

logger = logging.getLogger(__name__)


class CleansingDecision(BaseModel):
    applies: bool = Field(description="Whether the rule applies to this row based on the criteria.")
    action: Literal["none", "highlight", "delete", "split", "change_text"] = Field(description="The action to take if the rule applies.")
    reason: str = Field(description="The reason for the decision.")
    split_count: Optional[int] = Field(description="Number of copies to split into, if action is split. Default to 2 if not specified.", default=None)
    changed_text: Optional[str] = Field(description="The new text value if action is change_text.", default=None)
    target_field: Optional[str] = Field(description="The field to change if action is change_text.", default=None)
    highlight_color: Optional[str] = Field(description="Color to highlight if action is highlight.", default="yellow")


class RowDecision(BaseModel):
    """Decision for a single row in a batch."""
    row_index: int = Field(description="The index of the row in the batch (0-based).")
    applies: bool = Field(description="Whether the rule applies to this row.")
    reason: str = Field(description="The reason for the decision.")


class BatchCleansingDecision(BaseModel):
    """Batch response containing decisions for multiple rows."""
    decisions: List[RowDecision] = Field(description="List of decisions for each row in the batch.")


class FieldValue(BaseModel):
    field: str = Field(description="The name of the field.")
    value: str = Field(description="The value of the field.")


class RowData(BaseModel):
    fields: List[FieldValue] = Field(description="List of fields for this row.")


class SplitDataResult(BaseModel):
    rows: List[RowData] = Field(description="List of rows resulting from the split.")


class UpdateValueResult(BaseModel):
    value: str = Field(description="The extracted or transformed value.")


# Singleton instance holder
_ai_service_instance = None


def get_ai_service() -> 'AIService':
    """Get or create the singleton AIService instance."""
    global _ai_service_instance
    if _ai_service_instance is None:
        _ai_service_instance = AIService()
    return _ai_service_instance


def reset_ai_service():
    """Reset the singleton instance. Used for testing."""
    global _ai_service_instance
    _ai_service_instance = None


class AIService:
    """AI Service for rule evaluation using Azure OpenAI."""
    
    # Default batch size for processing rows
    DEFAULT_BATCH_SIZE = 100
    # Maximum parallel workers for rule processing
    MAX_PARALLEL_WORKERS = 4
    
    def __init__(self):
        self.client = AzureOpenAI(
            api_key=os.getenv("AZURE_OPENAI_API_KEY"),
            api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview"),
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT")
        )
        self.deployment_name = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4o")

    def evaluate_row(self, row_data: dict, prompt_template: str) -> CleansingDecision:
        """
        Evaluates a single row using AI against a prompt.
        For batch processing, use evaluate_rows_batch() instead.
        """
        # Format the row data for the prompt
        row_context = json.dumps(row_data, indent=2)
        
        system_prompt = """
        You are an expert data cleansing assistant. 
        Your goal is to evaluate a row of data against a specific rule or criteria provided by the user.
        You must determine if the rule applies and what action to take.
        """
        
        user_prompt = f"""
        Rule Criteria: {prompt_template}
        
        Data Row:
        {row_context}
        
        Evaluate if the rule applies to this row and what action should be taken.
        """

        try:
            response = self.client.responses.parse(
                model=self.deployment_name,
                input=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                text_format=CleansingDecision,
            )
            return response.output_parsed
        except Exception as e:
            logger.error(f"AI Evaluation Error: {e}")
            # Fallback to no action on error
            return CleansingDecision(applies=False, action="none", reason=f"Error: {str(e)}")

    def evaluate_rows_batch(
        self, 
        rows: List[Tuple[int, dict]], 
        prompt_template: str
    ) -> Dict[int, CleansingDecision]:
        """
        Evaluates multiple rows in a single API call.
        
        Args:
            rows: List of tuples (item_id, row_data) to evaluate
            prompt_template: The AI prompt/rule criteria
            
        Returns:
            Dict mapping item_id to CleansingDecision
        """
        if not rows:
            return {}
        
        # Format all rows for the batch prompt
        rows_context = []
        item_id_to_index = {}
        for idx, (item_id, row_data) in enumerate(rows):
            # Filter out internal fields for cleaner AI evaluation
            clean_data = {k: v for k, v in row_data.items() if not k.startswith('_')}
            rows_context.append({
                "row_index": idx,
                "data": clean_data
            })
            item_id_to_index[idx] = item_id
        
        system_prompt = """
        You are an expert data cleansing assistant.
        You will receive multiple rows of data and must evaluate each one against the given rule criteria.
        Return a decision for EVERY row indicating whether the rule applies and why.
        """
        
        user_prompt = f"""
        Rule Criteria: {prompt_template}
        
        Data Rows (evaluate each one):
        {json.dumps(rows_context, indent=2)}
        
        For each row, determine if the rule applies and provide the reason.
        Return decisions for ALL {len(rows)} rows.
        """

        try:
            response = self.client.responses.parse(
                model=self.deployment_name,
                input=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                text_format=BatchCleansingDecision,
            )
            
            # Map batch response back to item IDs
            results = {}
            batch_decisions = response.output_parsed.decisions
            
            for row_decision in batch_decisions:
                item_id = item_id_to_index.get(row_decision.row_index)
                if item_id is not None:
                    # Convert RowDecision to CleansingDecision
                    results[item_id] = CleansingDecision(
                        applies=row_decision.applies,
                        action="none",  # Action comes from rule config, not AI
                        reason=row_decision.reason
                    )
            
            # Fill in missing rows with non-matching decisions (partial failure handling)
            for idx, item_id in item_id_to_index.items():
                if item_id not in results:
                    logger.warning(f"Missing decision for item {item_id}, defaulting to no-match")
                    results[item_id] = CleansingDecision(
                        applies=False,
                        action="none",
                        reason="No decision returned from AI (partial batch failure)"
                    )
            
            return results
            
        except Exception as e:
            logger.error(f"AI Batch Evaluation Error: {e}")
            # Return error decisions for all rows
            return {
                item_id_to_index[idx]: CleansingDecision(
                    applies=False, 
                    action="none", 
                    reason=f"Batch error: {str(e)}"
                )
                for idx in item_id_to_index
            }

    def evaluate_rows_batch_chunked(
        self, 
        rows: List[Tuple[int, dict]], 
        prompt_template: str,
        batch_size: int = None
    ) -> Dict[int, CleansingDecision]:
        """
        Evaluates rows in chunks to stay within API limits.
        
        Args:
            rows: List of tuples (item_id, row_data) to evaluate
            prompt_template: The AI prompt/rule criteria
            batch_size: Number of rows per API call (default: DEFAULT_BATCH_SIZE)
            
        Returns:
            Dict mapping item_id to CleansingDecision
        """
        if batch_size is None:
            batch_size = self.DEFAULT_BATCH_SIZE
            
        all_results = {}
        
        # Process in chunks
        for i in range(0, len(rows), batch_size):
            chunk = rows[i:i + batch_size]
            chunk_results = self.evaluate_rows_batch(chunk, prompt_template)
            all_results.update(chunk_results)
            
        return all_results

    def evaluate_multiple_rules_parallel(
        self, 
        rows: List[Tuple[int, dict]], 
        rules: List[Any],
        batch_size: int = None
    ) -> Dict[int, Dict[int, CleansingDecision]]:
        """
        Evaluates multiple AI rules against all rows in parallel.
        
        Args:
            rows: List of tuples (item_id, row_data) to evaluate
            rules: List of Rule objects with ai_prompt attribute
            batch_size: Number of rows per API call
            
        Returns:
            Dict mapping rule_id -> {item_id -> CleansingDecision}
        """
        if not rows or not rules:
            return {}
        
        results = {}
        
        def evaluate_rule(rule):
            """Evaluate a single rule against all rows."""
            rule_results = self.evaluate_rows_batch_chunked(
                rows, 
                rule.ai_prompt,
                batch_size
            )
            return rule.id, rule_results
        
        # Run rules in parallel using ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=self.MAX_PARALLEL_WORKERS) as executor:
            futures = {
                executor.submit(evaluate_rule, rule): rule 
                for rule in rules
            }
            
            for future in as_completed(futures):
                rule = futures[future]
                try:
                    rule_id, rule_results = future.result()
                    results[rule_id] = rule_results
                    logger.info(f"Completed batch evaluation for rule '{rule.name}' ({rule_id})")
                except Exception as e:
                    logger.error(f"Error evaluating rule '{rule.name}': {e}")
                    # Store error results for this rule
                    results[rule.id] = {
                        item_id: CleansingDecision(
                            applies=False,
                            action="none",
                            reason=f"Rule evaluation error: {str(e)}"
                        )
                        for item_id, _ in rows
                    }
        
        return results

    def get_update_value(self, row_data: dict, prompt: str) -> str:
        system_prompt = "You are a data cleaning assistant. You will be given a data row (JSON) and a prompt to extract or transform a value."
        user_prompt = f"Data: {json.dumps(row_data)}\n\nTask: {prompt}"
        
        try:
            response = self.client.responses.parse(
                model=self.deployment_name,
                input=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                text_format=UpdateValueResult,
            )
            return response.output_parsed.value
        except Exception as e:
            logger.error(f"AI Update Error: {e}")
            return ""

    def get_split_data(self, row_data: dict, prompt: str) -> List[dict]:
        system_prompt = "You are a data cleaning assistant. You will be given a data row and a task to split it into multiple rows. Return the unique data for each new row."
        user_prompt = f"Data: {json.dumps(row_data)}\n\nTask: {prompt}"
        
        try:
            response = self.client.responses.parse(
                model=self.deployment_name,
                input=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                text_format=SplitDataResult,
            )
            # Convert back to list of dicts
            result = []
            for row in response.output_parsed.rows:
                row_dict = {f.field: f.value for f in row.fields}
                result.append(row_dict)
            return result
        except Exception as e:
            logger.error(f"AI Split Error: {e}")
            return []
