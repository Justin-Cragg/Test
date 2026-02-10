"""
Ingestion service layer for Snowflake data pipeline.

Provides the main IngestionService class with methods for:
- Incremental watermark-based ingestion
- Batch processing with configurable batch size
- Idempotent inserts (skip existing for Snowflake, upsert for manual)
- Auto-creation of clients and schemes
- Distributed locking to prevent concurrent runs
"""
import logging
from datetime import datetime, timedelta
from typing import Optional
import hashlib
import json

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from clients.models import CorporateClient, Scheme
from jobs.models import Job, ConciergeItem

from .models import IngestionRun, IngestionRunLog, IngestionWatermark
from .field_mappings import (
    get_job_mappings, get_concierge_mappings, transform_row
)
from .validators import BatchValidator, CircuitBreakerError, ReferentialValidator
from .snowflake_client import get_snowflake_client, SnowflakeClient

logger = logging.getLogger(__name__)


class IngestionService:
    """
    Main service for ingesting data from Snowflake.
    
    Handles:
    - Incremental ingestion using watermark logic
    - Batch processing with pagination
    - Idempotent inserts (skip existing records)
    - Auto-creation of clients and schemes
    - Per-record logging
    """
    
    def __init__(self, snowflake_client: Optional[SnowflakeClient] = None):
        """
        Initialize the ingestion service.
        
        Args:
            snowflake_client: Optional Snowflake client (for testing)
        """
        self._snowflake_client = snowflake_client
        self.referential_validator = ReferentialValidator()
    
    @property
    def snowflake_client(self) -> SnowflakeClient:
        """Get the Snowflake client, creating if necessary."""
        if self._snowflake_client is None:
            self._snowflake_client = get_snowflake_client()
        return self._snowflake_client
    
    def get_last_watermark(self, source: str) -> Optional[datetime]:
        """Get the last successful watermark for a source."""
        try:
            watermark = IngestionWatermark.objects.get(source=source)
            return watermark.last_watermark
        except IngestionWatermark.DoesNotExist:
            return None
    
    def update_watermark(self, source: str, watermark: datetime, run: IngestionRun):
        """Update the watermark for a source."""
        IngestionWatermark.objects.update_or_create(
            source=source,
            defaults={
                'last_watermark': watermark,
                'last_run': run,
            }
        )
    
    def ingest_jobs(
        self,
        run: IngestionRun,
        watermark_start: Optional[datetime] = None,
        watermark_end: Optional[datetime] = None,
        client_filter: Optional[str] = None
    ) -> dict:
        """
        Ingest jobs from Snowflake.
        
        Args:
            run: The IngestionRun to track this ingestion
            watermark_start: Start of date range (uses last watermark if None)
            watermark_end: End of date range (uses now if None)
            client_filter: Optional client name to filter records
            
        Returns:
            Dictionary with ingestion statistics
        """
        source = 'jobs'
        mappings = get_job_mappings()
        validator = BatchValidator(mappings)
        
        # Determine watermark range
        if watermark_start is None:
            watermark_start = self.get_last_watermark(source)
            if watermark_start is None:
                # First run - start from epoch or a reasonable default
                watermark_start = datetime(2020, 1, 1)
        
        if watermark_end is None:
            watermark_end = timezone.now()
        
        # Update run with watermark info
        run.watermark_start = watermark_start
        run.watermark_end = watermark_end
        run.save()
        
        # Build the query
        table = f"{settings.SNOWFLAKE_DATABASE}.{settings.SNOWFLAKE_SCHEMA}.{settings.SNOWFLAKE_JOBS_TABLE}"
        watermark_field = settings.INGEST_JOBS_WATERMARK_FIELD
        client_field = settings.INGEST_JOBS_CLIENT_FIELD
        
        query, params = self.snowflake_client.build_incremental_query(
            table=table,
            watermark_field=watermark_field,
            watermark_start=watermark_start,
            watermark_end=watermark_end,
            client_filter_field=client_field if client_filter else None,
            client_filter_value=client_filter
        )
        
        stats = {
            'total': 0,
            'inserted': 0,
            'skipped': 0,
            'errors': 0,
            'clients_created': 0,
            'schemes_created': 0,
        }
        
        try:
            for batch in self.snowflake_client.fetch_paginated(query, params):
                batch_stats = self._process_job_batch(batch, run, mappings)
                
                stats['total'] += batch_stats['total']
                stats['inserted'] += batch_stats['inserted']
                stats['skipped'] += batch_stats['skipped']
                stats['errors'] += batch_stats['errors']
                stats['clients_created'] += batch_stats.get('clients_created', 0)
                stats['schemes_created'] += batch_stats.get('schemes_created', 0)
                
                # Update run progress
                run.total = stats['total']
                run.inserted = stats['inserted']
                run.skipped = stats['skipped']
                run.errors_count = stats['errors']
                run.save()
            
            # Update watermark on success
            if stats['errors'] == 0 or run.status != 'failed':
                self.update_watermark(source, watermark_end, run)
            
            return stats
            
        except CircuitBreakerError as e:
            logger.error(f"Circuit breaker triggered: {e}")
            run.status = 'failed'
            run.error_summary = {'circuit_breaker': str(e)}
            run.save()
            raise
    
    def _process_job_batch(
        self,
        batch: list[dict],
        run: IngestionRun,
        mappings: list
    ) -> dict:
        """Process a single batch of job records."""
        stats = {
            'total': len(batch),
            'inserted': 0,
            'skipped': 0,
            'errors': 0,
            'clients_created': 0,
            'schemes_created': 0,
        }
        
        client_field = settings.INGEST_JOBS_CLIENT_FIELD
        
        with transaction.atomic():
            for row in batch:
                try:
                    # Transform the row
                    transformed = transform_row(row, mappings)
                    job_id = transformed.get('job_id')
                    
                    if not job_id:
                        self._log_error(run, 'UNKNOWN', 'Missing job_id', row)
                        stats['errors'] += 1
                        continue
                    
                    # Check if job already exists (idempotent - skip)
                    if Job.objects.filter(job_id=job_id).exists():
                        # Get existing job's client for logging
                        existing_job = Job.objects.filter(job_id=job_id).select_related('client').first()
                        self._log_skip(run, job_id, 'Already exists', client=existing_job.client if existing_job else None)
                        stats['skipped'] += 1
                        continue
                    
                    # Get or create client
                    client_name = row.get(client_field, '').strip()
                    if not client_name:
                        self._log_error(run, job_id, f'Missing {client_field}', row)
                        stats['errors'] += 1
                        continue
                    
                    client, client_created = self.referential_validator.get_or_create_client(client_name)
                    if client_created:
                        stats['clients_created'] += 1
                    
                    # Get or create scheme
                    scheme_id = transformed.get('member_scheme_id', '').strip()
                    scheme_name = transformed.get('member_scheme_name', '').strip()
                    
                    if scheme_id:
                        scheme, scheme_created = Scheme.objects.get_or_create(
                            scheme_id=scheme_id,
                            defaults={
                                'client': client,
                                'name': scheme_name or scheme_id,
                            }
                        )
                        if scheme_created:
                            stats['schemes_created'] += 1
                    
                    # Create the job
                    Job.objects.create(
                        client=client,
                        job_id=job_id,
                        raw_data=row,
                        **{k: v for k, v in transformed.items() if k != 'job_id'}
                    )
                    
                    self._log_insert(run, job_id, client=client)
                    stats['inserted'] += 1
                    
                except Exception as e:
                    job_id = row.get('JOB_ID', 'UNKNOWN')
                    self._log_error(run, str(job_id), str(e), row)
                    stats['errors'] += 1
                    logger.error(f"Error processing job {job_id}: {e}")
        
        return stats
    
    def ingest_concierge(
        self,
        run: IngestionRun,
        watermark_start: Optional[datetime] = None,
        watermark_end: Optional[datetime] = None,
        client_filter: Optional[str] = None
    ) -> dict:
        """
        Ingest concierge items from Snowflake.
        
        Args:
            run: The IngestionRun to track this ingestion
            watermark_start: Start of date range (uses last watermark if None)
            watermark_end: End of date range (uses now if None)
            client_filter: Optional client name to filter records
            
        Returns:
            Dictionary with ingestion statistics
        """
        source = 'concierge'
        mappings = get_concierge_mappings()
        
        # Determine watermark range
        if watermark_start is None:
            watermark_start = self.get_last_watermark(source)
            if watermark_start is None:
                watermark_start = datetime(2020, 1, 1)
        
        if watermark_end is None:
            watermark_end = timezone.now()
        
        # Update run with watermark info
        run.watermark_start = watermark_start
        run.watermark_end = watermark_end
        run.save()
        
        # Build the query
        table = f"{settings.SNOWFLAKE_DATABASE}.{settings.SNOWFLAKE_SCHEMA}.{settings.SNOWFLAKE_CONCIERGE_TABLE}"
        watermark_field = settings.INGEST_CONCIERGE_WATERMARK_FIELD
        client_field = settings.INGEST_CONCIERGE_CLIENT_FIELD
        
        query, params = self.snowflake_client.build_incremental_query(
            table=table,
            watermark_field=watermark_field,
            watermark_start=watermark_start,
            watermark_end=watermark_end,
            client_filter_field=client_field if client_filter else None,
            client_filter_value=client_filter
        )
        
        stats = {
            'total': 0,
            'inserted': 0,
            'skipped': 0,
            'errors': 0,
            'clients_created': 0,
            'schemes_created': 0,
        }
        
        try:
            for batch in self.snowflake_client.fetch_paginated(query, params):
                batch_stats = self._process_concierge_batch(batch, run, mappings)
                
                stats['total'] += batch_stats['total']
                stats['inserted'] += batch_stats['inserted']
                stats['skipped'] += batch_stats['skipped']
                stats['errors'] += batch_stats['errors']
                stats['clients_created'] += batch_stats.get('clients_created', 0)
                stats['schemes_created'] += batch_stats.get('schemes_created', 0)
                
                # Update run progress
                run.total = stats['total']
                run.inserted = stats['inserted']
                run.skipped = stats['skipped']
                run.errors_count = stats['errors']
                run.save()
            
            # Update watermark on success
            if stats['errors'] == 0 or run.status != 'failed':
                self.update_watermark(source, watermark_end, run)
            
            return stats
            
        except CircuitBreakerError as e:
            logger.error(f"Circuit breaker triggered: {e}")
            run.status = 'failed'
            run.error_summary = {'circuit_breaker': str(e)}
            run.save()
            raise
    
    def _process_concierge_batch(
        self,
        batch: list[dict],
        run: IngestionRun,
        mappings: list
    ) -> dict:
        """Process a single batch of concierge item records."""
        stats = {
            'total': len(batch),
            'inserted': 0,
            'skipped': 0,
            'errors': 0,
            'clients_created': 0,
            'schemes_created': 0,
        }
        
        client_field = settings.INGEST_CONCIERGE_CLIENT_FIELD
        
        with transaction.atomic():
            for row in batch:
                try:
                    # Transform the row
                    transformed = transform_row(row, mappings)
                    
                    # Get composite key
                    summary_id = transformed.get('summary_id', '')
                    ci_id = transformed.get('concierge_item_id', '')
                    task_id = transformed.get('task_id', '')
                    
                    if not (summary_id and ci_id and task_id):
                        self._log_error(run, 'UNKNOWN', 'Missing composite key fields', row)
                        stats['errors'] += 1
                        continue
                    
                    record_key = f"{summary_id}-{ci_id}-{task_id}"
                    
                    # Check if already exists (idempotent - skip)
                    if ConciergeItem.objects.filter(
                        summary_id=summary_id,
                        concierge_item_id=ci_id,
                        task_id=task_id
                    ).exists():
                        # Get existing item's client for logging
                        existing_item = ConciergeItem.objects.filter(
                            summary_id=summary_id,
                            concierge_item_id=ci_id,
                            task_id=task_id
                        ).select_related('client').first()
                        self._log_skip(run, record_key, 'Already exists', client=existing_item.client if existing_item else None)
                        stats['skipped'] += 1
                        continue
                    
                    # Get or create client
                    client_name = row.get(client_field, '').strip()
                    if not client_name:
                        self._log_error(run, record_key, f'Missing {client_field}', row)
                        stats['errors'] += 1
                        continue
                    
                    client, client_created = self.referential_validator.get_or_create_client(client_name)
                    if client_created:
                        stats['clients_created'] += 1
                    
                    # Get or create scheme
                    scheme_id = transformed.get('scheme_id', '').strip()
                    scheme_name = transformed.get('scheme_name', '').strip()
                    
                    if scheme_id:
                        scheme, scheme_created = Scheme.objects.get_or_create(
                            scheme_id=scheme_id,
                            defaults={
                                'client': client,
                                'name': scheme_name or scheme_id,
                            }
                        )
                        if scheme_created:
                            stats['schemes_created'] += 1
                    
                    # Create the concierge item
                    ConciergeItem.objects.create(
                        client=client,
                        raw_data=row,
                        **transformed
                    )
                    
                    self._log_insert(run, record_key, client=client)
                    stats['inserted'] += 1
                    
                except Exception as e:
                    summary_id = row.get('SUMMARY_ID', '')
                    ci_id = row.get('CONCIERGE_ITEM_ID', '')
                    task_id = row.get('TASK_ID', '')
                    record_key = f"{summary_id}-{ci_id}-{task_id}" if any([summary_id, ci_id, task_id]) else 'UNKNOWN'
                    self._log_error(run, record_key, str(e), row)
                    stats['errors'] += 1
                    logger.error(f"Error processing concierge item {record_key}: {e}")
        
        return stats
    
    def _log_insert(self, run: IngestionRun, record_key: str, client=None):
        """Log a successful insert."""
        IngestionRunLog.objects.create(
            run=run,
            client=client,
            record_key=record_key,
            action='insert'
        )
    
    def _log_skip(self, run: IngestionRun, record_key: str, reason: str, client=None):
        """Log a skipped record."""
        IngestionRunLog.objects.create(
            run=run,
            client=client,
            record_key=record_key,
            action='skip',
            reason=reason
        )
    
    def _log_error(self, run: IngestionRun, record_key: str, reason: str, raw_data: dict = None, client=None):
        """Log an error record."""
        IngestionRunLog.objects.create(
            run=run,
            client=client,
            record_key=record_key,
            action='error',
            reason=reason,
            raw_data=raw_data
        )
