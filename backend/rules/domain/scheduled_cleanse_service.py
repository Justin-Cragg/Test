"""
Service for triggering scheduled cleanses.

This service handles the automatic triggering of cleansing when data is ingested,
based on the scheduled cleanse configurations set up by users.
"""
import logging
from datetime import date
from typing import Optional, List, Dict, Any
from django.db import transaction
from django.utils import timezone

from rules.data.scheduled_cleanse_models import (
    ScheduledCleanse,
    ScheduledCleanseRun
)
from clients.models import CorporateClient
from cleanser.tasks import cleanse_dataset_task
from cleanser.models import CleanseRun

logger = logging.getLogger(__name__)


class ScheduledCleanseService:
    """
    Service for managing and executing scheduled cleanses.
    
    Called after data ingestion (manual upload or Snowflake) to trigger
    any configured scheduled cleanses for the affected clients.
    """
    
    def trigger_scheduled_cleanse(
        self,
        client: CorporateClient,
        dataset_type: str,
        trigger_type: str,
        trigger_details: Optional[Dict[str, Any]] = None,
        item_ids: Optional[List[int]] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> Optional[ScheduledCleanseRun]:
        """
        Trigger scheduled cleanse for a client after data ingestion.
        
        Args:
            client: The corporate client
            dataset_type: 'job' or 'concierge'
            trigger_type: 'manual_upload' or 'snowflake_ingestion'
            trigger_details: Additional info about the trigger (e.g., ingestion run ID)
            item_ids: Optional list of specific item IDs that were ingested
            start_date: Optional start date for the cleanse range
            end_date: Optional end date for the cleanse range
            
        Returns:
            ScheduledCleanseRun if cleanse was triggered, None otherwise
        """
        try:
            # Find active scheduled cleanse for this client and dataset type
            scheduled_cleanse = ScheduledCleanse.objects.filter(
                client=client,
                dataset_type=dataset_type,
                is_enabled=True
            ).prefetch_related(
                'rule_group_configs__rule_group',
                'rule_group_configs__disabled_rules'
            ).first()
            
            if not scheduled_cleanse:
                logger.debug(
                    f"No active scheduled cleanse for client {client.id} "
                    f"and dataset type {dataset_type}"
                )
                return None
            
            # Check if there are any rule groups configured
            rule_group_configs = scheduled_cleanse.rule_group_configs.filter(
                is_enabled=True
            ).order_by('order')
            
            if not rule_group_configs.exists():
                logger.debug(
                    f"No rule groups configured for scheduled cleanse {scheduled_cleanse.id}"
                )
                return None
            
            # Create run record
            scheduled_run = ScheduledCleanseRun.objects.create(
                scheduled_cleanse=scheduled_cleanse,
                status='pending',
                trigger_type=trigger_type,
                trigger_details=trigger_details or {}
            )
            
            # Build cleanse parameters
            rule_group_ids = []
            disabled_rule_ids = []
            
            for config in rule_group_configs:
                rule_group_ids.append(config.rule_group_id)
                # Collect disabled rules for this config
                disabled_ids = list(
                    config.disabled_rules.values_list('rule_id', flat=True)
                )
                disabled_rule_ids.extend(disabled_ids)
            
            # Determine date range - always set defaults for the record
            # The task will skip date filtering when item_ids are provided
            today = date.today()
            if not start_date:
                start_date = today
            if not end_date:
                end_date = today
            
            # Create CleanseRun record
            cleanse_run = CleanseRun.objects.create(
                client=client,
                dataset_type=dataset_type,
                status='pending',
                start_date=start_date,
                end_date=end_date,
                mode='continue',  # Don't reset previous cleansing
                trigger_source=f'scheduled_{trigger_type}'
            )
            
            scheduled_run.cleanse_run = cleanse_run
            scheduled_run.status = 'running'
            scheduled_run.save()
            
            logger.info(
                f"Triggering scheduled cleanse {scheduled_cleanse.id} for client {client.id}, "
                f"dataset {dataset_type}, run {scheduled_run.id}"
                + (f", targeting {len(item_ids)} specific items" if item_ids else "")
            )
            
            # Trigger the cleanse task asynchronously
            cleanse_dataset_task.delay(
                client_id=client.id,
                rule_group_ids=rule_group_ids,
                disabled_rule_ids=disabled_rule_ids,
                dataset_type=dataset_type,
                start_date=start_date.isoformat() if start_date else None,
                end_date=end_date.isoformat() if end_date else None,
                mode='continue',
                cleanse_run_id=cleanse_run.id,
                job_ids=item_ids
            )
            
            return scheduled_run
            
        except Exception as e:
            logger.error(
                f"Error triggering scheduled cleanse for client {client.id}: {e}",
                exc_info=True
            )
            return None
    
    def trigger_for_clients(
        self,
        client_ids: List[int],
        dataset_type: str,
        trigger_type: str,
        trigger_details: Optional[Dict[str, Any]] = None
    ) -> List[ScheduledCleanseRun]:
        """
        Trigger scheduled cleanses for multiple clients.
        
        Used after Snowflake ingestion which may affect multiple clients.
        
        Args:
            client_ids: List of client IDs to check for scheduled cleanses
            dataset_type: 'job' or 'concierge'
            trigger_type: 'manual_upload' or 'snowflake_ingestion'
            trigger_details: Additional info about the trigger
            
        Returns:
            List of ScheduledCleanseRun records created
        """
        runs = []
        
        for client_id in client_ids:
            try:
                client = CorporateClient.objects.get(id=client_id)
                run = self.trigger_scheduled_cleanse(
                    client=client,
                    dataset_type=dataset_type,
                    trigger_type=trigger_type,
                    trigger_details=trigger_details
                )
                if run:
                    runs.append(run)
            except CorporateClient.DoesNotExist:
                logger.warning(f"Client {client_id} not found")
                continue
            except Exception as e:
                logger.error(f"Error triggering for client {client_id}: {e}")
                continue
        
        return runs
    
    def update_run_status(
        self,
        scheduled_run_id: int,
        status: str,
        items_processed: int = 0,
        items_modified: int = 0,
        error_message: Optional[str] = None
    ):
        """
        Update the status of a scheduled cleanse run.
        
        Called from the cleanse task when it completes.
        """
        try:
            scheduled_run = ScheduledCleanseRun.objects.get(id=scheduled_run_id)
            scheduled_run.status = status
            scheduled_run.items_processed = items_processed
            scheduled_run.items_modified = items_modified
            scheduled_run.error_message = error_message
            
            if status in ('completed', 'failed'):
                scheduled_run.completed_at = timezone.now()
            
            scheduled_run.save()
            logger.info(f"Updated scheduled run {scheduled_run_id} status to {status}")
            
        except ScheduledCleanseRun.DoesNotExist:
            logger.error(f"Scheduled run {scheduled_run_id} not found")


# Singleton instance for convenience
scheduled_cleanse_service = ScheduledCleanseService()
