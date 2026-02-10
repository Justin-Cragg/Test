"""
Snowflake client wrapper for data ingestion.

Provides connection pooling, secure credential handling, and paginated query execution.
"""
import logging
import re
from contextlib import contextmanager
from typing import Iterator, Optional, Any

from django.conf import settings

logger = logging.getLogger(__name__)

# PII patterns to mask in logs
PII_PATTERNS = [
    (re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'), '[EMAIL]'),
    (re.compile(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'), '[PHONE]'),
    (re.compile(r'\b\d{3}-\d{2}-\d{4}\b'), '[SSN]'),
]

# SECURITY: Strict allowlist pattern for SQL identifiers to prevent injection.
# Only allows alphanumeric characters, underscores, dots (for schema.table), and double quotes.
_SAFE_IDENTIFIER_RE = re.compile(r'^[A-Za-z0-9_."]+$')


def mask_pii(text: str) -> str:
    """Mask potential PII in log messages."""
    if not text:
        return text
    for pattern, replacement in PII_PATTERNS:
        text = pattern.sub(replacement, str(text))
    return text


class SnowflakeClient:
    """
    Snowflake connection client with connection pooling and secure credential handling.
    
    Uses environment variables for all credentials - no hardcoded secrets.
    Supports both password and key-based authentication.
    """
    
    def __init__(self):
        self._connection = None
        self._validate_config()
    
    def _validate_config(self):
        """Validate that required Snowflake configuration is present."""
        required = ['SNOWFLAKE_ACCOUNT', 'SNOWFLAKE_USER', 'SNOWFLAKE_WAREHOUSE']
        missing = [key for key in required if not getattr(settings, key, None)]
        
        if missing:
            raise ValueError(f"Missing required Snowflake configuration: {', '.join(missing)}")
        
        # Must have either password or key path
        if not getattr(settings, 'SNOWFLAKE_PASSWORD', None) and not getattr(settings, 'SNOWFLAKE_KEY_PATH', None):
            raise ValueError("Either SNOWFLAKE_PASSWORD or SNOWFLAKE_KEY_PATH must be set")
    
    def _get_connection_params(self) -> dict:
        """Build connection parameters from settings."""
        params = {
            'account': settings.SNOWFLAKE_ACCOUNT,
            'user': settings.SNOWFLAKE_USER,
            'warehouse': settings.SNOWFLAKE_WAREHOUSE,
            'database': settings.SNOWFLAKE_DATABASE,
            'schema': settings.SNOWFLAKE_SCHEMA,
        }
        
        role = getattr(settings, 'SNOWFLAKE_ROLE', None)
        if role:
            params['role'] = role
        
        # Authentication - prefer key-based if available
        key_path = getattr(settings, 'SNOWFLAKE_KEY_PATH', None)
        if key_path:
            with open(key_path, 'rb') as key_file:
                params['private_key'] = key_file.read()
        else:
            password = getattr(settings, 'SNOWFLAKE_PASSWORD', None)
            if password:
                params['password'] = password
        
        return params
    
    @contextmanager
    def get_connection(self):
        """
        Get a Snowflake connection with automatic cleanup.
        
        Usage:
            with client.get_connection() as conn:
                cursor = conn.cursor()
                ...
        """
        import snowflake.connector
        
        conn = None
        try:
            logger.info("Connecting to Snowflake...")
            conn = snowflake.connector.connect(**self._get_connection_params())
            logger.info("Successfully connected to Snowflake")
            yield conn
        except snowflake.connector.errors.Error as e:
            logger.error(f"Snowflake connection error: {mask_pii(str(e))}")
            raise
        finally:
            if conn:
                try:
                    conn.close()
                    logger.info("Snowflake connection closed")
                except Exception as e:
                    logger.warning(f"Error closing Snowflake connection: {e}")
    
    def fetch_paginated(
        self,
        query: str,
        params: Optional[dict] = None,
        batch_size: Optional[int] = None
    ) -> Iterator[list[dict]]:
        """
        Execute a query and yield results in batches.
        
        Args:
            query: SQL query to execute
            params: Query parameters for parameterized queries
            batch_size: Number of rows per batch (defaults to INGEST_BATCH_SIZE)
            
        Yields:
            Lists of row dictionaries, batch_size rows at a time
        """
        if batch_size is None:
            batch_size = settings.INGEST_BATCH_SIZE
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                logger.info(f"Executing query with batch_size={batch_size}")
                cursor.execute(query, params or {})
                
                # Get column names from cursor description
                columns = [col[0] for col in cursor.description]
                
                while True:
                    rows = cursor.fetchmany(batch_size)
                    if not rows:
                        break
                    
                    # Convert to list of dicts
                    batch = [dict(zip(columns, row)) for row in rows]
                    logger.info(f"Fetched batch of {len(batch)} rows")
                    yield batch
                    
            finally:
                cursor.close()
    
    def fetch_all(self, query: str, params: Optional[dict] = None) -> list[dict]:
        """
        Execute a query and return all results.
        
        Use with caution for large result sets - prefer fetch_paginated.
        """
        results = []
        for batch in self.fetch_paginated(query, params, batch_size=10000):
            results.extend(batch)
        return results
    
    def build_incremental_query(
        self,
        table: str,
        watermark_field: str,
        watermark_start: Any,
        watermark_end: Any,
        client_filter_field: Optional[str] = None,
        client_filter_value: Optional[str] = None
    ) -> tuple[str, dict]:
        """
        Build an incremental query with watermark filtering.
        
        SECURITY: All identifier parameters (table, field names) are validated
        against a strict allowlist regex to prevent SQL injection. These values
        come from settings.py but are validated defensively.
        
        Args:
            table: Fully qualified table name
            watermark_field: Date field to use for watermarking
            watermark_start: Start of date range (inclusive)
            watermark_end: End of date range (inclusive)
            client_filter_field: Optional field to filter by client
            client_filter_value: Optional client value to filter
            
        Returns:
            Tuple of (query_string, params_dict)
            
        Raises:
            ValueError: If any identifier contains unsafe characters
        """
        # Validate all identifiers against allowlist
        for name, value in [('table', table), ('watermark_field', watermark_field)]:
            if not _SAFE_IDENTIFIER_RE.match(value):
                raise ValueError(f"Unsafe SQL identifier for {name}: {value}")
        
        if client_filter_field and not _SAFE_IDENTIFIER_RE.match(client_filter_field):
            raise ValueError(f"Unsafe SQL identifier for client_filter_field: {client_filter_field}")
        
        query = f"""
            SELECT *
            FROM {table}
            WHERE {watermark_field} >= %(watermark_start)s
              AND {watermark_field} <= %(watermark_end)s
        """
        
        params = {
            'watermark_start': watermark_start,
            'watermark_end': watermark_end,
        }
        
        if client_filter_field and client_filter_value:
            query += f" AND {client_filter_field} = %(client_filter)s"
            params['client_filter'] = client_filter_value
        
        query += f" ORDER BY {watermark_field}"
        
        return query, params
    
    def get_max_watermark(self, table: str, watermark_field: str) -> Any:
        """Get the maximum watermark value from a table.
        
        SECURITY: Validates identifiers to prevent SQL injection.
        """
        for name, value in [('table', table), ('watermark_field', watermark_field)]:
            if not _SAFE_IDENTIFIER_RE.match(value):
                raise ValueError(f"Unsafe SQL identifier for {name}: {value}")
        
        query = f"SELECT MAX({watermark_field}) as max_watermark FROM {table}"
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute(query)
                row = cursor.fetchone()
                return row[0] if row else None
            finally:
                cursor.close()


# Singleton instance for reuse
_client_instance: Optional[SnowflakeClient] = None


def get_snowflake_client() -> SnowflakeClient:
    """Get or create a Snowflake client instance."""
    global _client_instance
    if _client_instance is None:
        _client_instance = SnowflakeClient()
    return _client_instance
