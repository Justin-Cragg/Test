from django.db import models
from django.conf import settings
from clients.models import CorporateClient


class RuleGroup(models.Model):
    client = models.ForeignKey(CorporateClient, on_delete=models.CASCADE, related_name='rule_groups')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_rule_groups'
    )
    name = models.CharField(max_length=255)
    description = models.TextField(default='')
    is_active = models.BooleanField(default=True)
    is_global = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.client.name} - {self.name}"

class Rule(models.Model):
    RULE_TYPES = (
        ('STANDARD', 'Standard'),
        ('AI', 'AI'),
    )

    client = models.ForeignKey(CorporateClient, on_delete=models.CASCADE, related_name='rules')
    group = models.ForeignKey(RuleGroup, on_delete=models.CASCADE, related_name='rules', null=True, blank=True)
    name = models.CharField(max_length=255)
    description = models.TextField(default='')
    rule_type = models.CharField(max_length=20, choices=RULE_TYPES, default='STANDARD')
    
    # For Standard Rules: JSON structure defining conditions (e.g., {"field": "Job_Status", "operator": "equals", "value": "Done"})
    # Now supports recursive structure: {"operator": "AND", "conditions": [...]}
    conditions = models.JSONField(default=dict, blank=True)
    
    # For AI Rules: Prompt template
    ai_prompt = models.TextField(blank=True, null=True)
    
    # Actions: JSON structure (e.g., {"type": "delete"} or {"type": "highlight", "color": "red"})
    action = models.JSONField(default=dict)
    
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.client.name} - {self.name}"
