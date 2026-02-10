"""
Database initialization module.
Handles WAL mode setup for SQLite on first connection.
"""

import logging

from django.db.backends.signals import connection_created

logger = logging.getLogger(__name__)


def enable_sqlite_wal_mode(sender, connection, **kwargs):
    """
    Enable WAL (Write-Ahead Logging) mode for SQLite.
    This allows concurrent reads while writes are in progress.
    
    Called automatically when a database connection is first created.
    """
    if connection.settings_dict['ENGINE'] == 'django.db.backends.sqlite3':
        try:
            cursor = connection.cursor()
            # Check current journal mode
            cursor.execute('PRAGMA journal_mode')
            current_mode = cursor.fetchone()[0]
            
            # Set to WAL if not already
            if current_mode.upper() != 'WAL':
                cursor.execute('PRAGMA journal_mode=WAL')
                new_mode = cursor.fetchone()[0]
                logger.info(f"SQLite WAL mode enabled (was: {current_mode}, now: {new_mode})")
            else:
                logger.info("SQLite WAL mode already enabled")
            
            # Set additional performance pragmas
            cursor.execute('PRAGMA synchronous=NORMAL')  # Faster writes, still safe
            cursor.execute('PRAGMA cache_size=10000')    # Larger cache
            logger.info("SQLite performance pragmas applied")
            
        except sqlite3.Error:
            logger.exception("Failed to enable SQLite WAL mode due to a SQLite error")


# Connect signal on import
connection_created.connect(enable_sqlite_wal_mode)
