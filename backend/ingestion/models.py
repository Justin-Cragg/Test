"""
Ingestion models for tracking Snowflake data pipeline runs and per-record logs.
"""
import uuid
from django.db import models
from django.conf import settings
from clients.models import CorporateClient


class IngestionRun(models.Model):
    """
    Tracks each ingestion run with metrics and status.
    
    Each run represents a single execution of the ingestion pipeline,
    either scheduled (every 12 hours), manual, or backfill.
    """
    SOURCE_CHOICES = [
        ('jobs', 'Jobs'),
        ('concierge', 'Concierge'),
    ]
    
    TRIGGER_CHOICES = [
        ('schedule', 'Schedule'),
        ('manual', 'Manual'),
        ('backfill', 'Backfill'),
    ]
    
    STATUS_CHOICES = [
        ('running', 'Running'),
        ('success', 'Success'),
        ('partial', 'Partial'),
        ('failed', 'Failed'),
        ('skipped', 'Skipped'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, db_index=True)
    trigger = models.CharField(max_length=20, choices=TRIGGER_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='running', db_index=True)
    
    # Timing
    started_at = models.DateTimeField(auto_now_add=True, db_index=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    
    # Watermark range for incremental ingestion
    watermark_start = models.DateTimeField(null=True, blank=True)
    watermark_end = models.DateTimeField(null=True, blank=True)
    
    # Metrics
    total = models.IntegerField(default=0, help_text="Total records processed")
    inserted = models.IntegerField(default=0, help_text="New records inserted")
    updated = models.IntegerField(default=0, help_text="Records updated (manual only)")
    skipped = models.IntegerField(default=0, help_text="Records skipped (already exist)")
    errors_count = models.IntegerField(default=0, help_text="Records with errors")
    
    # Optional client scope for filtered runs
    client_scope = models.ForeignKey(
        CorporateClient,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='ingestion_runs',
        help_text="If set, only ingested data for this client"
    )
    
    # Error summary for quick visibility
    error_summary = models.JSONField(
        default=dict,
        blank=True,
        help_text="Top error reasons with counts"
    )
    
    # Celery task tracking
    celery_task_id = models.CharField(max_length=255, null=True, blank=True)
    
    # Audit
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_ingestion_runs'
    )
    
    class Meta:
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['source', 'status']),
            models.Index(fields=['started_at', 'status']),
        ]
    
    def __str__(self):
        return f"{self.source} - {self.trigger} - {self.started_at.strftime('%Y-%m-%d %H:%M')}"
    
    @property
    def duration_seconds(self):
        """Calculate run duration in seconds."""
        if self.ended_at and self.started_at:
            return (self.ended_at - self.started_at).total_seconds()
        return None


class IngestionRunLog(models.Model):
    """
    Per-record log for each ingestion run.
    
    Tracks the action taken for each record (insert, skip, update, error)
    along with reason for skips/errors and which client it belongs to.
    """
    ACTION_CHOICES = [
        ('insert', 'Insert'),
        ('skip', 'Skip'),
        ('update', 'Update'),
        ('error', 'Error'),
    ]
    
    run = models.ForeignKey(
        IngestionRun,
        on_delete=models.CASCADE,
        related_name='logs'
    )
    client = models.ForeignKey(
        CorporateClient,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='ingestion_logs',
        help_text="Client this record belongs to"
    )
    record_key = models.CharField(
        max_length=255,
        db_index=True,
        help_text="Natural key (e.g., job_id or composite key)"
    )
    action = models.CharField(max_length=20, choices=ACTION_CHOICES, db_index=True)
    reason = models.TextField(blank=True, help_text="Reason for skip or error")
    timestamp = models.DateTimeField(auto_now_add=True)
    
    # Store raw data for error debugging (optional)
    raw_data = models.JSONField(
        null=True,
        blank=True,
        help_text="Raw record data for debugging errors"
    )
    
    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['run', 'action']),
            models.Index(fields=['client', 'action']),
            models.Index(fields=['run', 'client']),
        ]
    
    def __str__(self):
        client_name = self.client.name if self.client else 'Unknown'
        return f"{self.run_id} - {client_name} - {self.record_key} - {self.action}"


class IngestionWatermark(models.Model):
    """
    Stores the last successful watermark for each source.
    
    Used for incremental ingestion to know where to resume.
    """
    SOURCE_CHOICES = [
        ('jobs', 'Jobs'),
        ('concierge', 'Concierge'),
    ]
    
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, unique=True)
    last_watermark = models.DateTimeField(
        help_text="Last successful watermark value"
    )
    last_run = models.ForeignKey(
        IngestionRun,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+'
    )
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Ingestion Watermarks"
    
    def __str__(self):
        return f"{self.source} - {self.last_watermark}"
