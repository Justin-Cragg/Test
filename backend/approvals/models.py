"""
Models for the Approvals module.
Provides structures for locking periods and tracking approval submissions.
"""
from django.db import models
from django.conf import settings
from clients.models import CorporateClient


class ApprovalPeriod(models.Model):
    """
    Represents a locked billing period for a client.
    When a period is locked:
    - No new cleansing runs can be started for that date range
    - Existing items in the period cannot be modified (cleansed data is final)
    - Items can still be reviewed but not changed
    """
    STATUS_CHOICES = [
        ('open', 'Open'),  # Period is open for cleansing/review
        ('locked', 'Locked'),  # Period is locked, no changes allowed
        ('submitted', 'Submitted'),  # Period has been submitted to client
        ('approved', 'Approved'),  # Client has approved the data
    ]
    
    DATASET_TYPE_CHOICES = [
        ('job', 'Job'),
        ('concierge', 'Concierge'),
        ('all', 'All'),  # Locks both job and concierge items
    ]
    
    client = models.ForeignKey(
        CorporateClient,
        on_delete=models.CASCADE,
        related_name='approval_periods'
    )
    dataset_type = models.CharField(
        max_length=20,
        choices=DATASET_TYPE_CHOICES,
        default='all'
    )
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='open'
    )
    
    # Lock details
    locked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='locked_periods'
    )
    locked_at = models.DateTimeField(null=True, blank=True)
    lock_reason = models.TextField(blank=True, default='')
    
    # Submission details
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='submitted_periods'
    )
    submitted_at = models.DateTimeField(null=True, blank=True)
    submission_notes = models.TextField(blank=True, default='')
    
    # Approval details
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_periods'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    approval_notes = models.TextField(blank=True, default='')
    
    # Audit fields
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_approval_periods'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-start_date', 'client__name']
        # Prevent overlapping periods for the same client and dataset type
        constraints = [
            models.CheckConstraint(
                check=models.Q(start_date__lte=models.F('end_date')),
                name='approval_period_valid_date_range'
            )
        ]
    
    def __str__(self):
        return f"{self.client.name} - {self.dataset_type} - {self.start_date} to {self.end_date} ({self.status})"
    
    @property
    def is_locked(self):
        """Check if the period is in a locked state (locked, submitted, or approved)."""
        return self.status in ['locked', 'submitted', 'approved']
    
    @property
    def can_be_modified(self):
        """Check if items in this period can still be modified."""
        return self.status == 'open'


class ApprovalSubmission(models.Model):
    """
    Tracks a submission of approved data for a period.
    Captures a snapshot of the data state at submission time.
    """
    approval_period = models.ForeignKey(
        ApprovalPeriod,
        on_delete=models.CASCADE,
        related_name='submissions'
    )
    
    # Submission statistics
    total_items = models.PositiveIntegerField(default=0)
    cleansed_items = models.PositiveIntegerField(default=0)
    deleted_items = models.PositiveIntegerField(default=0)
    committed_items = models.PositiveIntegerField(default=0)
    uncommitted_items = models.PositiveIntegerField(default=0)
    
    # Detailed breakdown by rule type
    stats_by_rule_type = models.JSONField(default=dict)
    # E.g., {'standard': 50, 'ai': 30, 'manual': 10, 'none': 10}
    
    # Detailed breakdown by action type
    stats_by_action = models.JSONField(default=dict)
    # E.g., {'update': 40, 'delete': 20, 'highlight': 15, 'split': 5, 'none': 20}
    
    # Export reference (if an export was generated)
    export_file_path = models.CharField(max_length=500, blank=True, default='')
    
    # Notes
    notes = models.TextField(blank=True, default='')
    
    # Audit fields
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_submissions'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Submission for {self.approval_period} at {self.created_at}"
