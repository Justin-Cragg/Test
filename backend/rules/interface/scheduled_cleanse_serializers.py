"""
Serializers for scheduled cleanse configurations.
"""
from rest_framework import serializers
from django.contrib.auth import get_user_model
from ..data.scheduled_cleanse_models import (
    ScheduledCleanse,
    ScheduledCleanseRuleGroup,
    ScheduledCleanseDisabledRule,
    ScheduledCleanseRun
)
from ..data.models import RuleGroup, Rule

User = get_user_model()


class ScheduledCleanseDisabledRuleSerializer(serializers.ModelSerializer):
    """Serializer for disabled rules within a scheduled cleanse rule group."""
    rule_name = serializers.CharField(source='rule.name', read_only=True)
    
    class Meta:
        model = ScheduledCleanseDisabledRule
        fields = ['id', 'rule', 'rule_name']


class ScheduledCleanseRuleGroupSerializer(serializers.ModelSerializer):
    """Serializer for rule groups within a scheduled cleanse configuration."""
    rule_group_name = serializers.CharField(source='rule_group.name', read_only=True)
    rule_group_description = serializers.CharField(source='rule_group.description', read_only=True)
    disabled_rules = ScheduledCleanseDisabledRuleSerializer(many=True, read_only=True)
    disabled_rule_ids = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False,
        default=list
    )
    rules_count = serializers.SerializerMethodField()
    active_rules_count = serializers.SerializerMethodField()
    
    class Meta:
        model = ScheduledCleanseRuleGroup
        fields = [
            'id', 'rule_group', 'rule_group_name', 'rule_group_description',
            'order', 'is_enabled', 'disabled_rules', 'disabled_rule_ids',
            'rules_count', 'active_rules_count'
        ]
    
    def get_rules_count(self, obj):
        """Total number of rules in the rule group."""
        return obj.rule_group.rules.filter(is_active=True).count()
    
    def get_active_rules_count(self, obj):
        """Number of active rules (not disabled) for this scheduled config."""
        total = obj.rule_group.rules.filter(is_active=True).count()
        disabled = obj.disabled_rules.count()
        return total - disabled


class RuleForScheduleSerializer(serializers.ModelSerializer):
    """Simplified rule serializer for schedule configuration."""
    class Meta:
        model = Rule
        fields = ['id', 'name', 'description', 'rule_type', 'order', 'is_active']


class RuleGroupForScheduleSerializer(serializers.ModelSerializer):
    """Rule group serializer with nested rules for schedule configuration."""
    rules = RuleForScheduleSerializer(many=True, read_only=True)
    rules_count = serializers.SerializerMethodField()
    
    class Meta:
        model = RuleGroup
        fields = ['id', 'name', 'description', 'is_active', 'is_global', 'rules', 'rules_count']
    
    def get_rules_count(self, obj):
        return obj.rules.filter(is_active=True).count()


class ScheduledCleanseSerializer(serializers.ModelSerializer):
    """Main serializer for scheduled cleanse configuration."""
    client_name = serializers.CharField(source='client.name', read_only=True)
    created_by_email = serializers.EmailField(source='created_by.email', read_only=True)
    rule_group_configs = ScheduledCleanseRuleGroupSerializer(many=True, read_only=True)
    total_rules_count = serializers.SerializerMethodField()
    active_rules_count = serializers.SerializerMethodField()
    
    class Meta:
        model = ScheduledCleanse
        fields = [
            'id', 'client', 'client_name', 'name', 'dataset_type', 'is_enabled',
            'created_by', 'created_by_email', 'created_at', 'updated_at',
            'rule_group_configs', 'total_rules_count', 'active_rules_count'
        ]
        read_only_fields = ['created_by', 'created_at', 'updated_at']
    
    def get_total_rules_count(self, obj):
        """Total number of rules across all enabled rule groups."""
        total = 0
        for config in obj.rule_group_configs.filter(is_enabled=True):
            total += config.rule_group.rules.filter(is_active=True).count()
        return total
    
    def get_active_rules_count(self, obj):
        """Number of active rules (excluding disabled ones)."""
        total = 0
        for config in obj.rule_group_configs.filter(is_enabled=True):
            rules_count = config.rule_group.rules.filter(is_active=True).count()
            disabled_count = config.disabled_rules.count()
            total += (rules_count - disabled_count)
        return total


class ScheduledCleanseCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating scheduled cleanse with nested data."""
    rule_groups = serializers.ListField(
        child=serializers.DictField(),
        write_only=True,
        required=False
    )
    
    class Meta:
        model = ScheduledCleanse
        fields = ['id', 'client', 'name', 'dataset_type', 'is_enabled', 'rule_groups']
    
    def create(self, validated_data):
        rule_groups_data = validated_data.pop('rule_groups', [])
        
        scheduled_cleanse = ScheduledCleanse.objects.create(**validated_data)
        
        self._save_rule_groups(scheduled_cleanse, rule_groups_data)
        return scheduled_cleanse
    
    def update(self, instance, validated_data):
        rule_groups_data = validated_data.pop('rule_groups', None)
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        if rule_groups_data is not None:
            # Clear existing and recreate
            instance.rule_group_configs.all().delete()
            self._save_rule_groups(instance, rule_groups_data)
        
        return instance
    
    def _save_rule_groups(self, scheduled_cleanse, rule_groups_data):
        """Save rule group configurations with disabled rules."""
        for idx, group_data in enumerate(rule_groups_data):
            rule_group_id = group_data.get('rule_group_id')
            is_enabled = group_data.get('is_enabled', True)
            disabled_rule_ids = group_data.get('disabled_rule_ids', [])
            order = group_data.get('order', idx)
            
            if not rule_group_id:
                continue
            
            try:
                rule_group = RuleGroup.objects.get(id=rule_group_id)
            except RuleGroup.DoesNotExist:
                continue
            
            config = ScheduledCleanseRuleGroup.objects.create(
                scheduled_cleanse=scheduled_cleanse,
                rule_group=rule_group,
                order=order,
                is_enabled=is_enabled
            )
            
            # Add disabled rules
            for rule_id in disabled_rule_ids:
                try:
                    rule = Rule.objects.get(id=rule_id, group=rule_group)
                    ScheduledCleanseDisabledRule.objects.create(
                        rule_group_config=config,
                        rule=rule
                    )
                except Rule.DoesNotExist:
                    continue


class ScheduledCleanseRunSerializer(serializers.ModelSerializer):
    """Serializer for scheduled cleanse run history."""
    scheduled_cleanse_name = serializers.CharField(source='scheduled_cleanse.name', read_only=True)
    client_name = serializers.CharField(source='scheduled_cleanse.client.name', read_only=True)
    
    class Meta:
        model = ScheduledCleanseRun
        fields = [
            'id', 'scheduled_cleanse', 'scheduled_cleanse_name', 'client_name',
            'status', 'trigger_type', 'trigger_details',
            'cleanse_run', 'items_processed', 'items_modified',
            'error_message', 'started_at', 'completed_at'
        ]
        read_only_fields = (
            'id', 'scheduled_cleanse', 'scheduled_cleanse_name', 'client_name',
            'status', 'trigger_type', 'trigger_details',
            'cleanse_run', 'items_processed', 'items_modified',
            'error_message', 'started_at', 'completed_at'
        )
