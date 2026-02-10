from django.db import models
from django.conf import settings
from clients.models import CorporateClient


class CleanseRun(models.Model):
    """
    Tracks individual cleansing runs with their date ranges and status.
    Used to manage period-based cleansing and prevent re-cleansing committed data.
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    DATASET_TYPE_CHOICES = [
        ('job', 'Job'),
        ('concierge', 'Concierge'),
    ]
    
    MODE_CHOICES = [
        ('replace', 'Replace'),
        ('continue', 'Continue'),
    ]
    
    TRIGGER_SOURCE_CHOICES = [
        ('manual', 'Manual'),
        ('scheduled_manual_upload', 'Scheduled (Manual Upload)'),
        ('scheduled_snowflake_ingestion', 'Scheduled (Snowflake)'),
    ]
    
    client = models.ForeignKey(
        CorporateClient, 
        on_delete=models.CASCADE, 
        related_name='cleanse_runs'
    )
    dataset_type = models.CharField(max_length=20, choices=DATASET_TYPE_CHOICES)
    start_date = models.DateField()
    end_date = models.DateField()
    mode = models.CharField(max_length=20, choices=MODE_CHOICES, default='replace')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    task_id = models.CharField(max_length=100, blank=True, null=True, unique=True)
    trigger_source = models.CharField(
        max_length=50, 
        choices=TRIGGER_SOURCE_CHOICES, 
        default='manual',
        help_text='What triggered this cleanse run'
    )
    
    # Rule groups applied in this run (stored as list of IDs and names for history)
    rule_groups_applied = models.JSONField(default=list)
    
    # Scheme filter applied in this run (stored as list of scheme IDs)
    # Empty list means all schemes were included
    schemes_applied = models.JSONField(default=list, blank=True)
    
    # Statistics from the run
    stats = models.JSONField(default=dict)  # {processed, changes, deleted, split, skipped}
    
    # Commit protection
    is_committed = models.BooleanField(default=False)
    committed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='committed_cleanse_runs'
    )
    committed_at = models.DateTimeField(null=True, blank=True)
    
    # Audit fields
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_cleanse_runs'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.client.name} - {self.dataset_type} - {self.start_date} to {self.end_date}"
