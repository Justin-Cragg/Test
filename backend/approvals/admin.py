from django.contrib import admin
from .models import ApprovalPeriod, ApprovalSubmission


@admin.register(ApprovalPeriod)
class ApprovalPeriodAdmin(admin.ModelAdmin):
    list_display = ['client', 'dataset_type', 'start_date', 'end_date', 'status', 'locked_by', 'locked_at']
    list_filter = ['status', 'dataset_type', 'client']
    search_fields = ['client__name']
    readonly_fields = ['created_at', 'updated_at', 'locked_at', 'submitted_at', 'approved_at']
    date_hierarchy = 'start_date'


@admin.register(ApprovalSubmission)
class ApprovalSubmissionAdmin(admin.ModelAdmin):
    list_display = ['approval_period', 'total_items', 'cleansed_items', 'deleted_items', 'created_at']
    list_filter = ['approval_period__client', 'approval_period__status']
    search_fields = ['approval_period__client__name']
    readonly_fields = ['created_at']
