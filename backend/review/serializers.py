"""
Serializers for the Review & Approve module.
"""
from rest_framework import serializers
from jobs.models import Job, ConciergeItem
from cleanser.models import CleanseRun


class CleanseRunSelectSerializer(serializers.ModelSerializer):
    """Serializer for selecting cleanse runs in the review interface."""
    period = serializers.SerializerMethodField()
    
    class Meta:
        model = CleanseRun
        fields = ['id', 'start_date', 'end_date', 'mode', 'status', 
                  'stats', 'created_at', 'is_committed', 'period',
                  'rule_groups_applied']
    
    def get_period(self, obj):
        return f"{obj.start_date.strftime('%d/%m/%Y')} - {obj.end_date.strftime('%d/%m/%Y')}"


class ReviewItemSerializer(serializers.Serializer):
    """
    Generic serializer for review items (works for both Job and ConciergeItem).
    Focuses on the fields needed for review: ID, rule type, rule name, and data.
    """
    id = serializers.IntegerField()
    item_id = serializers.SerializerMethodField()
    item_type = serializers.SerializerMethodField()
    rule_type = serializers.SerializerMethodField()  # Primary rule type for filtering
    rule_types = serializers.SerializerMethodField()  # All rule types applied
    rule_name = serializers.SerializerMethodField()
    applied_rules = serializers.SerializerMethodField()  # Full list of rules with types
    is_deleted = serializers.BooleanField()
    is_approved = serializers.BooleanField()  # Whether item has been approved in review
    raw_data = serializers.JSONField()
    cleansed_data = serializers.SerializerMethodField()  # Use method to ensure fallback to raw_data
    cleansing_log = serializers.JSONField()
    highlights = serializers.SerializerMethodField()
    
    def get_cleansed_data(self, obj):
        """Return cleansed_data, or raw_data if cleansed_data is empty/null."""
        if obj.cleansed_data and isinstance(obj.cleansed_data, dict) and len(obj.cleansed_data) > 0:
            return obj.cleansed_data
        return obj.raw_data
    
    def get_item_id(self, obj):
        """Return the actual job_id or concierge_item_id, not the database index."""
        if hasattr(obj, 'job_id'):
            return obj.job_id
        elif hasattr(obj, 'concierge_item_id'):
            return obj.concierge_item_id
        return str(obj.id)
    
    def get_item_type(self, obj):
        """Return the type of item."""
        return 'Job' if hasattr(obj, 'job_id') else 'ConciergeItem'
    
    def get_rule_type(self, obj):
        """
        Determine the primary rule type applied to this item.
        Priority: split > delete > update > highlight > none
        
        Note: Split items have is_deleted=True (original is replaced), 
        so we must check for split BEFORE checking is_deleted.
        """
        cleansing_log = obj.cleansing_log or []
        
        # Get action types from log (filter by run_ids if provided)
        run_ids = self.context.get('run_ids', [])
        if run_ids:
            filtered_log = [log for log in cleansing_log if log.get('run_id') in run_ids]
        else:
            filtered_log = cleansing_log
        
        action_types = [log.get('action_type', '').lower() for log in filtered_log]
        
        # Check for split FIRST (split items have is_deleted=True for the original)
        if 'split' in action_types or '_split_rows' in (obj.cleansed_data or {}):
            return 'split'
        
        # Now check for delete
        if obj.is_deleted or 'delete' in action_types:
            return 'delete'
        
        # Check for update
        if 'update' in action_types:
            return 'update'
        
        # Check for highlight
        if 'highlight' in action_types:
            return 'highlight'
        
        return 'none'
    
    def get_rule_types(self, obj):
        """Get ALL rule types applied to this item (for display)."""
        cleansing_log = obj.cleansing_log or []
        
        # Filter by run_ids if provided in context
        run_ids = self.context.get('run_ids', [])
        if run_ids:
            cleansing_log = [log for log in cleansing_log if log.get('run_id') in run_ids]
        
        # Get unique action types in order they were applied
        seen = set()
        action_types = []
        for log in cleansing_log:
            action_type = log.get('action_type', '').lower()
            if action_type and action_type not in seen:
                seen.add(action_type)
                action_types.append(action_type)
        
        return action_types if action_types else ['none']
    
    def get_applied_rules(self, obj):
        """Get full list of rules applied with their types and details."""
        from rules.models import Rule
        
        cleansing_log = obj.cleansing_log or []
        
        # Filter by run_ids if provided in context
        run_ids = self.context.get('run_ids', [])
        if run_ids:
            cleansing_log = [log for log in cleansing_log if log.get('run_id') in run_ids]
        
        # Build a cache of rule_name -> rule_id for this client
        client_id = getattr(obj, 'client_id', None)
        rule_name_to_id = {}
        if client_id:
            rules = Rule.objects.filter(client_id=client_id).values('id', 'name')
            rule_name_to_id = {r['name']: r['id'] for r in rules}
        
        return [
            {
                'rule_name': log.get('rule_name', 'Unknown'),
                'rule_id': log.get('rule_id') or rule_name_to_id.get(log.get('rule_name')),
                'action_type': log.get('action_type', '').lower(),
                'details': log.get('details', ''),
                'reason': log.get('reason', ''),
                'run_id': log.get('run_id')
            }
            for log in cleansing_log
        ]
    
    def get_rule_name(self, obj):
        """Get the names of rules applied."""
        cleansing_log = obj.cleansing_log or []
        if not cleansing_log:
            return 'None'
        
        # Filter by run_ids if provided in context
        run_ids = self.context.get('run_ids', [])
        if run_ids:
            cleansing_log = [log for log in cleansing_log if log.get('run_id') in run_ids]
        
        rule_names = list(set(log.get('rule_name', 'Unknown') for log in cleansing_log if log.get('rule_name')))
        return ', '.join(rule_names) if rule_names else 'None'
    
    def get_highlights(self, obj):
        """Get highlight information from cleansed_data."""
        cleansed_data = obj.cleansed_data or {}
        return cleansed_data.get('_highlights', [])


class BulkActionSerializer(serializers.Serializer):
    """Serializer for bulk actions on review items."""
    item_ids = serializers.ListField(
        child=serializers.IntegerField(),
        min_length=1,
        help_text="List of item database IDs to act upon"
    )
    item_type = serializers.ChoiceField(
        choices=['job', 'concierge'],
        help_text="Type of items"
    )
    action = serializers.ChoiceField(
        choices=['remove_rule', 'delete', 'highlight', 'update', 'split', 'restore'],
        help_text="Action to perform"
    )
    # Reason for the manual action (required for most actions)
    reason = serializers.CharField(
        required=True,
        min_length=1,
        help_text="Reason for applying this manual action"
    )
    # How to apply the action: 'stack' on existing or 'replace' existing
    apply_mode = serializers.ChoiceField(
        choices=['stack', 'replace'],
        default='stack',
        required=False,
        help_text="'stack' adds to existing changes, 'replace' removes previous manual changes first"
    )
    # Optional fields for specific actions
    highlight_color = serializers.CharField(required=False, allow_blank=True)
    updates = serializers.JSONField(required=False)  # For update action: list of {field, value}
    split_config = serializers.JSONField(required=False)  # For split action
    run_id = serializers.IntegerField(required=False)  # Which run's changes to remove
    
    def validate(self, data):
        action = data.get('action')
        
        if action == 'highlight' and not data.get('highlight_color'):
            raise serializers.ValidationError({"highlight_color": "Required for highlight action"})
        
        if action == 'update' and not data.get('updates'):
            raise serializers.ValidationError({"updates": "Required for update action"})
            
        return data


class SingleItemUpdateSerializer(serializers.Serializer):
    """Serializer for updating a single item."""
    item_type = serializers.ChoiceField(choices=['job', 'concierge'])
    cleansed_data = serializers.JSONField()


class ApplyRuleSerializer(serializers.Serializer):
    """Serializer for applying a manual rule action."""
    item_ids = serializers.ListField(
        child=serializers.IntegerField(),
        min_length=1
    )
    item_type = serializers.ChoiceField(choices=['job', 'concierge'])
    action_type = serializers.ChoiceField(
        choices=['delete', 'highlight', 'update', 'split', 'restore']
    )
    action_config = serializers.JSONField(required=False, default=dict)
    # For highlight: {"color": "yellow"}
    # For update: {"updates": [{"field": "...", "value": "..."}]}
    # For split: {"split_field": "...", "delimiter": "..."}
