"""
Sharing models for the Rules module.
Provides structures for client-based sharing and global rule requests.
"""
from django.db import models
from django.conf import settings


class RuleGroupShareInvite(models.Model):
    """
    Invitation to share a rule group with another client.
    When accepted, the rule group is cloned to the target client.
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
    ]
    
    rule_group = models.ForeignKey(
        'rules.RuleGroup',
        on_delete=models.CASCADE,
        related_name='share_invites'
    )
    from_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_share_invites'
    )
    to_client = models.ForeignKey(
        'clients.CorporateClient',
        on_delete=models.CASCADE,
        related_name='received_share_invites'
    )
    # User who accepted (if accepted)
    accepted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='accepted_share_invites'
    )
    # The cloned rule group created on acceptance
    cloned_rule_group = models.ForeignKey(
        'rules.RuleGroup',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='source_invite'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        # Prevent duplicate pending invites for same rule group and target client
        constraints = [
            models.UniqueConstraint(
                fields=['rule_group', 'to_client'],
                condition=models.Q(status='pending'),
                name='unique_pending_share_invite'
            )
        ]
    
    def __str__(self):
        return f"Share invite: {self.rule_group.name} -> {self.to_client.name} ({self.status})"


class GlobalRuleRequest(models.Model):
    """
    Request to make a rule group global.
    Requires admin approval.
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    
    rule_group = models.ForeignKey(
        'rules.RuleGroup',
        on_delete=models.CASCADE,
        related_name='global_requests'
    )
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='global_rule_requests'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_global_requests'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    request_notes = models.TextField(blank=True, default='')
    review_notes = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        # Prevent duplicate pending requests for same rule group
        constraints = [
            models.UniqueConstraint(
                fields=['rule_group'],
                condition=models.Q(status='pending'),
                name='unique_pending_global_request'
            )
        ]
    
    def __str__(self):
        return f"Global request: {self.rule_group.name} ({self.status})"
