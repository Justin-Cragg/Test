"""
URL configuration for ingestion API endpoints.
"""
from django.urls import path

from .views import (
    IngestionRunListView,
    IngestionRunDetailView,
    IngestionRunLogsView,
    IngestionRunErrorsExportView,
    BackfillView,
    IngestionHealthView,
)

urlpatterns = [
    # Ingestion runs
    path('runs/', IngestionRunListView.as_view(), name='ingestion-run-list'),
    path('runs/<uuid:run_id>/', IngestionRunDetailView.as_view(), name='ingestion-run-detail'),
    path('runs/<uuid:run_id>/logs/', IngestionRunLogsView.as_view(), name='ingestion-run-logs'),
    path('runs/<uuid:run_id>/errors/export/', IngestionRunErrorsExportView.as_view(), name='ingestion-run-errors-export'),
    
    # Actions
    path('backfill/', BackfillView.as_view(), name='ingestion-backfill'),
    
    # Health check
    path('health/', IngestionHealthView.as_view(), name='ingestion-health'),
]
