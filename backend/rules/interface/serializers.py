from rest_framework import serializers
from django.contrib.auth import get_user_model
from ..data.models import Rule, RuleGroup
from ..data.sharing_models import RuleGroupShareInvite, GlobalRuleRequest

User = get_user_model()


class RuleSerializer(serializers.ModelSerializer):
    description = serializers.CharField(required=True, allow_blank=False)
    
    class Meta:
        model = Rule
        fields = [
            'id', 'client', 'group', 'name', 'description', 'rule_type',
            'conditions', 'ai_prompt', 'action', 'order', 'is_active',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class UserEmailSerializer(serializers.ModelSerializer):
    """Minimal serializer for user info in sharing contexts"""
    class Meta:
        model = User
        fields = ['id', 'email', 'username']


class RuleGroupSerializer(serializers.ModelSerializer):
    created_by_email = serializers.EmailField(source='created_by.email', read_only=True)
    client_name = serializers.CharField(source='client.name', read_only=True)
    description = serializers.CharField(required=True, allow_blank=False)
    
    class Meta:
        model = RuleGroup
        fields = '__all__'
        read_only_fields = ['created_by']


class RuleGroupDetailSerializer(serializers.ModelSerializer):
    """Serializer for rule group with nested rules"""
    rules = RuleSerializer(many=True, read_only=True)
    created_by_email = serializers.EmailField(source='created_by.email', read_only=True)
    
    class Meta:
        model = RuleGroup
        fields = '__all__'


class RuleGroupShareInviteSerializer(serializers.ModelSerializer):
    """Serializer for share invites - targets clients instead of users"""
    from_user_email = serializers.EmailField(source='from_user.email', read_only=True)
    rule_group_name = serializers.CharField(source='rule_group.name', read_only=True)
    rule_group_client_name = serializers.CharField(source='rule_group.client.name', read_only=True)
    to_client_name = serializers.CharField(source='to_client.name', read_only=True)
    accepted_by_email = serializers.EmailField(source='accepted_by.email', read_only=True, allow_null=True)
    
    class Meta:
        model = RuleGroupShareInvite
        fields = ['id', 'rule_group', 'rule_group_name', 'rule_group_client_name',
                  'from_user', 'from_user_email', 'to_client', 'to_client_name',
                  'accepted_by', 'accepted_by_email', 'cloned_rule_group',
                  'status', 'created_at', 'updated_at']
        read_only_fields = ['from_user', 'accepted_by', 'cloned_rule_group', 'status', 'created_at', 'updated_at']


class GlobalRuleRequestSerializer(serializers.ModelSerializer):
    """Serializer for global rule requests"""
    requested_by_email = serializers.EmailField(source='requested_by.email', read_only=True)
    reviewed_by_email = serializers.EmailField(source='reviewed_by.email', read_only=True, allow_null=True)
    rule_group_name = serializers.CharField(source='rule_group.name', read_only=True)
    rule_group_client = serializers.CharField(source='rule_group.client.name', read_only=True)
    
    class Meta:
        model = GlobalRuleRequest
        fields = ['id', 'rule_group', 'rule_group_name', 'rule_group_client',
                  'requested_by', 'requested_by_email', 'status', 'reviewed_by', 
                  'reviewed_by_email', 'reviewed_at', 'request_notes', 'review_notes', 'created_at']
        read_only_fields = ['requested_by', 'status', 'reviewed_by', 'reviewed_at', 'created_at']

