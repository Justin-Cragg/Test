"""
Abstract base class for Snowflake write-back sinks.

Provides the interface for writing cleansed data back to Snowflake.
"""
from abc import ABC, abstractmethod
from typing import Any


class SnowflakeSink(ABC):
    """
    Abstract interface for Snowflake write-back operations.
    
    Implementations should handle:
    - Serialization of data to Snowflake format
    - Merge operations using specified keys
    - Dry-run mode for testing
    """
    
    @abstractmethod
    def write(
        self,
        records: list[dict],
        merge_keys: list[str],
        dry_run: bool = False
    ) -> dict:
        """
        Write records to the Snowflake target table.
        
        Args:
            records: List of record dictionaries to write
            merge_keys: List of column names to use as merge keys
            dry_run: If True, simulate the write without making changes
            
        Returns:
            Dictionary with write statistics:
            {
                'inserted': int,
                'updated': int,
                'unchanged': int,
                'errors': int,
                'dry_run': bool
            }
        """
        pass
    
    @abstractmethod
    def serialize(self, record: dict) -> dict:
        """
        Serialize a record for Snowflake.
        
        Args:
            record: Source record dictionary
            
        Returns:
            Dictionary formatted for Snowflake insertion
        """
        pass
    
    @property
    @abstractmethod
    def target_table(self) -> str:
        """Get the fully qualified target table name."""
        pass
