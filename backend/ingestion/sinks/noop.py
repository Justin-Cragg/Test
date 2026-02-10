"""
No-op implementation of Snowflake sink.

Used for development and testing - logs what would be written
but doesn't actually write to Snowflake.
"""
import logging
from typing import Any

from django.conf import settings

from .base import SnowflakeSink

logger = logging.getLogger(__name__)


class NoOpSnowflakeSink(SnowflakeSink):
    """
    No-op Snowflake sink that logs operations without executing them.
    
    Useful for development, testing, and dry-run scenarios.
    """
    
    def __init__(self, target_table_setting: str):
        """
        Initialize the no-op sink.
        
        Args:
            target_table_setting: Settings attribute name for target table
        """
        self._target_table_setting = target_table_setting
    
    @property
    def target_table(self) -> str:
        """Get the target table from settings."""
        table_name = getattr(settings, self._target_table_setting, None)
        if not table_name:
            raise ValueError(f"Setting {self._target_table_setting} not configured")
        
        return f"{settings.SNOWFLAKE_DATABASE}.{settings.SNOWFLAKE_SCHEMA}.{table_name}"
    
    def write(
        self,
        records: list[dict],
        merge_keys: list[str],
        dry_run: bool = False
    ) -> dict:
        """
        Log what would be written (no-op).
        
        Args:
            records: List of record dictionaries to write
            merge_keys: List of column names to use as merge keys
            dry_run: Always treated as True for no-op sink
            
        Returns:
            Statistics of what would be written
        """
        logger.info(
            f"[NO-OP] Would write {len(records)} records to {self.target_table} "
            f"using merge keys: {merge_keys}"
        )
        
        # Log sample of first few records
        for i, record in enumerate(records[:3]):
            serialized = self.serialize(record)
            logger.debug(f"[NO-OP] Sample record {i + 1}: {serialized}")
        
        if len(records) > 3:
            logger.debug(f"[NO-OP] ... and {len(records) - 3} more records")
        
        return {
            'inserted': 0,
            'updated': 0,
            'unchanged': len(records),
            'errors': 0,
            'dry_run': True,
            'no_op': True,
        }
    
    def serialize(self, record: dict) -> dict:
        """
        Serialize a record (identity transform for no-op).
        
        Args:
            record: Source record dictionary
            
        Returns:
            Same record (no transformation)
        """
        return record


class JobsCleansedSink(NoOpSnowflakeSink):
    """Sink for writing cleansed jobs data."""
    
    def __init__(self):
        super().__init__('SNOWFLAKE_JOBS_CLEANSED_TABLE')


class ConciergeCleansedSink(NoOpSnowflakeSink):
    """Sink for writing cleansed concierge data."""
    
    def __init__(self):
        super().__init__('SNOWFLAKE_CONCIERGE_CLEANSED_TABLE')


class RulesAppliedSink(NoOpSnowflakeSink):
    """Sink for writing applied rules audit data."""
    
    def __init__(self):
        super().__init__('SNOWFLAKE_RULES_APPLIED_TABLE')
