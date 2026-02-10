"""
Serializers for ingestion API endpoints.
"""
from rest_framework import serializers

from .models import IngestionRun, IngestionRunLog


class IngestionRunLogSerializer(serializers.ModelSerializer):
    """Serializer for per-record ingestion logs."""
    
    client_id = serializers.IntegerField(source='client.id', read_only=True, allow_null=True)
    client_name = serializers.CharField(source='client.name', read_only=True, allow_null=True)
    
    class Meta:
        model = IngestionRunLog
        fields = ['id', 'client_id', 'client_name', 'record_key', 'action', 'reason', 'timestamp']


class IngestionRunSerializer(serializers.ModelSerializer):
    """Serializer for ingestion runs."""
    
    client_scope_name = serializers.CharField(source='client_scope.name', read_only=True, allow_null=True)
    created_by_username = serializers.CharField(source='created_by.username', read_only=True, allow_null=True)
    duration_seconds = serializers.FloatField(read_only=True)
    
    class Meta:
        model = IngestionRun
        fields = [
            'id', 'source', 'trigger', 'status',
            'started_at', 'ended_at', 'duration_seconds',
            'watermark_start', 'watermark_end',
            'total', 'inserted', 'updated', 'skipped', 'errors_count',
            'client_scope', 'client_scope_name',
            'error_summary', 'celery_task_id',
            'created_by', 'created_by_username'
        ]
        read_only_fields = fields


class IngestionRunDetailSerializer(IngestionRunSerializer):
    """Detailed serializer with per-client stats and recent errors."""
    
    recent_errors = serializers.SerializerMethodField()
    client_stats = serializers.SerializerMethodField()
    
    class Meta(IngestionRunSerializer.Meta):
        fields = IngestionRunSerializer.Meta.fields + ['recent_errors', 'client_stats']
    
    def get_recent_errors(self, obj):
        """Get recent error logs for this run."""
        errors = obj.logs.filter(action='error').select_related('client').order_by('-timestamp')[:10]
        return IngestionRunLogSerializer(errors, many=True).data
    
    def get_client_stats(self, obj):
        """Get per-client breakdown of actions for this run."""
        from django.db.models import Count
        
        # Get counts grouped by client and action
        stats = obj.logs.values(
            'client__id', 'client__name', 'action'
        ).annotate(count=Count('id')).order_by('client__name', 'action')
        
        # Restructure into client-based format
        clients = {}
        for row in stats:
            client_id = row['client__id']
            client_name = row['client__name'] or 'Unknown'
            action = row['action']
            count = row['count']
            
            if client_name not in clients:
                clients[client_name] = {
                    'client_id': client_id,
                    'client_name': client_name,
                    'inserted': 0,
                    'skipped': 0,
                    'updated': 0,
                    'errors': 0,
                    'total': 0,
                }
            
            clients[client_name][action if action != 'error' else 'errors'] += count
            clients[client_name]['total'] += count
        
        return list(clients.values())


class ClientStatsSerializer(serializers.Serializer):
    """Serializer for per-client ingestion stats."""
    
    client_id = serializers.IntegerField(allow_null=True)
    client_name = serializers.CharField()
    inserted = serializers.IntegerField()
    skipped = serializers.IntegerField()
    updated = serializers.IntegerField()
    errors = serializers.IntegerField()
    total = serializers.IntegerField()


class BackfillRequestSerializer(serializers.Serializer):
    """Serializer for backfill request."""
    
    source = serializers.ChoiceField(choices=['jobs', 'concierge'])
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    client_id = serializers.IntegerField(required=False, allow_null=True)
    
    def validate(self, data):
        if data['start_date'] > data['end_date']:
            raise serializers.ValidationError("start_date must be before end_date")
        return data
