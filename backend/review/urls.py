"""
URL configuration for the Review & Approve module.
"""
from django.urls import path
from .views import (
    ReviewRunsView, ReviewItemsView, BulkActionsView,
    SingleItemView, ApproveItemsView, FieldsListView, RuleDetailView,
    ExportReviewDataView, ReviewSummaryView
)

urlpatterns = [
    # Get available cleanse runs for selection
    path('runs/', ReviewRunsView.as_view(), name='review-runs'),
    
    # Get summary statistics for review
    path('summary/', ReviewSummaryView.as_view(), name='review-summary'),
    
    # Get items for review with filtering
    path('items/', ReviewItemsView.as_view(), name='review-items'),
    
    # Get available fields for update/split dialogs
    path('fields/', FieldsListView.as_view(), name='review-fields'),
    
    # Bulk actions (remove, delete, highlight, update, split, restore)
    path('bulk-action/', BulkActionsView.as_view(), name='review-bulk-action'),
    
    # Single item operations
    path('items/<int:item_id>/', SingleItemView.as_view(), name='review-single-item'),
    
    # Approve items
    path('approve/', ApproveItemsView.as_view(), name='review-approve'),
    
    # Get rule details
    path('rules/<int:rule_id>/', RuleDetailView.as_view(), name='review-rule-detail'),
    
    # Export review data
    path('export/', ExportReviewDataView.as_view(), name='review-export'),
]
