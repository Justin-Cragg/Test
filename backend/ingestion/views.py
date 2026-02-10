"""
API views for ingestion management.

Provides endpoints for:
- Listing and filtering ingestion runs
- Viewing run details with metrics
- Exporting errors as CSV
- Triggering manual backfill
- Health check
"""
import csv
import io
from datetime import datetime, timedelta

from django.conf import settings
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import status, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination

from .models import IngestionRun
from .serializers import (
    IngestionRunSerializer,
    IngestionRunDetailSerializer,
    IngestionRunLogSerializer,
    BackfillRequestSerializer
)
from .tasks import ingest_jobs_task, ingest_concierge_task


class IsAdminUser(permissions.BasePermission):
    """Only allow staff/admin users."""
    
    def has_permission(self, request, view):
        return request.user and request.user.is_staff


class IngestionRunPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class IngestionRunListView(APIView):
    """
    List ingestion runs with filtering.
    
    GET /api/ingestion/runs/
    
    Query params:
    - status: filter by status (success, failed, partial, running, skipped)
    - source: filter by source (jobs, concierge)
    - client_id: filter by client scope
    - start_date: filter runs started after this date
    - end_date: filter runs started before this date
    """
    permission_classes = [permissions.IsAuthenticated, IsAdminUser]
    pagination_class = IngestionRunPagination
    
    def get(self, request):
        queryset = IngestionRun.objects.all()
        
        # Apply filters
        status_filter = request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        source_filter = request.query_params.get('source')
        if source_filter:
            queryset = queryset.filter(source=source_filter)
        
        client_id = request.query_params.get('client_id')
        if client_id:
            queryset = queryset.filter(client_scope_id=client_id)
        
        start_date = request.query_params.get('start_date')
        if start_date:
            try:
                start_dt = datetime.fromisoformat(start_date)
                queryset = queryset.filter(started_at__gte=start_dt)
            except ValueError:
                # Invalid date format provided by user - skip this filter
                pass
        
        end_date = request.query_params.get('end_date')
        if end_date:
            try:
                end_dt = datetime.fromisoformat(end_date)
                queryset = queryset.filter(started_at__lte=end_dt)
            except ValueError:
                # Invalid date format provided by user - skip this filter
                pass
        
        # Paginate
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(queryset, request)
        
        serializer = IngestionRunSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class IngestionRunDetailView(APIView):
    """
    Get details of a specific ingestion run.
    
    GET /api/ingestion/runs/<id>/
    """
    permission_classes = [permissions.IsAuthenticated, IsAdminUser]
    
    def get(self, request, run_id):
        try:
            run = IngestionRun.objects.get(id=run_id)
        except IngestionRun.DoesNotExist:
            return Response(
                {'error': 'Run not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = IngestionRunDetailSerializer(run)
        return Response(serializer.data)


class IngestionRunLogsView(APIView):
    """
    Get paginated logs for a specific run.
    
    GET /api/ingestion/runs/<id>/logs/
    
    Query params:
    - action: filter by action (insert, skip, update, error)
    - client_id: filter by client
    """
    permission_classes = [permissions.IsAuthenticated, IsAdminUser]
    pagination_class = IngestionRunPagination
    
    def get(self, request, run_id):
        try:
            run = IngestionRun.objects.get(id=run_id)
        except IngestionRun.DoesNotExist:
            return Response(
                {'error': 'Run not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        queryset = run.logs.select_related('client').all()
        
        action_filter = request.query_params.get('action')
        if action_filter:
            queryset = queryset.filter(action=action_filter)
        
        client_id = request.query_params.get('client_id')
        if client_id:
            queryset = queryset.filter(client_id=client_id)
        
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(queryset, request)
        
        serializer = IngestionRunLogSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class IngestionRunErrorsExportView(APIView):
    """
    Export error logs as CSV.
    
    GET /api/ingestion/runs/<id>/errors/export/
    """
    permission_classes = [permissions.IsAuthenticated, IsAdminUser]
    
    def get(self, request, run_id):
        try:
            run = IngestionRun.objects.get(id=run_id)
        except IngestionRun.DoesNotExist:
            return Response(
                {'error': 'Run not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Get all error logs with client info
        errors = run.logs.filter(action='error').select_related('client')
        
        # Create CSV
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['Client', 'Record Key', 'Reason', 'Timestamp'])
        
        for error in errors:
            writer.writerow([
                error.client.name if error.client else 'Unknown',
                error.record_key,
                error.reason,
                error.timestamp.isoformat()
            ])
        
        # Create response
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="ingestion_errors_{run_id}.csv"'
        
        return response


class BackfillView(APIView):
    """
    Trigger a manual backfill.
    
    POST /api/ingestion/backfill/
    
    Body:
    {
        "source": "jobs" | "concierge",
        "start_date": "2024-01-01",
        "end_date": "2024-01-31",
        "client_id": 123  // optional
    }
    """
    permission_classes = [permissions.IsAuthenticated, IsAdminUser]
    
    def post(self, request):
        serializer = BackfillRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        data = serializer.validated_data
        
        # Select the appropriate task
        if data['source'] == 'jobs':
            task = ingest_jobs_task
        else:
            task = ingest_concierge_task
        
        # Trigger the task
        result = task.delay(
            trigger='backfill',
            client_id=data.get('client_id'),
            start_date=data['start_date'].isoformat(),
            end_date=data['end_date'].isoformat(),
            user_id=request.user.id
        )
        
        return Response({
            'message': f"Backfill for {data['source']} started",
            'task_id': result.id
        }, status=status.HTTP_202_ACCEPTED)


class IngestionHealthView(APIView):
    """
    Health check endpoint for ingestion service.
    
    GET /api/ingestion/health/
    
    SECURITY: Restricted to authenticated users to prevent
    leaking internal operational details to unauthenticated callers.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        # Check recent runs
        recent_jobs = IngestionRun.objects.filter(
            source='jobs',
            started_at__gte=timezone.now() - timedelta(hours=24)
        ).order_by('-started_at').first()
        
        recent_concierge = IngestionRun.objects.filter(
            source='concierge',
            started_at__gte=timezone.now() - timedelta(hours=24)
        ).order_by('-started_at').first()
        
        health = {
            'status': 'healthy',
            'ingestion_enabled': getattr(settings, 'ENABLE_SNOWFLAKE_INGESTION', False),
            'recent_jobs_run': {
                'id': str(recent_jobs.id) if recent_jobs else None,
                'status': recent_jobs.status if recent_jobs else None,
                'started_at': recent_jobs.started_at.isoformat() if recent_jobs else None,
            } if recent_jobs else None,
            'recent_concierge_run': {
                'id': str(recent_concierge.id) if recent_concierge else None,
                'status': recent_concierge.status if recent_concierge else None,
                'started_at': recent_concierge.started_at.isoformat() if recent_concierge else None,
            } if recent_concierge else None,
        }
        
        # Determine overall health
        if not getattr(settings, 'ENABLE_SNOWFLAKE_INGESTION', False):
            health['status'] = 'disabled'
        elif recent_jobs and recent_jobs.status == 'failed':
            health['status'] = 'degraded'
        elif recent_concierge and recent_concierge.status == 'failed':
            health['status'] = 'degraded'
        
        return Response(health)
