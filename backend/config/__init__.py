from .celery import app as celery_app

# Import db_init to register WAL mode signal for SQLite
# This must happen after Django is configured
from . import db_init

__all__ = ('celery_app',)
