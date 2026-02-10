"""
Shared Export Service for generating data exports.
Used by cleanser, review, and analytics modules.
"""
import os
import pandas as pd
from django.conf import settings
from jobs.models import Job, ConciergeItem
from clients.models import CorporateClient
from .utils import filter_items_in_date_range

class ExportService:
    """
    Centralized service for generating data exports.
    Generates a single multi-tab Excel file.
    """
    
    def generate_export(
        self,
        client_ids: list,
        dataset_type: str = 'all',
        start_date=None,
        end_date=None,
        run_ids: list = None,
        include_original: bool = True,
        include_summary: bool = True
    ) -> dict:
        """
        Generate a single Excel export file with multiple tabs.
        
        Args:
            client_ids: List of client IDs to export
            dataset_type: 'job', 'concierge', or 'all'
            start_date: Optional start date for filtering
            end_date: Optional end date for filtering
            run_ids: Optional list of specific run IDs to filter logs/items
            include_original: Kept for compatibility, always included in tab if available.
            include_summary: Kept for compatibility, always included in tab if available.
            
        Returns:
            dict with 'filepath' and legacy 'zip_path' keys for compatibility
        """
        # Initialize aggregators
        all_original = []
        all_cleansed = []
        all_deleted = []
        all_applied_rules = []
        all_stats = []
        
        # Process each client
        for client_id in client_ids:
            try:
                client = CorporateClient.objects.get(id=client_id)
            except CorporateClient.DoesNotExist:
                continue
            
            # Process client data
            c_original, c_cleansed, c_deleted, c_rules, c_stats = self._process_client_v2(
                client=client,
                dataset_type=dataset_type,
                start_date=start_date,
                end_date=end_date,
                run_ids=run_ids
            )
            
            # Aggregate results
            all_original.extend(c_original)
            all_cleansed.extend(c_cleansed)
            all_deleted.extend(c_deleted)
            all_applied_rules.extend(c_rules)
            all_stats.append(c_stats)
        
        # Create multi-tab Excel file
        result = self._create_multitab_excel(
            client_ids=client_ids,
            original_data=all_original,
            cleansed_data=all_cleansed,
            deleted_data=all_deleted,
            applied_rules=all_applied_rules,
            stats_data=all_stats,
            start_date=start_date,
            end_date=end_date
        )
        
        # Add legacy keys to minimize breakage if caller assumes zip
        result['zip_path'] = result['filepath'] 
        result['filename'] = os.path.basename(result['filepath'])
        return result

    def _process_client_v2(
        self,
        client,
        dataset_type: str,
        start_date,
        end_date,
        run_ids: list = None
    ) -> tuple:
        """
        Process a single client's data for the multi-tab export.
        
        Returns:
            Tuple of (original, cleansed, deleted, applied_rules, stats_dict)
        """
        original_rows = []
        cleansed_rows = []
        deleted_rows = []
        applied_rules_rows = []
        
        stats = {
            'Client': client.name,
            'Total Items': 0,
            'Cleansed Items': 0,
            'Deleted Items': 0,
            'Items with Changes': 0
        }
        
        # 1. Fetch Items
        items_to_process = []
        
        if dataset_type in ['job', 'all']:
            jobs = Job.objects.filter(client=client)
            if start_date and end_date:
                jobs = filter_items_in_date_range(jobs, 'job', start_date, end_date)
            else:
                jobs = list(jobs)
            items_to_process.extend([(j, 'job_id', 'Job') for j in jobs])
        
        if dataset_type in ['concierge', 'all']:
            concierge = ConciergeItem.objects.filter(client=client)
            if start_date and end_date:
                concierge = filter_items_in_date_range(concierge, 'concierge', start_date, end_date)
            else:
                concierge = list(concierge)
            items_to_process.extend([(c, 'concierge_item_id', 'ConciergeItem') for c in concierge])
            
        # 2. Iterate Items
        for item, id_field, item_type in items_to_process:
            item_id = getattr(item, id_field)
            stats['Total Items'] += 1
            
            # Filter logs
            item_logs = item.cleansing_log or []
            if run_ids:
                # include specific run_ids OR None (Manual)
                filtered_logs = [
                    log for log in item_logs 
                    if log.get('run_id') in run_ids or log.get('run_id') is None
                ]
            else:
                filtered_logs = item_logs

            # Determine if this item is relevant if run_ids are provided
            # If run_ids are provided, we generally want items that were processed in those runs
            # OR manual modifications.
            # If filtered_logs is empty, and item is cleansed... maybe irrelevant for 'Applied Rules' but might be for 'Original'.
            # We'll include in Original/Cleansed lists regardless, but 'Applied Rules' depends on filtered logs.
            
            has_changes = len(filtered_logs) > 0
            if has_changes:
                stats['Items with Changes'] += 1

            # --- Tab 1: Original Data ---
            raw = item.raw_data.copy() if item.raw_data else {}
            raw['_item_id'] = item_id
            raw['_item_type'] = item_type
            raw['_client'] = client.name
            original_rows.append(raw)
            
            # --- Tab 2: Cleansed Data ---
            if not item.is_deleted:
                stats['Cleansed Items'] += 1
                
                # Base for cleansed row
                if item.cleansed_data:
                    c_data = item.cleansed_data.copy()
                else:
                    c_data = item.raw_data.copy() if item.raw_data else {}

                # Handle _highlights for "Highlight Reason"
                highlights = c_data.get('_highlights', [])
                highlight_reason_parts = []
                seen_rules = set()
                seen_strings = set()
                
                if isinstance(highlights, list):
                    for h in highlights:
                        if isinstance(h, dict):
                            rule = h.get('rule', 'Unknown')
                            # Deduplicate by rule name regardless of color
                            if rule not in seen_rules:
                                seen_rules.add(rule)
                                color = h.get('color', 'marked')
                                part = f"{rule}: {color}"
                                highlight_reason_parts.append(part)
                        elif isinstance(h, str):
                            # Deduplicate string highlights separately
                            if h not in seen_strings:
                                seen_strings.add(h)
                                highlight_reason_parts.append(h)

                highlight_reason_str = "; ".join(highlight_reason_parts)
                
                # Construct clean row
                clean_row = {}
                # Put Highlight Reason first
                clean_row['Highlight Reason'] = highlight_reason_str
                
                # Add rest of data, excluding internals
                for k, v in c_data.items():
                    if not k.startswith('_'):
                        clean_row[k] = v
                        
                # Add standard meta
                clean_row['_item_id'] = item_id
                clean_row['_item_type'] = item_type
                clean_row['_client'] = client.name
                
                cleansed_rows.append(clean_row)

            # --- Tab 3: Deleted Jobs ---
            if item.is_deleted:
                stats['Deleted Items'] += 1
                
                # Find deletion reason
                del_reason = "Deleted Manually or by Rule"
                
                # Try to find reason in logs
                # Search filtered logs first, then all logs if needed? 
                # Better to use all logs to explain deletion even if not in current run filter?
                # If checking "Reason", accuracy is key.
                logs_to_search = item_logs 
                
                found_delete_log = False
                for log in logs_to_search:
                    if log.get('action_type', '').lower() == 'delete':
                        r = log.get('reason') or log.get('message') or log.get('details')
                        if r:
                            del_reason = r
                        found_delete_log = True
                        break
                
                # Create row
                del_row = {}
                del_row['Deletion Reason'] = del_reason
                
                # Add original data
                orig = item.raw_data or {}
                for k, v in orig.items():
                    if not k.startswith('_'):
                        del_row[k] = v
                
                del_row['_item_id'] = item_id
                del_row['_item_type'] = item_type
                del_row['_client'] = client.name
                
                deleted_rows.append(del_row)
                
            # --- Tab 4: Applied Rules ---
            for log in filtered_logs:
                # Merge item raw data + log fields
                rule_row = item.raw_data.copy() if item.raw_data else {}
                
                # Prefix log fields
                rule_row['Log_Rule_Name'] = log.get('rule_name')
                rule_row['Log_Action'] = log.get('action_type')
                rule_row['Log_Details'] = log.get('details') or log.get('reason') or log.get('message')
                rule_row['Log_Run_ID'] = log.get('run_id') if log.get('run_id') is not None else 'Manual'
                rule_row['Log_Timestamp'] = log.get('timestamp')
                
                rule_row['_item_id'] = item_id
                rule_row['_item_type'] = item_type
                rule_row['_client'] = client.name
                
                applied_rules_rows.append(rule_row)

        return original_rows, cleansed_rows, deleted_rows, applied_rules_rows, stats

    def _create_multitab_excel(
        self,
        client_ids,
        original_data,
        cleansed_data,
        deleted_data,
        applied_rules,
        stats_data,
        start_date,
        end_date
    ) -> dict:
        """
        Create the actual Excel file with 5 tabs.
        """
        # Create output directory
        output_dir = os.path.join(settings.BASE_DIR, 'media', 'reports', 'exports')
        os.makedirs(output_dir, exist_ok=True)
        
        # Ensure directory has proper permissions
        try:
            os.chmod(output_dir, 0o755)
        except (OSError, PermissionError):
            pass

        # Generate unique filename
        from datetime import datetime
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        client_part = f"client_{client_ids[0]}" if len(client_ids) == 1 else f"{len(client_ids)}_clients"
        date_part = f"_{start_date}_to_{end_date}" if start_date and end_date else ""
        
        filename = f"export_{client_part}{date_part}_{timestamp}.xlsx"
        filepath = os.path.join(output_dir, filename)
        
        # Create DataFrames
        df_original = pd.DataFrame(original_data)
        df_cleansed = pd.DataFrame(cleansed_data)
        df_deleted = pd.DataFrame(deleted_data)
        df_rules = pd.DataFrame(applied_rules)
        df_stats = pd.DataFrame(stats_data)
        
        # Write to Excel
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            
            # Tab 1: Original Data
            if not df_original.empty:
                df_original.to_excel(writer, sheet_name='Original Data', index=False)
            else:
                pd.DataFrame({'Message': ['No data']}).to_excel(writer, sheet_name='Original Data', index=False)
                
            # Tab 2: Cleansed Data
            if not df_cleansed.empty:
                df_cleansed.to_excel(writer, sheet_name='Cleansed Data', index=False)
            else:
                pd.DataFrame({'Message': ['No cleansed data']}).to_excel(writer, sheet_name='Cleansed Data', index=False)

            # Tab 3: Deleted Jobs
            if not df_deleted.empty:
                df_deleted.to_excel(writer, sheet_name='Deleted Jobs', index=False)
            else:
                pd.DataFrame({'Message': ['No deleted items']}).to_excel(writer, sheet_name='Deleted Jobs', index=False)
                
            # Tab 4: Applied Rules
            if not df_rules.empty:
                df_rules.to_excel(writer, sheet_name='Applied Rules', index=False)
            else:
                pd.DataFrame({'Message': ['No rules applied']}).to_excel(writer, sheet_name='Applied Rules', index=False)
                
            # Tab 5: Summary (Stats)
            if not df_stats.empty:
                df_stats.to_excel(writer, sheet_name='Summary', index=False)
            else:
                pd.DataFrame({'Message': ['No stats available']}).to_excel(writer, sheet_name='Summary', index=False)
        
        return {'filepath': filepath}
