import pandas as pd
from jobs.models import Job, ConciergeItem
from rules.models import Rule
from rules.domain.services import RuleEngine
from .models import CleanseRun
from .utils import filter_items_in_date_range
from datetime import datetime

class CleanserService:
    def run_cleansing(self, client, rule_ids=None):
        """
        Runs cleansing rules on uncleansed items (Jobs and ConciergeItems) for the client.
        """
        if rule_ids:
            rules = Rule.objects.filter(id__in=rule_ids, client=client).order_by('order')
        else:
            rules = Rule.objects.filter(client=client, is_active=True).order_by('order')
            
        engine = RuleEngine()
        
        results = {
            "processed": 0,
            "changes": 0,
            "deleted": 0,
            "split": 0
        }
        
        # Process Jobs
        jobs = Job.objects.filter(client=client, is_cleansed=False)
        self._process_items(jobs, rules, engine, results)
        
        # Process Concierge Items
        concierge_items = ConciergeItem.objects.filter(client=client, is_cleansed=False)
        self._process_items(concierge_items, rules, engine, results)
                
        return results

    def _process_items(self, items, rules, engine, results):
        """
        Helper to process a queryset of items (Job or ConciergeItem) against rules.
        """
        for item in items:
            current_row = item.raw_data.copy()
            log = []
            deleted = False
            split_rows = None
            
            for rule in rules:
                if engine.evaluate(rule, current_row):
                    # Apply action
                    new_row, report = engine.apply_action(rule, current_row)
                    
                    if report:
                        log.append(report)
                        results["changes"] += 1
                    
                    if new_row is None:
                        # Deleted
                        deleted = True
                        results["deleted"] += 1
                        break 
                    
                    if isinstance(new_row, list):
                        # Split
                        split_rows = new_row
                        results["split"] += 1
                        break 
                    
                    current_row = new_row
            
            # Save results
            item.cleansing_log = log
            item.is_cleansed = True
            results["processed"] += 1
            
            if deleted:
                item.is_deleted = True
                item.cleansed_data = {} 
            elif split_rows:
                item.cleansed_data = {"_split_rows": split_rows}
            else:
                item.cleansed_data = current_row
                
            item.save()

    def generate_output(self, client, run_id=None, dataset_type=None, 
                       start_date=None, end_date=None, aggregate_all_runs=False):
        """
        Generates the 3 output files: Clean Data, Change Log, Summary.
        Returns a dictionary with file paths or buffers.
        
        Args:
            client: The client to generate output for
            run_id: Optional - If provided, shows changes only from this specific run
            dataset_type: Optional - 'job' or 'concierge'
            start_date: Optional - Start date for period filtering
            end_date: Optional - End date for period filtering
            aggregate_all_runs: If True with dates, aggregates all runs in the period (for Download Results button)
        """
        import os
        from django.conf import settings
        
        clean_rows = []
        change_log_rows = []
        total_items_count = 0
        deleted_items_count = 0
        
        # Determine what items and changes to include
        if run_id:
            # Specific run download: get all items that have log entries for this run
            # The cleanse_run FK might point to a later run, but cleansing_log contains run_id
            run = CleanseRun.objects.filter(id=run_id).first()
            if not run:
                # Return empty output
                return self._save_output_files(client, [], [], 0, 0)
            
            if dataset_type == 'job' or run.dataset_type == 'job':
                jobs = Job.objects.filter(client=client, is_cleansed=True)
                concierge_items = []
            elif dataset_type == 'concierge' or run.dataset_type == 'concierge':
                jobs = []
                concierge_items = ConciergeItem.objects.filter(client=client, is_cleansed=True)
            else:
                jobs = Job.objects.filter(client=client, is_cleansed=True)
                concierge_items = ConciergeItem.objects.filter(client=client, is_cleansed=True)
            
            # Filter items by date range of the run
            if run.start_date and run.end_date:
                if jobs:
                    jobs = filter_items_in_date_range(jobs, 'job', run.start_date, run.end_date)
                if concierge_items:
                    concierge_items = filter_items_in_date_range(concierge_items, 'concierge', run.start_date, run.end_date)
            
            # Process items but only include log entries from this specific run
            self._process_items_for_specific_run(
                jobs, 'job_id', run_id, clean_rows, change_log_rows
            )
            self._process_items_for_specific_run(
                concierge_items, 'concierge_item_id', run_id, clean_rows, change_log_rows
            )
            
            # Count items that had changes in this run
            total_items_count = len(set(row.get('Item_ID') for row in change_log_rows))
            deleted_items_count = len([row for row in change_log_rows if row.get('Action') == 'Deleted'])
            
        elif aggregate_all_runs and start_date and end_date:
            # Download Results: aggregate all runs in the period
            # Get all runs in the date range
            runs_in_period = CleanseRun.objects.filter(
                client=client,
                status='completed',
                start_date__lte=end_date,
                end_date__gte=start_date
            )
            
            if dataset_type:
                runs_in_period = runs_in_period.filter(dataset_type=dataset_type)
            
            run_ids = list(runs_in_period.values_list('id', flat=True))
            
            # Get items based on dataset_type
            if dataset_type == 'job':
                items = Job.objects.filter(client=client, is_cleansed=True)
                items = filter_items_in_date_range(list(items), 'job', start_date, end_date)
                self._process_items_for_period(
                    items, 'job_id', run_ids, clean_rows, change_log_rows
                )
            elif dataset_type == 'concierge':
                items = ConciergeItem.objects.filter(client=client, is_cleansed=True)
                items = filter_items_in_date_range(list(items), 'concierge', start_date, end_date)
                self._process_items_for_period(
                    items, 'concierge_item_id', run_ids, clean_rows, change_log_rows
                )
            else:
                jobs = Job.objects.filter(client=client, is_cleansed=True)
                jobs = filter_items_in_date_range(list(jobs), 'job', start_date, end_date)
                concierge_items = ConciergeItem.objects.filter(client=client, is_cleansed=True)
                concierge_items = filter_items_in_date_range(list(concierge_items), 'concierge', start_date, end_date)
                
                self._process_items_for_period(
                    jobs, 'job_id', run_ids, clean_rows, change_log_rows
                )
                self._process_items_for_period(
                    concierge_items, 'concierge_item_id', run_ids, clean_rows, change_log_rows
                )
            
            total_items_count = len(set(row.get('Item_ID') for row in change_log_rows))
            deleted_items_count = len([row for row in change_log_rows if row.get('Action') == 'Deleted'])
            
        else:
            # Legacy behavior - only approved items (original functionality)
            jobs = Job.objects.filter(client=client, is_cleansed=True, is_approved=True)
            concierge_items = ConciergeItem.objects.filter(client=client, is_cleansed=True, is_approved=True)
            
            self._process_items_for_output_legacy(jobs, 'job_id', clean_rows, change_log_rows)
            self._process_items_for_output_legacy(concierge_items, 'concierge_item_id', clean_rows, change_log_rows)
            
            total_items_count = jobs.count() + concierge_items.count()
            deleted_items_count = jobs.filter(is_deleted=True).count() + concierge_items.filter(is_deleted=True).count()
        
        return self._save_output_files(client, clean_rows, change_log_rows, total_items_count, deleted_items_count)

    def _process_items_for_specific_run(self, items, id_field, run_id, clean_rows, change_log_rows):
        """
        Process items for a specific run download.
        Only include change log entries from this specific run.
        Include deleted items in the change log.
        """
        processed_item_ids = set()
        
        for item in items:
            item_id = getattr(item, id_field)
            
            # Get log entries only for this run
            run_logs = [log for log in (item.cleansing_log or []) if log.get('run_id') == run_id]
            
            if not run_logs:
                # No changes from this run for this item
                continue
            
            processed_item_ids.add(item_id)
            
            # Check if this item was deleted by this run
            was_deleted_by_this_run = any(
                log.get('action_type', '').lower() == 'delete'
                for log in run_logs
            )
            
            # Add deleted items to change log
            if item.is_deleted and was_deleted_by_this_run:
                change_log_rows.append({
                    "Item_ID": item_id,
                    "Type": item.__class__.__name__,
                    "Action": "Deleted",
                    "Rule": run_logs[-1].get('rule_name', 'Unknown') if run_logs else "Unknown",
                    "Details": run_logs[-1].get('details', '') if run_logs else ""
                })
            else:
                # Add change log entries for this run
                for log in run_logs:
                    change_log_rows.append({
                        "Item_ID": item_id,
                        "Type": item.__class__.__name__,
                        "Action": log.get('action_type', ''),
                        "Rule": log.get('rule_name', ''),
                        "Details": log.get('details', '')
                    })
            
            # Add to clean rows if not deleted
            if not item.is_deleted:
                if "_split_rows" in (item.cleansed_data or {}):
                    for split_row in item.cleansed_data["_split_rows"]:
                        clean_rows.append(split_row)
                elif item.cleansed_data:
                    clean_rows.append(item.cleansed_data)

    def _process_items_for_period(self, items, id_field, run_ids, clean_rows, change_log_rows):
        """
        Process items for a period download (aggregated across all runs in period).
        Includes all change log entries from any of the specified runs.
        """
        for item in items:
            item_id = getattr(item, id_field)
            
            # Get log entries for any of the runs in the period
            period_logs = [
                log for log in (item.cleansing_log or []) 
                if log.get('run_id') in run_ids
            ]
            
            if not period_logs:
                # No changes from runs in this period
                continue
            
            # Check if item was deleted by any run in the period
            was_deleted_in_period = any(
                log.get('action_type', '').lower() == 'delete'
                for log in period_logs
            )
            
            # Add deleted items to change log
            if item.is_deleted and was_deleted_in_period:
                change_log_rows.append({
                    "Item_ID": item_id,
                    "Type": item.__class__.__name__,
                    "Action": "Deleted",
                    "Rule": period_logs[-1].get('rule_name', 'Unknown') if period_logs else "Unknown",
                    "Details": period_logs[-1].get('details', '') if period_logs else ""
                })
            else:
                # Add all change log entries from this period
                for log in period_logs:
                    change_log_rows.append({
                        "Item_ID": item_id,
                        "Type": item.__class__.__name__,
                        "Action": log.get('action_type', ''),
                        "Rule": log.get('rule_name', ''),
                        "Details": log.get('details', '')
                    })
            
            # Add to clean rows if not deleted
            if not item.is_deleted:
                if "_split_rows" in (item.cleansed_data or {}):
                    for split_row in item.cleansed_data["_split_rows"]:
                        clean_rows.append(split_row)
                elif item.cleansed_data:
                    clean_rows.append(item.cleansed_data)

    def _process_items_for_output_legacy(self, items, id_field, clean_rows, change_log_rows):
        """
        Legacy processing for approved items output.
        Maintains backward compatibility.
        """
        for item in items:
            item_id = getattr(item, id_field)
            
            if item.is_deleted:
                change_log_rows.append({
                    "Item_ID": item_id,
                    "Type": item.__class__.__name__,
                    "Action": "Deleted",
                    "Rule": "Multiple" if len(item.cleansing_log) > 1 else (item.cleansing_log[0]['rule_name'] if item.cleansing_log else "Unknown"),
                    "Details": ""
                })
                continue
            
            if "_split_rows" in (item.cleansed_data or {}):
                for split_row in item.cleansed_data["_split_rows"]:
                    clean_rows.append(split_row)
                change_log_rows.append({
                    "Item_ID": item_id,
                    "Type": item.__class__.__name__,
                    "Action": "Split",
                    "Rule": "Split Rule",
                    "Details": ""
                })
            elif item.cleansed_data:
                clean_rows.append(item.cleansed_data)
            
            for log in (item.cleansing_log or []):
                change_log_rows.append({
                    "Item_ID": item_id,
                    "Type": item.__class__.__name__,
                    "Action": log.get('action_type', ''),
                    "Rule": log.get('rule_name', ''),
                    "Details": log.get('details', '')
                })

    def _save_output_files(self, client, clean_rows, change_log_rows, total_items, deleted_items):
        """
        Save output DataFrames to Excel files.
        """
        import os
        from django.conf import settings
        
        # Create DataFrames
        df_clean = pd.DataFrame(clean_rows)
        df_changes = pd.DataFrame(change_log_rows)
        
        # Summary
        summary_data = {
            "Total Items Processed": [total_items],
            "Items Deleted": [deleted_items],
            "Items Remaining": [len(clean_rows)],
            "Total Changes": [len(change_log_rows)]
        }
        df_summary = pd.DataFrame(summary_data)
        
        # Save to files
        output_dir = os.path.join(settings.BASE_DIR, 'media', 'reports', str(client.id))
        os.makedirs(output_dir, exist_ok=True)
        
        clean_path = os.path.join(output_dir, 'clean_data.xlsx')
        changes_path = os.path.join(output_dir, 'change_log.xlsx')
        summary_path = os.path.join(output_dir, 'summary.xlsx')
        
        df_clean.to_excel(clean_path, index=False)
        df_changes.to_excel(changes_path, index=False)
        df_summary.to_excel(summary_path, index=False)
        
        return {
            "clean_data": clean_path,
            "change_log": changes_path,
            "summary": summary_path
        }
