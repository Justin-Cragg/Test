"""
Celery tasks for Snowflake data ingestion.

Provides scheduled tasks for ingesting Jobs and Concierge Items
with distributed locking, retry logic, and alerting.
"""
import logging
from datetime import datetime, timedelta
from typing import Optional, List

from celery import shared_task
from django.conf import settings
from django.utils import timezone
from django.core.cache import cache

from config.logging_config import get_structured_logger, log_with_context, PerformanceTimer
from .models import IngestionRun
from .services import IngestionService
from .validators import CircuitBreakerError

logger = get_structured_logger(__name__)

# Lock timeout should be longer than expected run time
LOCK_TIMEOUT_SECONDS = getattr(settings, 'INGEST_RUN_TIMEOUT_SECS', 300) + 60


def _trigger_scheduled_cleanses_for_ingestion(
    run: IngestionRun,
    source: str,
    stats: dict,
    client_scope = None
):
    """
    Trigger scheduled cleanses for clients affected by an ingestion run.
    
    Args:
        run: The IngestionRun that just completed
        source: 'jobs' or 'concierge'
        stats: Ingestion statistics
        client_scope: Optional specific client that was targeted
    """
    from clients.models import CorporateClient
    from rules.domain.scheduled_cleanse_service import scheduled_cleanse_service
    
    # Map ingestion source to dataset type
    dataset_type = 'job' if source == 'jobs' else 'concierge'
    
    # Determine which clients were affected
    affected_client_ids = set()
    
    if client_scope:
        # Specific client was targeted
        affected_client_ids.add(client_scope.id)
    else:
        # Get clients from ingestion logs
        # Query the logs to find all unique clients that had records inserted
        inserted_clients = run.logs.filter(action='insert').values_list(
            'client_id', flat=True
        ).distinct()
        affected_client_ids.update(inserted_clients)
    
    if not affected_client_ids:
        log_with_context(
            logger, logging.DEBUG, "No clients affected by ingestion",
            ingestion_run_id=str(run.id),
            source=source
        )
        return
    
    log_with_context(
        logger, logging.INFO, "Triggering scheduled cleanses",
        affected_client_count=len(affected_client_ids),
        ingestion_run_id=str(run.id),
        source=source,
        dataset_type=dataset_type
    )
    
    trigger_details = {
        'ingestion_run_id': str(run.id),
        'source': source,
        'trigger': run.trigger,
        'inserted': stats.get('inserted', 0),
        'total': stats.get('total', 0)
    }
    
    with PerformanceTimer(logger, "scheduled_cleanse_trigger", client_count=len(affected_client_ids)):
        triggered_runs = scheduled_cleanse_service.trigger_for_clients(
            client_ids=list(affected_client_ids),
            dataset_type=dataset_type,
            trigger_type='snowflake_ingestion',
            trigger_details=trigger_details
        )
    
    if triggered_runs:
        log_with_context(
            logger, logging.INFO, "Scheduled cleanse runs triggered",
            triggered_run_count=len(triggered_runs),
            ingestion_run_id=str(run.id)
        )


def acquire_lock(lock_name: str, timeout: int = LOCK_TIMEOUT_SECONDS) -> bool:
    """
    Acquire a distributed lock using Django cache.
    
    Returns True if lock acquired, False if already held.
    """
    return cache.add(lock_name, 'locked', timeout)


def release_lock(lock_name: str):
    """Release a distributed lock."""
    cache.delete(lock_name)


def send_alert(run: IngestionRun, message: str):
    """Send alert on failure (email or Slack webhook)."""
    if settings.INGEST_ALERT_SLACK_WEBHOOK:
        try:
            import requests
            payload = {
                'text': f"🚨 Ingestion Alert: {message}",
                'blocks': [
                    {
                        'type': 'section',
                        'text': {
                            'type': 'mrkdwn',
                            'text': f"*Ingestion Run Failed*\n"
                                    f"• Source: {run.source}\n"
                                    f"• Trigger: {run.trigger}\n"
                                    f"• Status: {run.status}\n"
                                    f"• Errors: {run.errors_count}\n"
                                    f"• Message: {message}"
                        }
                    }
                ]
            }
            requests.post(settings.INGEST_ALERT_SLACK_WEBHOOK, json=payload, timeout=10)
            logger.info("Slack alert sent")
        except Exception as e:
            logger.error(f"Failed to send Slack alert: {e}")
    
    if settings.INGEST_ALERT_EMAIL:
        try:
            from django.core.mail import send_mail
            send_mail(
                subject=f"Ingestion Alert: {run.source} - {run.status}",
                message=f"Ingestion run failed.\n\n"
                        f"Source: {run.source}\n"
                        f"Trigger: {run.trigger}\n"
                        f"Status: {run.status}\n"
                        f"Errors: {run.errors_count}\n"
                        f"Message: {message}",
                from_email=None,  # Use DEFAULT_FROM_EMAIL
                recipient_list=[settings.INGEST_ALERT_EMAIL],
                fail_silently=True
            )
            logger.info("Email alert sent")
        except Exception as e:
            logger.error(f"Failed to send email alert: {e}")


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=300,
    retry_jitter=True
)
def ingest_jobs_task(
    self,
    trigger: str = 'schedule',
    client_id: Optional[int] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    user_id: Optional[int] = None
):
    """
    Background task to ingest jobs from Snowflake.
    
    Args:
        trigger: 'schedule', 'manual', or 'backfill'
        client_id: Optional client ID to filter (for backfill)
        start_date: Optional start date string (ISO format)
        end_date: Optional end date string (ISO format)
        user_id: Optional user who triggered the run
    """
    # Check feature flag
    if not settings.ENABLE_SNOWFLAKE_INGESTION:
        logger.info("Snowflake ingestion is disabled (ENABLE_SNOWFLAKE_INGESTION=false)")
        return {'status': 'skipped', 'reason': 'Feature disabled'}
    
    lock_name = 'ingestion_lock_jobs'
    
    # Try to acquire lock
    if not acquire_lock(lock_name):
        logger.warning("Jobs ingestion already running, skipping")
        return {'status': 'skipped', 'reason': 'Already running'}
    
    run = None
    try:
        # Create run record
        from clients.models import CorporateClient
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        client_scope = None
        if client_id:
            client_scope = CorporateClient.objects.filter(id=client_id).first()
        
        created_by = None
        if user_id:
            created_by = User.objects.filter(id=user_id).first()
        
        run = IngestionRun.objects.create(
            source='jobs',
            trigger=trigger,
            status='running',
            client_scope=client_scope,
            celery_task_id=self.request.id,
            created_by=created_by
        )
        
        # Parse dates if provided
        watermark_start = None
        watermark_end = None
        
        if start_date:
            watermark_start = datetime.fromisoformat(start_date)
        if end_date:
            watermark_end = datetime.fromisoformat(end_date)
        
        # Get client name for filtering
        client_filter = client_scope.name if client_scope else None
        
        # Run ingestion
        service = IngestionService()
        stats = service.ingest_jobs(
            run=run,
            watermark_start=watermark_start,
            watermark_end=watermark_end,
            client_filter=client_filter
        )
        
        # Determine final status
        if stats['errors'] == 0:
            run.status = 'success'
        elif stats['inserted'] > 0:
            run.status = 'partial'
        else:
            run.status = 'failed'
        
        run.ended_at = timezone.now()
        run.save()
        
        logger.info(f"Jobs ingestion completed: {stats}")
        
        # Trigger scheduled cleanses for affected clients
        if run.status in ('success', 'partial') and stats['inserted'] > 0:
            try:
                _trigger_scheduled_cleanses_for_ingestion(
                    run=run,
                    source='jobs',
                    stats=stats,
                    client_scope=client_scope
                )
            except Exception as e:
                logger.warning(f"Failed to trigger scheduled cleanses: {e}")
        
        # Send alert on failure
        if run.status in ('failed', 'partial'):
            send_alert(run, f"Completed with {stats['errors']} errors")
        
        return {
            'status': run.status,
            'run_id': str(run.id),
            **stats
        }
        
    except CircuitBreakerError as e:
        if run:
            run.status = 'failed'
            run.ended_at = timezone.now()
            run.save()
            send_alert(run, f"Circuit breaker triggered: {e}")
        raise
        
    except Exception as e:
        logger.error(f"Jobs ingestion failed: {e}")
        if run:
            run.status = 'failed'
            run.ended_at = timezone.now()
            run.error_summary = {'error': str(e)}
            run.save()
            send_alert(run, str(e))
        raise
        
    finally:
        release_lock(lock_name)


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=300,
    retry_jitter=True
)
def ingest_concierge_task(
    self,
    trigger: str = 'schedule',
    client_id: Optional[int] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    user_id: Optional[int] = None
):
    """
    Background task to ingest concierge items from Snowflake.
    
    Args:
        trigger: 'schedule', 'manual', or 'backfill'
        client_id: Optional client ID to filter (for backfill)
        start_date: Optional start date string (ISO format)
        end_date: Optional end date string (ISO format)
        user_id: Optional user who triggered the run
    """
    # Check feature flag
    if not settings.ENABLE_SNOWFLAKE_INGESTION:
        logger.info("Snowflake ingestion is disabled (ENABLE_SNOWFLAKE_INGESTION=false)")
        return {'status': 'skipped', 'reason': 'Feature disabled'}
    
    lock_name = 'ingestion_lock_concierge'
    
    # Try to acquire lock
    if not acquire_lock(lock_name):
        logger.warning("Concierge ingestion already running, skipping")
        return {'status': 'skipped', 'reason': 'Already running'}
    
    run = None
    try:
        # Create run record
        from clients.models import CorporateClient
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        client_scope = None
        if client_id:
            client_scope = CorporateClient.objects.filter(id=client_id).first()
        
        created_by = None
        if user_id:
            created_by = User.objects.filter(id=user_id).first()
        
        run = IngestionRun.objects.create(
            source='concierge',
            trigger=trigger,
            status='running',
            client_scope=client_scope,
            celery_task_id=self.request.id,
            created_by=created_by
        )
        
        # Parse dates if provided
        watermark_start = None
        watermark_end = None
        
        if start_date:
            watermark_start = datetime.fromisoformat(start_date)
        if end_date:
            watermark_end = datetime.fromisoformat(end_date)
        
        # Get client name for filtering
        client_filter = client_scope.name if client_scope else None
        
        # Run ingestion
        service = IngestionService()
        stats = service.ingest_concierge(
            run=run,
            watermark_start=watermark_start,
            watermark_end=watermark_end,
            client_filter=client_filter
        )
        
        # Determine final status
        if stats['errors'] == 0:
            run.status = 'success'
        elif stats['inserted'] > 0:
            run.status = 'partial'
        else:
            run.status = 'failed'
        
        run.ended_at = timezone.now()
        run.save()
        
        logger.info(f"Concierge ingestion completed: {stats}")
        
        # Trigger scheduled cleanses for affected clients
        if run.status in ('success', 'partial') and stats['inserted'] > 0:
            try:
                _trigger_scheduled_cleanses_for_ingestion(
                    run=run,
                    source='concierge',
                    stats=stats,
                    client_scope=client_scope
                )
            except Exception as e:
                logger.warning(f"Failed to trigger scheduled cleanses: {e}")
        
        # Send alert on failure
        if run.status in ('failed', 'partial'):
            send_alert(run, f"Completed with {stats['errors']} errors")
        
        return {
            'status': run.status,
            'run_id': str(run.id),
            **stats
        }
        
    except CircuitBreakerError as e:
        if run:
            run.status = 'failed'
            run.ended_at = timezone.now()
            run.save()
            send_alert(run, f"Circuit breaker triggered: {e}")
        raise
        
    except Exception as e:
        logger.error(f"Concierge ingestion failed: {e}")
        if run:
            run.status = 'failed'
            run.ended_at = timezone.now()
            run.error_summary = {'error': str(e)}
            run.save()
            send_alert(run, str(e))
        raise
        
    finally:
        release_lock(lock_name)


@shared_task
def cleanup_old_logs():
    """
    Cleanup old ingestion logs based on retention policy.
    
    Should be scheduled to run daily.
    """
    retention_days = settings.INGEST_LOG_RETENTION_DAYS
    cutoff_date = timezone.now() - timedelta(days=retention_days)
    
    # Delete old logs
    from .models import IngestionRunLog
    deleted_logs, _ = IngestionRunLog.objects.filter(
        timestamp__lt=cutoff_date
    ).delete()
    
    # Delete old runs (only if all logs are deleted)
    deleted_runs, _ = IngestionRun.objects.filter(
        started_at__lt=cutoff_date
    ).delete()
    
    logger.info(f"Cleaned up {deleted_logs} logs and {deleted_runs} runs older than {retention_days} days")
    
    return {
        'deleted_logs': deleted_logs,
        'deleted_runs': deleted_runs
    }
