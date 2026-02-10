from django.http import HttpResponse
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from jobs.models import Job, ConciergeItem
from clients.models import CorporateClient
from cleanser.models import CleanseRun
from cleanser.utils import filter_items_in_date_range
from cleanser.export_service import ExportService
from celery.result import AsyncResult
from django.db.models import Count, Q
from datetime import datetime
from collections import defaultdict
from config.logging_config import get_structured_logger, log_with_context, PerformanceTimer
import logging
import os

logger = get_structured_logger(__name__)


class AnalyticsView(APIView):
    """
    Comprehensive analytics endpoint supporting:
    - All clients or specific client filtering
    - Period-based filtering
    - Both Jobs and ConciergeItems
    - Top rules applied, deletion impact, etc.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        client_id = request.query_params.get('client_id')  # 'all' or specific ID
        dataset_type = request.query_params.get('type', 'all')  # 'job', 'concierge', 'all'
        start_date_str = request.query_params.get('start_date')
        end_date_str = request.query_params.get('end_date')
        
        log_with_context(
            logger, logging.INFO, "Analytics request received",
            user_id=request.user.id,
            client_id=client_id,
            dataset_type=dataset_type,
            has_date_filter=bool(start_date_str and end_date_str)
        )
        
        # Parse dates
        start_date = None
        end_date = None
        if start_date_str:
            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
            except ValueError:
                pass
        if end_date_str:
            try:
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
            except ValueError:
                pass
        
        # Determine which clients to include
        if client_id and client_id != 'all':
            try:
                client = CorporateClient.objects.get(id=client_id)
                if not request.user.is_staff and client not in request.user.corporate_clients.all():
                    log_with_context(
                        logger, logging.WARNING, "Analytics permission denied",
                        user_id=request.user.id,
                        client_id=client_id
                    )
                    return Response({"error": "Permission denied"}, status=status.HTTP_403_FORBIDDEN)
                clients = [client]
            except CorporateClient.DoesNotExist:
                log_with_context(
                    logger, logging.ERROR, "Client not found for analytics",
                    user_id=request.user.id,
                    client_id=client_id
                )
                return Response({"error": "Client not found"}, status=status.HTTP_404_NOT_FOUND)
        else:
            # All clients (filtered by user access)
            if request.user.is_staff:
                clients = list(CorporateClient.objects.all())
            else:
                clients = list(request.user.corporate_clients.all())
        
        # Initialize aggregations
        stats = {
            'summary': {
                'total_items': 0,
                'cleansed_items': 0,
                'deleted_items': 0,
                'total_rules_applied': 0,
                'items_with_changes': 0,
            },
            'by_type': {
                'jobs': {'total': 0, 'cleansed': 0, 'deleted': 0},
                'concierge': {'total': 0, 'cleansed': 0, 'deleted': 0}
            },
            'by_client': {},
            'action_types': defaultdict(int),
            'top_rules': defaultdict(lambda: {'count': 0, 'action_types': defaultdict(int)}),
            'deletion_rules': [],  # Rules causing deletions (revenue impact)
            'cleanse_runs': [],
            'period': {
                'start_date': start_date_str,
                'end_date': end_date_str
            }
        }
        
        # Process each client
        for client in clients:
            client_stats = {
                'name': client.name,
                'jobs': {'total': 0, 'cleansed': 0, 'deleted': 0},
                'concierge': {'total': 0, 'cleansed': 0, 'deleted': 0}
            }
            
            # Process Jobs if requested
            if dataset_type in ['job', 'all']:
                jobs = Job.objects.filter(client=client)
                if start_date and end_date:
                    jobs = filter_items_in_date_range(jobs, 'job', start_date, end_date)
                else:
                    jobs = list(jobs)
                
                client_stats['jobs']['total'] = len(jobs)
                client_stats['jobs']['cleansed'] = sum(1 for j in jobs if j.is_cleansed)
                client_stats['jobs']['deleted'] = sum(1 for j in jobs if j.is_deleted)
                
                stats['by_type']['jobs']['total'] += client_stats['jobs']['total']
                stats['by_type']['jobs']['cleansed'] += client_stats['jobs']['cleansed']
                stats['by_type']['jobs']['deleted'] += client_stats['jobs']['deleted']
                
                # Analyze cleansing logs
                for job in jobs:
                    if job.is_cleansed and job.cleansing_log:
                        stats['summary']['items_with_changes'] += 1
                        for log in job.cleansing_log:
                            self._process_log_entry(log, stats)
            
            # Process ConciergeItems if requested
            if dataset_type in ['concierge', 'all']:
                items = ConciergeItem.objects.filter(client=client)
                if start_date and end_date:
                    items = filter_items_in_date_range(items, 'concierge', start_date, end_date)
                else:
                    items = list(items)
                
                client_stats['concierge']['total'] = len(items)
                client_stats['concierge']['cleansed'] = sum(1 for i in items if i.is_cleansed)
                client_stats['concierge']['deleted'] = sum(1 for i in items if i.is_deleted)
                
                stats['by_type']['concierge']['total'] += client_stats['concierge']['total']
                stats['by_type']['concierge']['cleansed'] += client_stats['concierge']['cleansed']
                stats['by_type']['concierge']['deleted'] += client_stats['concierge']['deleted']
                
                # Analyze cleansing logs
                for item in items:
                    if item.is_cleansed and item.cleansing_log:
                        stats['summary']['items_with_changes'] += 1
                        for log in item.cleansing_log:
                            self._process_log_entry(log, stats)
            
            stats['by_client'][str(client.id)] = client_stats
        
        # Calculate summary totals
        stats['summary']['total_items'] = (
            stats['by_type']['jobs']['total'] + 
            stats['by_type']['concierge']['total']
        )
        stats['summary']['cleansed_items'] = (
            stats['by_type']['jobs']['cleansed'] + 
            stats['by_type']['concierge']['cleansed']
        )
        stats['summary']['deleted_items'] = (
            stats['by_type']['jobs']['deleted'] + 
            stats['by_type']['concierge']['deleted']
        )
        
        # Convert defaultdicts and sort top rules
        stats['action_types'] = dict(stats['action_types'])
        
        # Process top_rules into sorted list
        top_rules_list = []
        deletion_rules_list = []
        for rule_name, rule_data in stats['top_rules'].items():
            rule_info = {
                'rule_name': rule_name,
                'count': rule_data['count'],
                'action_types': dict(rule_data['action_types'])
            }
            top_rules_list.append(rule_info)
            
            # Track deletion rules specifically
            if rule_data['action_types'].get('delete', 0) > 0:
                deletion_rules_list.append({
                    'rule_name': rule_name,
                    'deletion_count': rule_data['action_types']['delete'],
                    'total_applications': rule_data['count']
                })
        
        # Sort by count descending
        top_rules_list.sort(key=lambda x: x['count'], reverse=True)
        deletion_rules_list.sort(key=lambda x: x['deletion_count'], reverse=True)
        
        stats['top_rules'] = top_rules_list[:20]  # Top 20 rules
        stats['deletion_rules'] = deletion_rules_list[:10]  # Top 10 deletion rules
        
        # Get recent cleanse runs
        runs_query = CleanseRun.objects.filter(
            client__in=clients,
            status='completed'
        ).order_by('-created_at')[:10]
        
        stats['cleanse_runs'] = [
            {
                'id': run.id,
                'client': run.client.name,
                'dataset_type': run.dataset_type,
                'mode': run.mode,
                'start_date': run.start_date.isoformat(),
                'end_date': run.end_date.isoformat(),
                'is_committed': run.is_committed,
                'stats': run.stats,
                'created_at': run.created_at.isoformat()
            }
            for run in runs_query
        ]
        
        return Response(stats)
    
    def _process_log_entry(self, log, stats):
        """Process a single cleansing log entry for analytics."""
        action_type = log.get('action_type', 'unknown').lower()
        rule_name = log.get('rule_name', 'Unknown')
        
        stats['action_types'][action_type] += 1
        stats['summary']['total_rules_applied'] += 1
        stats['top_rules'][rule_name]['count'] += 1
        stats['top_rules'][rule_name]['action_types'][action_type] += 1


from django.http import HttpResponse
from celery.result import AsyncResult
from cleanser.tasks import export_data_task
from cleanser.export_service import ExportService


class ExportAnalyticsView(APIView):
    """
    Export analytics data as a zip file.
    Supports background processing for large exports.
    
    GET /api/analytics/export/?client_id=all&type=all&start_date=...&end_date=...
    POST /api/analytics/export/ - Trigger background export task
    GET /api/analytics/export/status/<task_id>/ - Check task status
    GET /api/analytics/export/download/<task_id>/ - Download completed export
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """
        Synchronous export for small datasets (single client).
        For larger exports, use POST to trigger background task.
        """
        client_id = request.query_params.get('client_id')
        dataset_type = request.query_params.get('type', 'all')
        start_date_str = request.query_params.get('start_date')
        end_date_str = request.query_params.get('end_date')
        
        # Determine client IDs
        if not client_id or client_id == 'all':
            # For 'all', require using background task
            return Response({
                "error": "For exporting all clients, please use POST to trigger a background export task",
                "hint": "POST to this endpoint with the same parameters"
            }, status=400)
        
        try:
            client = CorporateClient.objects.get(id=client_id)
            if not request.user.is_staff and client not in request.user.corporate_clients.all():
                return Response({"error": "Permission denied"}, status=status.HTTP_403_FORBIDDEN)
            client_ids = [int(client_id)]
        except CorporateClient.DoesNotExist:
            return Response({"error": "Client not found"}, status=status.HTTP_404_NOT_FOUND)
        
        # Parse dates
        start_date = None
        end_date = None
        if start_date_str:
            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
            except ValueError:
                return Response({"error": "Invalid start_date format"}, status=400)
        if end_date_str:
            try:
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
            except ValueError:
                return Response({"error": "Invalid end_date format"}, status=400)
        
        try:
            export_service = ExportService()
            result = export_service.generate_export(
                client_ids=client_ids,
                dataset_type=dataset_type,
                start_date=start_date,
                end_date=end_date,
                include_original=True,
                include_summary=True
            )
            
            with open(result['filepath'], 'rb') as zip_file:
                response = HttpResponse(
                    zip_file.read(),
                    content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                )
                # SECURITY: Sanitize filename to prevent Content-Disposition header injection
                from config.security_utils import sanitize_filename
                safe_filename = sanitize_filename(result.get('filename', 'export.xlsx'))
                response['Content-Disposition'] = f'attachment; filename="{safe_filename}"'
                return response
        except Exception as e:
            logger.error("Error generating export", exc_info=True)
            return Response({"error": "An error occurred generating the export"}, status=500)
    
    def post(self, request):
        """
        Trigger background export task for large exports.
        Returns task_id for status polling.
        """
        client_id = request.data.get('client_id', 'all')
        dataset_type = request.data.get('type', 'all')
        start_date_str = request.data.get('start_date')
        end_date_str = request.data.get('end_date')
        
        # Determine client IDs
        if client_id == 'all':
            if request.user.is_staff:
                client_ids = list(CorporateClient.objects.values_list('id', flat=True))
            else:
                client_ids = list(request.user.corporate_clients.values_list('id', flat=True))
        else:
            try:
                client = CorporateClient.objects.get(id=client_id)
                if not request.user.is_staff and client not in request.user.corporate_clients.all():
                    return Response({"error": "Permission denied"}, status=status.HTTP_403_FORBIDDEN)
                client_ids = [int(client_id)]
            except CorporateClient.DoesNotExist:
                return Response({"error": "Client not found"}, status=status.HTTP_404_NOT_FOUND)
        
        if not client_ids:
            return Response({"error": "No clients available for export"}, status=400)
        
        # Trigger background task
        task = export_data_task.delay(
            client_ids=client_ids,
            dataset_type=dataset_type,
            start_date=start_date_str,
            end_date=end_date_str,
            include_original=True,
            include_summary=True,
            user_id=request.user.id
        )
        
        return Response({
            "task_id": task.id,
            "status": "pending",
            "message": f"Export task started for {len(client_ids)} client(s)"
        })


class ExportTaskStatusView(APIView):
    """
    Check the status of an export task.
    SECURITY: Sanitize result to avoid leaking internal error details.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, task_id):
        task_result = AsyncResult(task_id)
        
        if task_result.ready():
            # Check if task failed (result will be an exception object, not a dict)
            if task_result.state == 'FAILURE':
                return Response({
                    "task_id": task_id,
                    "status": "failed",
                    "error": "Export failed"
                })
            
            result = task_result.result
            if isinstance(result, dict):
                return Response({
                    "task_id": task_id,
                    "status": result.get('status', 'completed'),
                    "filename": result.get('filename'),
                    "error": "Export failed" if result.get('error') else None
                })
            else:
                # Task completed but returned non-dict result (shouldn't happen normally)
                return Response({
                    "task_id": task_id,
                    "status": "completed",
                })
        else:
            return Response({
                "task_id": task_id,
                "status": task_result.state.lower()
            })


class ExportDownloadView(APIView):
    """
    Download a completed export by task_id.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, task_id):
        task_result = AsyncResult(task_id)
        
        if not task_result.ready():
            return Response({
                "error": "Export not yet complete",
                "status": task_result.state.lower()
            }, status=400)
        
        result = task_result.result
        if not isinstance(result, dict) or result.get('status') == 'failed':
            return Response({
                "error": result.get('error', 'Export failed') if isinstance(result, dict) else 'Export failed'
            }, status=400)
        
        zip_path = result.get('zip_path')
        filename = result.get('filename')
        
        if not zip_path or not os.path.exists(zip_path):
            return Response({"error": "Export file not found"}, status=404)
        
        with open(zip_path, 'rb') as zip_file:
            response = HttpResponse(
                zip_file.read(),
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            # SECURITY: Sanitize filename to prevent Content-Disposition header injection
            from config.security_utils import sanitize_filename
            safe_filename = sanitize_filename(filename or 'export.xlsx')
            response['Content-Disposition'] = f'attachment; filename="{safe_filename}"'
            return response


import os

