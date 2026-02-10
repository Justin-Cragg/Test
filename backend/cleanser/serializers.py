from rest_framework import serializers
from jobs.models import Job, ConciergeItem
from .models import CleanseRun


class ReviewJobSerializer(serializers.ModelSerializer):
    class Meta:
        model = Job
        fields = [
            'id', 'job_id', 'member_scheme_name', 'job_subject', 
            'cleansed_data', 'cleansing_log', 'is_cleansed', 'is_approved',
            'job_brief_date', 'raw_data', 'cleanse_run'
        ]


class ReviewConciergeItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConciergeItem
        fields = [
            'id', 'summary_id', 'concierge_item_id', 'task_id', 
            'scheme_name', 'task_subject', 
            'cleansed_data', 'cleansing_log', 'is_cleansed', 'is_approved',
            'concierge_item_created_time_est', 'raw_data', 'cleanse_run'
        ]


class CleanseRunSerializer(serializers.ModelSerializer):
    """Serializer for CleanseRun model."""
    client_name = serializers.CharField(source='client.name', read_only=True)
    committed_by_name = serializers.CharField(
        source='committed_by.username', 
        read_only=True, 
        allow_null=True
    )
    created_by_name = serializers.CharField(
        source='created_by.username', 
        read_only=True, 
        allow_null=True
    )
    
    class Meta:
        model = CleanseRun
        fields = [
            'id', 'client', 'client_name', 'dataset_type', 
            'start_date', 'end_date', 'mode', 'status', 'task_id',
            'rule_groups_applied', 'schemes_applied', 'stats',
            'is_committed', 'committed_by', 'committed_by_name', 'committed_at',
            'created_by', 'created_by_name', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'task_id', 'stats', 'status',
            'is_committed', 'committed_by', 'committed_at',
            'created_by', 'created_at', 'updated_at'
        ]


class CleanseRunListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing cleanse runs."""
    client_name = serializers.CharField(source='client.name', read_only=True)
    
    class Meta:
        model = CleanseRun
        fields = [
            'id', 'client', 'client_name', 'dataset_type',
            'start_date', 'end_date', 'mode', 'status', 'stats',
            'schemes_applied', 'is_committed', 'committed_at', 'created_at'
        ]


class PreviewStatsSerializer(serializers.Serializer):
    """Serializer for cleansing preview statistics."""
    total_items = serializers.IntegerField()
    items_in_range = serializers.IntegerField()
    available_for_cleansing = serializers.IntegerField()
    previously_cleansed = serializers.IntegerField()
    in_committed_runs = serializers.IntegerField()
    committed_runs = CleanseRunListSerializer(many=True)
    uncommitted_runs = CleanseRunListSerializer(many=True)
    date_range_info = serializers.DictField()


class TriggerCleansingSerializer(serializers.Serializer):
    """Serializer for validating cleansing trigger requests."""
    client_id = serializers.IntegerField(required=True)
    rule_group_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=True,
        min_length=1
    )
    disabled_rule_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        default=list
    )
    scheme_ids = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        default=list,
        help_text="Optional list of scheme IDs to filter items. If empty, all schemes are included."
    )
    start_date = serializers.DateField(required=True)
    end_date = serializers.DateField(required=True)
    mode = serializers.ChoiceField(
        choices=['replace', 'continue'],
        default='replace'
    )
    type = serializers.ChoiceField(
        choices=['job', 'concierge'],
        default='job'
    )
    
    def validate(self, data):
        if data['start_date'] > data['end_date']:
            raise serializers.ValidationError(
                "start_date must be before or equal to end_date"
            )
        return data
