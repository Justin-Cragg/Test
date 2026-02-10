from django.contrib import admin
from .models import Job, ConciergeItem

@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = (
        'id', 
        'job_id', 
        'client', 
        'job_status', 
        'is_cleansed', 
        'created_at'
    )
    list_filter = ('client', 'job_status', 'is_cleansed', 'is_deleted')
    search_fields = ('job_id', 'member_name', 'member_email')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('-created_at',)
    list_per_page = 50

@admin.register(ConciergeItem)
class ConciergeItemAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'summary_id',
        'concierge_item_id',
        'task_id',
        'client',
        'concierge_item_status_name',
        'is_cleansed',
        'created_at'
    )
    list_filter = ('client', 'concierge_item_status_name', 'is_cleansed', 'is_deleted')
    search_fields = ('summary_id', 'concierge_item_id', 'task_id', 'concierge_item_subject')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('-created_at',)
    list_per_page = 50
