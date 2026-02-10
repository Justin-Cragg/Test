from django.urls import path
from .views import AnalyticsView, ExportAnalyticsView, ExportTaskStatusView, ExportDownloadView

urlpatterns = [
    path('', AnalyticsView.as_view(), name='analytics'),
    
    # Export endpoints
    path('export/', ExportAnalyticsView.as_view(), name='analytics-export'),
    path('export/status/<str:task_id>/', ExportTaskStatusView.as_view(), name='analytics-export-status'),
    path('export/download/<str:task_id>/', ExportDownloadView.as_view(), name='analytics-export-download'),
]
