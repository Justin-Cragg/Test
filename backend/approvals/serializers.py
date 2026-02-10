"""
Serializers for the Approvals module.
"""
from rest_framework import serializers
from .models import ApprovalPeriod, ApprovalSubmission
from clients.models import CorporateClient


class ApprovalPeriodSerializer(serializers.ModelSerializer):
    """Serializer for ApprovalPeriod model."""
    client_name = serializers.CharField(source='client.name', read_only=True)
    locked_by_name = serializers.SerializerMethodField()
    submitted_by_name = serializers.SerializerMethodField()
    approved_by_name = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()
    period_display = serializers.SerializerMethodField()
    
    class Meta:
        model = ApprovalPeriod
        fields = [
            'id', 'client', 'client_name', 'dataset_type',
            'start_date', 'end_date', 'period_display', 'status',
            'locked_by', 'locked_by_name', 'locked_at', 'lock_reason',
            'submitted_by', 'submitted_by_name', 'submitted_at', 'submission_notes',
            'approved_by', 'approved_by_name', 'approved_at', 'approval_notes',
            'created_by', 'created_by_name', 'created_at', 'updated_at',
            'is_locked', 'can_be_modified'
        ]
        read_only_fields = [
            'locked_by', 'locked_at', 'submitted_by', 'submitted_at',
            'approved_by', 'approved_at', 'created_by', 'created_at', 'updated_at'
        ]
    
    def get_locked_by_name(self, obj):
        return obj.locked_by.username if obj.locked_by else None
    
    def get_submitted_by_name(self, obj):
        return obj.submitted_by.username if obj.submitted_by else None
    
    def get_approved_by_name(self, obj):
        return obj.approved_by.username if obj.approved_by else None
    
    def get_created_by_name(self, obj):
        return obj.created_by.username if obj.created_by else None
    
    def get_period_display(self, obj):
        return f"{obj.start_date.strftime('%d/%m/%Y')} - {obj.end_date.strftime('%d/%m/%Y')}"


class ApprovalPeriodCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating ApprovalPeriod."""
    
    class Meta:
        model = ApprovalPeriod
        fields = ['client', 'dataset_type', 'start_date', 'end_date', 'lock_reason']
    
    def validate(self, data):
        if data['start_date'] > data['end_date']:
            raise serializers.ValidationError("Start date must be before or equal to end date")
        return data


class ApprovalSubmissionSerializer(serializers.ModelSerializer):
    """Serializer for ApprovalSubmission model."""
    approval_period_display = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()
    
    class Meta:
        model = ApprovalSubmission
        fields = [
            'id', 'approval_period', 'approval_period_display',
            'total_items', 'cleansed_items', 'deleted_items',
            'committed_items', 'uncommitted_items',
            'stats_by_rule_type', 'stats_by_action',
            'notes',
            'created_by', 'created_by_name', 'created_at'
        ]
        # SECURITY: export_file_path excluded to avoid leaking server filesystem paths
        read_only_fields = ['created_by', 'created_at']
    
    def get_approval_period_display(self, obj):
        return str(obj.approval_period)
    
    def get_created_by_name(self, obj):
        return obj.created_by.username if obj.created_by else None


class ApprovalDashboardSerializer(serializers.Serializer):
    """
    Serializer for the approval dashboard summary.
    Provides an overview of the approval status for a client/period.
    """
    client_id = serializers.IntegerField()
    client_name = serializers.CharField()
    dataset_type = serializers.CharField()
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    
    # Item counts
    total_items = serializers.IntegerField()
    cleansed_items = serializers.IntegerField()
    uncleansed_items = serializers.IntegerField()
    deleted_items = serializers.IntegerField()
    committed_items = serializers.IntegerField()
    uncommitted_items = serializers.IntegerField()
    
    # Period status
    approval_period = ApprovalPeriodSerializer(allow_null=True)
    
    # Breakdown by rule type
    items_by_rule_type = serializers.DictField()
    
    # Breakdown by action type
    items_by_action = serializers.DictField()
    
    # Warnings/issues
    warnings = serializers.ListField(child=serializers.CharField())


class LockPeriodSerializer(serializers.Serializer):
    """Serializer for locking a period."""
    client_id = serializers.IntegerField()
    dataset_type = serializers.ChoiceField(choices=['job', 'concierge', 'all'])
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    lock_reason = serializers.CharField(required=False, allow_blank=True, default='')
    
    def validate(self, data):
        if data['start_date'] > data['end_date']:
            raise serializers.ValidationError("Start date must be before or equal to end date")
        return data


class UnlockPeriodSerializer(serializers.Serializer):
    """Serializer for unlocking a period."""
    period_id = serializers.IntegerField()
    unlock_reason = serializers.CharField(required=False, allow_blank=True, default='')


class SubmitPeriodSerializer(serializers.Serializer):
    """Serializer for submitting a period for client review."""
    period_id = serializers.IntegerField()
    submission_notes = serializers.CharField(required=False, allow_blank=True, default='')
    generate_export = serializers.BooleanField(default=True)


class ApprovePeriodSerializer(serializers.Serializer):
    """Serializer for final approval of a period."""
    period_id = serializers.IntegerField()
    approval_notes = serializers.CharField(required=False, allow_blank=True, default='')


class BatchLockPeriodsSerializer(serializers.Serializer):
    """Serializer for locking multiple periods at once."""
    periods = serializers.ListField(
        child=serializers.DictField(),
        min_length=1,
        help_text="List of periods to lock. Each item should have: client_id, dataset_type, start_date, end_date"
    )
    lock_reason = serializers.CharField(required=False, allow_blank=True, default='')
    
    def validate_periods(self, periods):
        for i, period in enumerate(periods):
            required_fields = ['client_id', 'dataset_type', 'start_date', 'end_date']
            for field in required_fields:
                if field not in period:
                    raise serializers.ValidationError(f"Period {i+1} missing required field: {field}")
        return periods


class BatchApprovePeriodsSerializer(serializers.Serializer):
    """Serializer for approving multiple periods at once."""
    period_ids = serializers.ListField(
        child=serializers.IntegerField(),
        min_length=1
    )
    approval_notes = serializers.CharField(required=False, allow_blank=True, default='')
