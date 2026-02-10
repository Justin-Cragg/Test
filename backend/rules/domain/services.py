import re
import json
import os
import logging
from typing import List, Dict, Any, Tuple
from config.logging_config import get_structured_logger, log_with_context, PerformanceTimer

logger = get_structured_logger(__name__)


class RuleEngine:
    def __init__(self):
        from cleanser.ai_service import get_ai_service
        self.ai_service = get_ai_service()

    def batch_evaluate_ai_rules(
        self, 
        items: List[Tuple[int, dict]], 
        rules: List[Any],
        batch_size: int = 20
    ) -> Dict[int, Dict[int, Any]]:
        """
        Pre-evaluate all AI rules against all items in batches.
        
        Args:
            items: List of tuples (item_id, row_data)
            rules: List of Rule objects
            batch_size: Number of rows per API call
            
        Returns:
            Dict mapping rule_id -> {item_id -> CleansingDecision}
        """
        # Filter to only AI rules
        ai_rules = [r for r in rules if r.rule_type == 'AI']
        
        if not ai_rules or not items:
            return {}
        
        log_with_context(
            logger, logging.INFO, "Batch evaluating AI rules",
            ai_rule_count=len(ai_rules),
            item_count=len(items),
            batch_size=batch_size
        )
        
        # Use parallel evaluation for AI rules with performance tracking
        with PerformanceTimer(logger, "ai_batch_evaluation", 
                             rule_count=len(ai_rules), 
                             item_count=len(items)):
            return self.ai_service.evaluate_multiple_rules_parallel(
                items, 
                ai_rules,
                batch_size
            )

    def evaluate(self, rule, row_data):
        """
        Evaluates a rule against a row of data.
        Returns True if the rule applies, False otherwise.
        """
        if rule.rule_type == 'AI':
            # AI rules are evaluated during the action phase or here if we want to pre-filter.
            # For now, we'll delegate to the AI service during the action phase to avoid double calls,
            # OR we can call it here and cache the result.
            # Given the requirement: "If the job looks to contain... then Rule Action", 
            # the condition IS the AI prompt.
            
            decision = self.ai_service.evaluate_row(row_data, rule.ai_prompt)
            
            if decision.applies:
                # Cache the decision in the row for the action phase
                row_data['_ai_decision'] = decision
                return True
            return False
        
        conditions = rule.conditions
        if not conditions:
            return True # No conditions means apply to all

        return self._evaluate_condition_group(conditions, row_data)

    def _evaluate_condition_group(self, group, row_data):
        """
        Evaluates a group of conditions (AND/OR).
        Structure example:
        {
            "operator": "AND",
            "conditions": [
                {"field": "Job_Status", "operator": "equals", "value": "Done"},
                {"operator": "OR", "conditions": [...]}
            ]
        }
        Or simple condition (legacy support or simple UI):
        {"field": "Job_Status", "operator": "equals", "value": "Done"}
        """
        # Handle simple condition (leaf node)
        if 'field' in group:
            return self._evaluate_single_condition(group, row_data)

        operator = group.get('operator', 'AND').upper()
        conditions = group.get('conditions', [])

        if not conditions:
            return True

        results = [self._evaluate_condition_group(cond, row_data) for cond in conditions]

        if operator == 'AND':
            return all(results)
        elif operator == 'OR':
            return any(results)
        
        return False

    def _evaluate_single_condition(self, condition, row_data):
        field = condition.get('field')
        operator = condition.get('operator')
        value = condition.get('value')
        
        # Handle "is blank" or "is not blank" which might not have a value
        if operator == 'is_blank':
            return not row_data.get(field)
        elif operator == 'is_not_blank':
            return bool(row_data.get(field))

        if not field or field not in row_data:
            return False
        
        cell_value = str(row_data[field]).lower()
        target_value = str(value).lower()

        if operator == 'equals':
            return cell_value == target_value
        elif operator == 'not_equals':
            return cell_value != target_value
        elif operator == 'contains':
            return target_value in cell_value
        elif operator == 'does_not_contain':
            return target_value not in cell_value
        elif operator == 'begins_with':
            return cell_value.startswith(target_value)
        elif operator == 'ends_with':
            return cell_value.endswith(target_value)
        elif operator == 'regex':
            try:
                # Use threading with timeout to prevent ReDoS attacks
                # Note: This approach is cross-platform (works on Windows unlike signal.alarm)
                # Limitation: The regex thread continues in background after timeout,
                # but since it's daemon, it won't prevent process termination.
                # The performance impact is minimal as Python's GIL limits actual parallelism.
                # For stricter control, consider using subprocess with timeout in future.
                import threading
                
                result_container = {'result': False, 'error': None}
                
                def regex_match():
                    try:
                        result_container['result'] = bool(re.search(target_value, cell_value, re.IGNORECASE))
                    except Exception as e:
                        result_container['error'] = str(e)
                
                thread = threading.Thread(target=regex_match)
                thread.daemon = True  # Daemon thread won't prevent process exit
                thread.start()
                thread.join(timeout=1.0)  # 1 second timeout
                
                if thread.is_alive():
                    # Timeout occurred - thread continues but is daemon so will be cleaned up
                    return False
                
                if result_container['error']:
                    # Regex error occurred
                    return False
                
                return result_container['result']
            except Exception:
                return False
        
        return False

    def apply_action(self, rule, row_data):
        """
        Applies the rule's action to the row data.
        Returns a tuple: (modified_row_or_list, action_report)
        modified_row_or_list: Can be a single dict (row), a list of dicts (split), or None (delete).
        """
        report = {
            "rule_name": rule.name,
            "action_type": None,
            "details": ""
        }

        if rule.rule_type == 'AI':
            decision = row_data.pop('_ai_decision', None)
            # If we didn't cache it (e.g. re-evaluating), call AI again (should be avoided)
            if not decision:
                 decision = self.ai_service.evaluate_row(row_data, rule.ai_prompt)
                 if not decision.applies:
                     report['details'] = "AI rule did not apply."
                     return row_data, report

            # Use the rule's configured action, NOT the AI's suggested action
            # The AI only determines IF the rule applies; the action comes from rule configuration
            action = rule.action
            report['action_type'] = action.get('type')
            report['details'] = decision.reason  # Keep AI's reasoning as the explanation
            
            return self._apply_single_action(row_data, action, report)

        # Standard Actions
        action = rule.action
        report['action_type'] = action.get('type')
        return self._apply_single_action(row_data, action, report)

    def _apply_single_action(self, row_data, action, report):
        """
        Apply the defined action to the row data.
        """
        action_type = action.get('type')
        
        if action_type == 'highlight':
            if '_highlights' not in row_data:
                row_data['_highlights'] = []
            
            # Check if this rule already highlighted this item
            rule_name = report['rule_name']
            highlight_color = action.get('color', 'yellow')
            already_highlighted = any(
                h.get('rule') == rule_name and h.get('color') == highlight_color 
                for h in row_data['_highlights']
            )
            
            if not already_highlighted:
                row_data['_highlights'].append({
                    "color": highlight_color,
                    "rule": rule_name
                })
                if not report['details']:
                    report['details'] = f"Highlighted {highlight_color}"
            else:
                # Already highlighted by this rule, skip
                if not report['details']:
                    report['details'] = f"Already highlighted {highlight_color} (skipped duplicate)"
                    
            return row_data, report
            
        elif action_type == 'delete':
            if not report['details']:
                report['details'] = "Marked for deletion"
            return None, report
            
        elif action_type == 'update':
            updates = action.get('updates', [])
            # Backward compatibility for old single update format
            if 'field' in action and 'value' in action:
                updates.append({'field': action['field'], 'value': action['value']})
            
            changes = []
            for update in updates:
                target_field = update.get('field')
                new_value = update.get('value')
                is_ai = update.get('is_ai', False)
                ai_prompt = update.get('ai_prompt', '')
                update_mode = update.get('update_mode', 'replace')  # Default to 'replace' for backward compatibility

                if target_field: # Allow creating new fields if they don't exist? For now assume yes or existing.
                    old_value = row_data.get(target_field, '')
                    
                    if is_ai and ai_prompt:
                        # Call AI to get the new value
                        # We'll pass the whole row context
                        try:
                            ai_result = self.get_ai_update_value(row_data, ai_prompt)
                            # Apply update mode to AI result as well
                            final_value = self._apply_update_mode(old_value, ai_result, update_mode)
                            row_data[target_field] = final_value
                            changes.append(f"{target_field}: '{old_value}' -> '{final_value}' (AI, {update_mode})")
                        except Exception as e:
                            changes.append(f"Failed to AI update {target_field}: {str(e)}")
                    else:
                        # Apply update mode
                        final_value = self._apply_update_mode(old_value, new_value, update_mode)
                        row_data[target_field] = final_value
                        changes.append(f"{target_field}: '{old_value}' -> '{final_value}' ({update_mode})")
            
            report['details'] = "Updated: " + ", ".join(changes)
            return row_data, report
        
        elif action_type == 'split':
            is_ai_split = action.get('is_ai_split', False)
            ai_split_prompt = action.get('ai_split_prompt', '')
            updates = action.get('updates', [])

            new_rows = []
            
            if is_ai_split and ai_split_prompt:
                # AI Split Logic
                try:
                    split_data_list = self.get_ai_split_data(row_data, ai_split_prompt)
                    # split_data_list should be a list of dictionaries representing the new rows (or partial updates for them)
                    
                    for i, split_item in enumerate(split_data_list):
                        new_row = row_data.copy()
                        new_row['_split_index'] = i + 1
                        # Apply the data returned by AI
                        for k, v in split_item.items():
                            new_row[k] = v
                        
                        # Apply manual updates if any (though AI split usually covers this, we can still apply overrides)
                        for update in updates:
                             if update.get('field'):
                                old_val = new_row.get(update['field'], '')
                                update_mode = update.get('update_mode', 'replace')
                                new_row[update['field']] = self._apply_update_mode(old_val, update['value'], update_mode)
                        
                        new_rows.append(new_row)
                    
                    report['details'] = f"AI Split into {len(new_rows)} rows"

                except Exception as e:
                    report['details'] = f"AI Split failed: {str(e)}"
                    return [row_data], report # Return original if fail
            else:
                # Standard Split
                count = int(action.get('count', 2))
                for i in range(count):
                    new_row = row_data.copy()
                    new_row['_split_index'] = i + 1
                    
                    # Apply updates to split rows
                    for update in updates:
                        target_field = update.get('field')
                        new_value = update.get('value')
                        is_ai = update.get('is_ai', False)
                        ai_prompt = update.get('ai_prompt', '')
                        update_mode = update.get('update_mode', 'replace')

                        if target_field:
                            old_val = new_row.get(target_field, '')
                            if is_ai and ai_prompt:
                                try:
                                    # Note: This might be slow if we call AI for every split row. 
                                    # Ideally we'd batch or context aware, but for now per-row.
                                    ai_result = self.get_ai_update_value(new_row, ai_prompt)
                                    new_row[target_field] = self._apply_update_mode(old_val, ai_result, update_mode)
                                except Exception:
                                    pass
                            else:
                                new_row[target_field] = self._apply_update_mode(old_val, new_value, update_mode)

                    new_rows.append(new_row)
                report['details'] = f"Split into {count} rows"
            
            return new_rows, report
            
        return row_data, report

    def _apply_update_mode(self, old_value, new_value, mode):
        """
        Apply the update mode to combine old and new values.
        
        Args:
            old_value: The existing value (string or convertible to string)
            new_value: The new value to apply (string or convertible to string)
            mode: One of 'replace', 'append', or 'prepend'
            
        Returns:
            The combined value according to the mode
        """
        old_str = str(old_value) if old_value is not None else ''
        new_str = str(new_value) if new_value is not None else ''
        
        if mode == 'append':
            return old_str + new_str
        elif mode == 'prepend':
            return new_str + old_str
        else:  # 'replace' or any other value defaults to replace
            return new_str
    
    def get_ai_update_value(self, row_data, prompt):
        return self.ai_service.get_update_value(row_data, prompt)

    def get_ai_split_data(self, row_data, prompt):
        return self.ai_service.get_split_data(row_data, prompt)
