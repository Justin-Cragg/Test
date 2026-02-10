from celery import shared_task
from jobs.models import Job, ConciergeItem
from rules.models import Rule, RuleGroup, ScheduledCleanseRun
from rules.domain.services import RuleEngine
from clients.models import CorporateClient
from .models import CleanseRun
from .utils import (
    parse_item_date, filter_items_in_date_range,
    get_items_excluding_committed, get_item_date_field,
    filter_items_by_schemes, get_date_range_stats
)
from datetime import datetime
from django.utils import timezone
from config.logging_config import get_structured_logger, PerformanceTimer, log_with_context
import logging
import copy
import time

logger = get_structured_logger(__name__)


@shared_task
def cleanse_dataset_task(
    client_id, 
    rule_group_ids=None, 
    disabled_rule_ids=None,
    scheme_ids=None,
    dataset_type='job',
    start_date=None,
    end_date=None,
    mode='replace',
    cleanse_run_id=None,
    job_ids=None  # Legacy parameter for backwards compatibility
):
    """
    Background task to cleanse a dataset using selected rule groups.
    
    Args:
        client_id: The client ID
        rule_group_ids: List of rule group IDs to apply
        disabled_rule_ids: List of specific rule IDs to exclude from execution
        scheme_ids: List of scheme IDs to filter items (empty means all schemes)
        dataset_type: 'job' or 'concierge'
        start_date: Start date for filtering (ISO format string)
        end_date: End date for filtering (ISO format string)
        mode: 'replace' to reset previous cleansing, 'continue' to add to existing
        cleanse_run_id: The CleanseRun record ID for tracking
        job_ids: Legacy - specific item IDs to cleanse
    """
    log_with_context(
        logger, logging.INFO, "Starting cleansing task",
        client_id=client_id,
        dataset_type=dataset_type,
        start_date=start_date,
        end_date=end_date,
        mode=mode,
        cleanse_run_id=cleanse_run_id,
        rule_group_count=len(rule_group_ids) if rule_group_ids else 0,
        scheme_count=len(scheme_ids) if scheme_ids else 0,
        job_ids_count=len(job_ids) if job_ids else 0,
        has_specific_items=bool(job_ids)
    )
    
    if disabled_rule_ids is None:
        disabled_rule_ids = []
    if scheme_ids is None:
        scheme_ids = []
    
    # Parse dates
    parsed_start_date = None
    parsed_end_date = None
    if start_date and end_date:
        try:
            parsed_start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
            parsed_end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
        except ValueError as e:
            log_with_context(
                logger, logging.ERROR, "Invalid date format",
                error_type="ValueError",
                error_message=str(e),
                start_date=start_date,
                end_date=end_date
            )
            _update_run_status(cleanse_run_id, 'failed', {"error": f"Invalid date format: {e}"})
            return {"status": "failed", "error": f"Invalid date format: {e}"}
    
    try:
        client = CorporateClient.objects.get(id=client_id)
        rule_engine = RuleEngine()
        
        # Fetch Rules - respect the order of rule_group_ids
        final_rules = []
        
        if rule_group_ids:
            for group_id in rule_group_ids:
                group_rules = Rule.objects.filter(
                    group_id=group_id, 
                    is_active=True
                ).exclude(id__in=disabled_rule_ids).order_by('order')
                final_rules.extend(list(group_rules))
        else:
            # Fallback to all active rules for the client
            final_rules = list(Rule.objects.filter(
                client=client, 
                is_active=True
            ).exclude(id__in=disabled_rule_ids).order_by('order'))
        
        rules = final_rules
        
        log_with_context(
            logger, logging.INFO, "Rules loaded for cleansing",
            rule_count=len(rules),
            rule_names=[r.name for r in rules],
            client_id=client_id
        )
        
        if not rules:
            log_with_context(
                logger, logging.WARNING, "No active rules found",
                client_id=client_id,
                dataset_type=dataset_type
            )
            _update_run_status(cleanse_run_id, 'completed', {
                "processed": 0, "total": 0, "deleted": 0, "changes": 0, "split": 0, "skipped": 0
            })
            return {"status": "completed", "message": "No rules to apply"}

        # Fetch Data
        if dataset_type == 'concierge':
            queryset = ConciergeItem.objects.filter(client=client, is_deleted=False)
            if job_ids:
                queryset = queryset.filter(id__in=job_ids)
        else:
            queryset = Job.objects.filter(client=client, is_deleted=False)
            if job_ids:
                queryset = queryset.filter(job_id__in=job_ids)
        
        # Log queryset count for debugging
        queryset_count = queryset.count()
        log_with_context(
            logger, logging.INFO, "Initial queryset loaded",
            client_id=client_id,
            queryset_count=queryset_count,
            filtering_by_job_ids=bool(job_ids),
            job_ids_sample=job_ids[:5] if job_ids and len(job_ids) > 0 else None
        )
        
        # Apply date range filter only if provided AND no specific item IDs were given
        # When specific item_ids are provided, we target those items regardless of date
        if parsed_start_date and parsed_end_date and not job_ids:
            items_to_process = filter_items_in_date_range(
                queryset, dataset_type, parsed_start_date, parsed_end_date
            )
            # Apply scheme filter before committed-run checks for better performance
            if scheme_ids:
                items_to_process = filter_items_by_schemes(
                    items_to_process, dataset_type, scheme_ids
                )
                logger.info(f"After scheme filtering: {len(items_to_process)} items to process")
            # Exclude items in committed runs
            items_to_process = get_items_excluding_committed(
                items_to_process, client_id, dataset_type, 
                parsed_start_date, parsed_end_date
            )
        else:
            items_to_process = list(queryset)
        
        # Apply scheme filter if provided
        if scheme_ids:
            items_to_process = filter_items_by_schemes(
                items_to_process, dataset_type, scheme_ids
            )
            log_with_context(
                logger, logging.INFO, "Items filtered by schemes",
                item_count=len(items_to_process),
                scheme_ids=scheme_ids
            )
        
        total_count = len(items_to_process)
        
        # Calculate actual date range from the data to update CleanseRun
        # This helps ensure scheduled runs show up in the correct Review period
        date_stats = get_date_range_stats(items_to_process, dataset_type)
        actual_start_date = date_stats.get('min_date')
        actual_end_date = date_stats.get('max_date')
        
        # Log final item count after all filtering
        log_with_context(
            logger, logging.INFO, "Items ready for processing",
            total_items=total_count,
            used_job_ids_filter=bool(job_ids),
            used_date_filter=bool(parsed_start_date and parsed_end_date and not job_ids),
            used_scheme_filter=bool(scheme_ids)
        )
        processed_count = 0
        deleted_count = 0
        changes_count = 0
        split_count = 0
        skipped_count = 0
        
        # Pre-compute AI decisions in batch for performance
        # This runs all AI rules against all items in parallel batches
        start_time = time.time()
        
        # Prepare items for batch evaluation
        items_for_batch = []
        for item in items_to_process:
            if mode == 'continue' and item.is_cleansed and item.cleansed_data:
                row_data = copy.deepcopy(item.cleansed_data)
            else:
                row_data = copy.deepcopy(item.raw_data)
            items_for_batch.append((item.id, row_data))
        
        # Batch evaluate all AI rules
        ai_decisions = rule_engine.batch_evaluate_ai_rules(
            items_for_batch, 
            rules,
            batch_size=100  # 100 rows per API call
        )
        
        batch_time = time.time() - start_time
        logger.info(f"Batch AI evaluation completed in {batch_time:.2f}s for {total_count} items")
        
        # Collect items for batch updates to avoid monolithic database lock
        items_to_update = []  # Items with changes
        items_to_update_without_run = []  # Items marked is_cleansed=True but no run_id update
        batch_size = 5000  # Save every 5000 items to break lock into manageable chunks
        
        for item in items_to_process:
            # Determine starting data based on mode
            if mode == 'continue' and item.is_cleansed and item.cleansed_data:
                # Continue from previously cleansed data - use deep copy to avoid shared list references
                current_data = copy.deepcopy(item.cleansed_data)
                cleansing_log = list(item.cleansing_log or [])
            else:
                # Replace mode or not yet cleansed - start from raw
                current_data = copy.deepcopy(item.raw_data)
                cleansing_log = []
            
            is_deleted = False
            has_changes = False
            is_split = False
            
            for rule in rules:
                # For AI rules, use pre-computed decisions
                if rule.rule_type == 'AI':
                    rule_decisions = ai_decisions.get(rule.id, {})
                    decision = rule_decisions.get(item.id)
                    
                    if decision and decision.applies:
                        # Store decision for apply_action to use
                        current_data['_ai_decision'] = decision
                        is_match = True
                    else:
                        is_match = False
                else:
                    # Standard rules - evaluate normally
                    is_match = rule_engine.evaluate(rule, current_data)
                
                # Debug logging for the first few items
                if processed_count < 5:
                    logger.info(f"Item {item.id} | Rule '{rule.name}' | Match: {is_match}")
                    # Only log field values for standard rules with conditions (not AI rules)
                    if not is_match and rule.rule_type == 'STANDARD' and rule.conditions:
                        # Safely extract field name from conditions structure
                        conditions_list = rule.conditions.get('conditions', [])
                        if conditions_list and len(conditions_list) > 0:
                            cond_field = conditions_list[0].get('field')
                            if cond_field:
                                val = current_data.get(cond_field, "MISSING")
                                logger.info(f"  Field '{cond_field}' value: '{val}'")

                if is_match:
                    new_data, report = rule_engine.apply_action(rule, current_data)
                    
                    # Add run_id to the report for tracking
                    report['run_id'] = cleanse_run_id
                    
                    if new_data is None:
                        # Marked for deletion - but continue evaluating other rules for stacking
                        is_deleted = True
                        cleansing_log.append(report)
                        # Don't break - allow subsequent rules to add highlights etc.
                        # The item will still be deleted, but all matching rules will be logged
                    
                    elif isinstance(new_data, list):
                        # Split - create new items from split data
                        for split_row in new_data:
                            if dataset_type == 'concierge':
                                # TODO: Implement split for ConciergeItem
                                pass
                            else:
                                new_job_id = f"{item.job_id}_split_{split_row.get('_split_index', 0)}"
                                Job.objects.create(
                                    client=client,
                                    job_id=new_job_id,
                                    raw_data=split_row,
                                    cleansed_data=split_row,
                                    is_cleansed=True,
                                    cleanse_run_id=cleanse_run_id,
                                    cleansing_log=[{
                                        **report,
                                        'details': f'Created from split of {item.job_id}'
                                    }]
                                )
                        
                        is_deleted = True  # Original is replaced
                        is_split = True
                        cleansing_log.append(report)
                        break  # Split still breaks as we can't continue with original data
                    
                    else:
                        # Update / Highlight - continue with modified data
                        current_data = new_data
                        # Only log if there was an actual change (not a skipped duplicate)
                        if not report.get('details', '').startswith('Already highlighted'):
                            cleansing_log.append(report)
                            has_changes = True
            
            # Save results
            # Only update cleanse_run_id if actual changes occurred
            if is_deleted or is_split or has_changes:
                item.cleansed_data = current_data
                item.cleansing_log = cleansing_log
                item.is_deleted = is_deleted
                item.is_cleansed = True
                item.cleanse_run_id = cleanse_run_id
                items_to_update.append(item)
                
                processed_count += 1
                if is_deleted:
                    deleted_count += 1
                if is_split:
                    split_count += 1
                if has_changes and not is_deleted and not is_split:
                    changes_count += 1
            else:
                # No changes - just mark as processed but don't update run_id
                item.is_cleansed = True
                items_to_update_without_run.append(item)
                skipped_count += 1
            
            # Perform batch save every batch_size items to avoid monolithic lock
            if len(items_to_update) >= batch_size:
                _bulk_save_items(
                    items_to_update,
                    ['cleansed_data', 'cleansing_log', 'is_deleted', 'is_cleansed', 'cleanse_run_id'],
                    dataset_type,
                    f"Batch saved items (progress: {processed_count + skipped_count}/{total_count})"
                )
                items_to_update = []
            
            # Save items without run_id updates (these don't need to update cleanse_run_id)
            if len(items_to_update_without_run) >= batch_size:
                _bulk_save_items(
                    items_to_update_without_run,
                    ['is_cleansed'],
                    dataset_type,
                    f"Batch saved skipped items (progress: {processed_count + skipped_count}/{total_count})"
                )
                items_to_update_without_run = []
        
        # Save any remaining items
        _bulk_save_items(
            items_to_update,
            ['cleansed_data', 'cleansing_log', 'is_deleted', 'is_cleansed', 'cleanse_run_id'],
            dataset_type,
            "Final batch saved items"
        )
        
        _bulk_save_items(
            items_to_update_without_run,
            ['is_cleansed'],
            dataset_type,
            "Final batch saved skipped items"
        )
        
        stats = {
            "processed": processed_count, 
            "total": total_count,
            "deleted": deleted_count,
            "changes": changes_count,
            "split": split_count,
            "skipped": skipped_count
        }
        
        _update_run_status(
            cleanse_run_id, 
            'completed', 
            stats,
            start_date=actual_start_date,
            end_date=actual_end_date
        )
        
        return {
            "status": "completed", 
            **stats
        }

    except Exception as e:
        logger.error(f"Error in cleansing task: {e}")
        _update_run_status(cleanse_run_id, 'failed', {"error": str(e)})
        return {"status": "failed", "error": str(e)}


def _bulk_save_items(items: list, fields: list, dataset_type: str, message: str):
    """
    Helper function to bulk save items to database.
    
    Args:
        items: List of item objects to save
        fields: List of field names to update
        dataset_type: 'job' or 'concierge'
        message: Log message to display
    """
    if not items:
        return
    
    model_class = ConciergeItem if dataset_type == 'concierge' else Job
    model_class.objects.bulk_update(items, fields=fields, batch_size=1000)
    logger.info(f"{message} ({len(items)} items)")


def _update_run_status(cleanse_run_id: int, status: str, stats: dict, start_date=None, end_date=None):
    """
    Helper to update CleanseRun status and stats.
    Also updates any linked ScheduledCleanseRun to ensure consistent state.
    """
    if cleanse_run_id:
        try:
            run = CleanseRun.objects.get(id=cleanse_run_id)
            run.status = status
            run.stats = stats
            
            # Update dates if provided (using actual data range)
            if start_date:
                run.start_date = start_date
            if end_date:
                run.end_date = end_date
                
            run.save()

            # Check for linked ScheduledCleanseRun and update it
            try:
                scheduled_run = ScheduledCleanseRun.objects.filter(cleanse_run=run).first()
                if scheduled_run:
                    scheduled_run.status = status
                    
                    if status == 'completed':
                        scheduled_run.completed_at = timezone.now()
                        scheduled_run.items_processed = stats.get('processed', 0)
                        # Calculate modified count (changes + deleted + split)
                        scheduled_run.items_modified = (
                            stats.get('changes', 0) + 
                            stats.get('deleted', 0) + 
                            stats.get('split', 0)
                        )
                    elif status == 'failed':
                        scheduled_run.completed_at = timezone.now()
                        scheduled_run.error_message = stats.get('error', 'Unknown error')
                    
                    scheduled_run.save()
                    logger.info(f"Updated linked ScheduledCleanseRun {scheduled_run.id} to {status}")
            except Exception as e:
                # Don't fail the task if just the scheduled run update fails
                logger.error(f"Failed to check/update linked ScheduledCleanseRun: {e}")

        except CleanseRun.DoesNotExist:
            logger.warning(f"CleanseRun {cleanse_run_id} not found for status update")


@shared_task(bind=True)
def export_data_task(
    self,
    client_ids: list,
    dataset_type: str = 'all',
    start_date: str = None,
    end_date: str = None,
    run_ids: list = None,
    include_original: bool = True,
    include_summary: bool = True,
    user_id: int = None
):
    """
    Background task for generating data exports.
    Used for large exports that may take time (e.g., analytics exports across multiple clients).
    
    Args:
        client_ids: List of client IDs to export
        dataset_type: 'job', 'concierge', or 'all'
        start_date: Start date string (YYYY-MM-DD)
        end_date: End date string (YYYY-MM-DD)
        run_ids: Optional list of specific run IDs to filter
        include_original: Whether to include original_data.xlsx
        include_summary: Whether to include summary.xlsx
        user_id: The user who initiated the export (for notifications)
        
    Returns:
        dict with 'status', 'zip_path', 'filename' keys
    """
    from .export_service import ExportService
    
    logger.info(f"Starting export task for clients {client_ids}, type={dataset_type}")
    
    try:
        # Parse dates
        parsed_start_date = None
        parsed_end_date = None
        if start_date:
            parsed_start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
        if end_date:
            parsed_end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
        
        # Run export
        export_service = ExportService()
        result = export_service.generate_export(
            client_ids=client_ids,
            dataset_type=dataset_type,
            start_date=parsed_start_date,
            end_date=parsed_end_date,
            run_ids=run_ids,
            include_original=include_original,
            include_summary=include_summary
        )
        
        logger.info(f"Export completed: {result['filename']}")
        
        return {
            'status': 'completed',
            'zip_path': result['zip_path'],
            'filename': result['filename'],
            'task_id': self.request.id
        }
        
    except Exception as e:
        logger.error(f"Export task failed: {e}")
        return {
            'status': 'failed',
            'error': str(e),
            'task_id': self.request.id
        }

