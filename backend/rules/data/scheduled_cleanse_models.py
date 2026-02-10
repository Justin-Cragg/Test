"""
Models for scheduled cleanse configurations.

Allows users to configure rule groups and rules that automatically trigger
when jobs or concierge items are ingested (via manual upload or Snowflake).
"""
from django.db import models
from django.conf import settings
from clients.models import CorporateClient
from .models import RuleGroup, Rule


class ScheduledCleanse(models.Model):
    """
    Configuration for auto-cleansing when data is ingested.
    
    Each client can have one scheduled cleanse configuration per dataset type.
    When enabled, it will automatically trigger cleansing after data ingestion.
    """
    DATASET_TYPES = (
        ('job', 'Jobs'),
        ('concierge', 'Concierge Items'),
    )
    
    client = models.ForeignKey(
        CorporateClient, 
        on_delete=models.CASCADE, 
        related_name='scheduled_cleanses'
    )
    name = models.CharField(max_length=255, default='Default Schedule')
    dataset_type = models.CharField(max_length=20, choices=DATASET_TYPES, default='job')
    is_enabled = models.BooleanField(default=False)
    
    # Audit fields
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_scheduled_cleanses'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['client', 'dataset_type']
        ordering = ['client', 'dataset_type']
    
    def __str__(self):
        return f"{self.client.name} - {self.get_dataset_type_display()} Scheduled Cleanse"


class ScheduledCleanseRuleGroup(models.Model):
    """
    Associates a rule group with a scheduled cleanse configuration.
    
    Maintains ordering of rule groups for execution sequence.
    Individual rules can be disabled while keeping the group enabled.
    """
    scheduled_cleanse = models.ForeignKey(
        ScheduledCleanse,
        on_delete=models.CASCADE,
        related_name='rule_group_configs'
    )
    rule_group = models.ForeignKey(
        RuleGroup,
        on_delete=models.CASCADE,
        related_name='scheduled_cleanse_configs'
    )
    order = models.PositiveIntegerField(default=0)
    is_enabled = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['order']
        unique_together = ['scheduled_cleanse', 'rule_group']
    
    def __str__(self):
        return f"{self.scheduled_cleanse} - {self.rule_group.name} (order: {self.order})"


class ScheduledCleanseDisabledRule(models.Model):
    """
    Tracks individual rules that are disabled within a scheduled cleanse rule group.
    
    By default, all rules in an enabled rule group are executed.
    This model allows excluding specific rules without disabling the entire group.
    """
    rule_group_config = models.ForeignKey(
        ScheduledCleanseRuleGroup,
        on_delete=models.CASCADE,
        related_name='disabled_rules'
    )
    rule = models.ForeignKey(
        Rule,
        on_delete=models.CASCADE,
        related_name='scheduled_cleanse_disabled'
    )
    
    class Meta:
        unique_together = ['rule_group_config', 'rule']
    
    def __str__(self):
        return f"{self.rule_group_config} - Disabled: {self.rule.name}"


class ScheduledCleanseRun(models.Model):
    """
    Tracks each execution of a scheduled cleanse.
    
    Records when auto-cleansing was triggered and links to the actual CleanseRun.
    """
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    )
    
    TRIGGER_TYPES = (
        ('manual_upload', 'Manual Upload'),
        ('snowflake_ingestion', 'Snowflake Ingestion'),
    )
    
    scheduled_cleanse = models.ForeignKey(
        ScheduledCleanse,
        on_delete=models.CASCADE,
        related_name='runs'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    trigger_type = models.CharField(max_length=30, choices=TRIGGER_TYPES)
    trigger_details = models.JSONField(default=dict, blank=True)  # Store ingestion run ID, etc.
    
    # Link to the actual cleanse run created
    cleanse_run = models.ForeignKey(
        'cleanser.CleanseRun',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='scheduled_cleanse_runs'
    )
    
    # Stats summary
    items_processed = models.IntegerField(default=0)
    items_modified = models.IntegerField(default=0)
    error_message = models.TextField(blank=True, null=True)
    
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-started_at']
    
    def __str__(self):
        return f"{self.scheduled_cleanse} - {self.trigger_type} - {self.status}"
