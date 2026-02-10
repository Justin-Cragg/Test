import os
import logging
from celery import Celery
from celery.schedules import crontab
from celery.signals import task_prerun, task_postrun, task_failure
from config.logging_config import set_logging_context, clear_logging_context

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('config')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
# - namespace='CELERY' means all celery-related configuration keys
#   should have a `CELERY_` prefix.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
app.autodiscover_tasks()

# Celery Beat Schedule for automated tasks
app.conf.beat_schedule = {
    # Ingest jobs from Snowflake every 12 hours (at 00:00 and 12:00 UTC)
    'ingest-jobs-every-12-hours': {
        'task': 'ingestion.tasks.ingest_jobs_task',
        'schedule': crontab(minute=0, hour='0,12'),
        'kwargs': {'trigger': 'schedule'},
    },
    # Ingest concierge items every 12 hours (offset by 30 min to avoid overlap)
    'ingest-concierge-every-12-hours': {
        'task': 'ingestion.tasks.ingest_concierge_task',
        'schedule': crontab(minute=30, hour='0,12'),
        'kwargs': {'trigger': 'schedule'},
    },
    # Cleanup old logs daily at 03:00 UTC
    'cleanup-ingestion-logs-daily': {
        'task': 'ingestion.tasks.cleanup_old_logs',
        'schedule': crontab(minute=0, hour=3),
    },
}


# Celery signal handlers for structured logging
logger = logging.getLogger('celery')


@task_prerun.connect
def task_prerun_handler(task_id=None, task=None, args=None, kwargs=None, **extra):
    """Set up logging context when a task starts."""
    # Extract client_id and user context from task arguments if available
    client_id = kwargs.get('client_id') if kwargs else None
    user_id = kwargs.get('user_id') if kwargs else None
    
    # Set logging context for the task
    set_logging_context(
        request_id=task_id,
        user_id=user_id,
        client_id=client_id
    )
    
    logger.info(
        "Celery task started",
        extra={
            'event': 'task_started',
            'task_name': task.name if task else None,
            'task_id': task_id,
        }
    )


@task_postrun.connect
def task_postrun_handler(task_id=None, task=None, retval=None, **extra):
    """Log task completion and clear context."""
    logger.info(
        "Celery task completed",
        extra={
            'event': 'task_completed',
            'task_name': task.name if task else None,
            'task_id': task_id,
            'status': 'success',
        }
    )
    
    # Clear logging context after task completes
    clear_logging_context()


@task_failure.connect
def task_failure_handler(task_id=None, exception=None, traceback=None, **extra):
    """Log task failures."""
    logger.error(
        "Celery task failed",
        extra={
            'event': 'task_failed',
            'task_id': task_id,
            'exception_type': type(exception).__name__ if exception else None,
            'exception_message': str(exception) if exception else None,
            'status': 'error',
        },
        exc_info=(type(exception), exception, traceback) if exception else None
    )
    
    # Clear logging context after task fails
    clear_logging_context()


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f'Request: {self.request!r}')


