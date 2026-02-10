from django.contrib import admin
from .models import IngestionRun, IngestionRunLog, IngestionWatermark


@admin.register(IngestionRun)
class IngestionRunAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'source', 'trigger', 'status', 'started_at', 'ended_at',
        'total', 'inserted', 'skipped', 'errors_count', 'client_scope'
    ]
    list_filter = ['source', 'trigger', 'status', 'started_at']
    search_fields = ['id', 'celery_task_id']
    readonly_fields = [
        'id', 'started_at', 'ended_at', 'total', 'inserted', 'updated',
        'skipped', 'errors_count', 'error_summary', 'celery_task_id'
    ]
    date_hierarchy = 'started_at'


@admin.register(IngestionRunLog)
class IngestionRunLogAdmin(admin.ModelAdmin):
    list_display = ['run', 'record_key', 'action', 'timestamp']
    list_filter = ['action', 'timestamp']
    search_fields = ['record_key', 'reason']
    readonly_fields = ['run', 'record_key', 'action', 'reason', 'timestamp', 'raw_data']
    raw_id_fields = ['run']


@admin.register(IngestionWatermark)
class IngestionWatermarkAdmin(admin.ModelAdmin):
    list_display = ['source', 'last_watermark', 'last_run', 'updated_at']
    readonly_fields = ['last_run', 'updated_at']
