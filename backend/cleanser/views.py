from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions, viewsets
from rest_framework.decorators import action
from django.http import HttpResponse
from django.utils import timezone
from datetime import datetime
from clients.models import CorporateClient
from .services import CleanserService
from .export_service import ExportService
from .models import CleanseRun
from django.conf import settings
import zipfile
import os
import logging
from jobs.models import Job, ConciergeItem
from .serializers import (
    ReviewJobSerializer, ReviewConciergeItemSerializer,
    CleanseRunSerializer, CleanseRunListSerializer, 
    PreviewStatsSerializer, TriggerCleansingSerializer
)
from .utils import (
    parse_item_date, filter_items_in_date_range, 
    get_date_range_stats, check_committed_overlap,
    get_items_excluding_committed, recompute_item_state_after_run_deletion,
    get_item_date_field
)
from config.security_utils import sanitize_filename, validate_file_path, sanitize_client_id
from config.logging_config import get_structured_logger, PerformanceTimer, log_with_context

logger = get_structured_logger(__name__)


class CleanseView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        client_id = request.data.get('client_id')
        rule_ids = request.data.get('rule_ids') # Optional list of IDs
        
        if not client_id:
            log_with_context(
                logger, logging.WARNING, "Missing client_id in cleanse request",
                user_id=request.user.id
            )
            return Response({"error": "Missing client_id"}, status=status.HTTP_400_BAD_REQUEST)
            
        try:
            with PerformanceTimer(logger, "cleanse_operation", client_id=client_id, user_id=request.user.id):
                client = CorporateClient.objects.get(id=client_id)
                if not request.user.is_staff and client not in request.user.corporate_clients.all():
                    log_with_context(
                        logger, logging.WARNING, "Permission denied for cleanse request",
                        user_id=request.user.id,
                        client_id=client_id
                    )
                    return Response({"error": "Permission denied"}, status=status.HTTP_403_FORBIDDEN)
                    
                service = CleanserService()
                results = service.run_cleansing(client, rule_ids)
                
                log_with_context(
                    logger, logging.INFO, "Cleansing completed successfully",
                    client_id=client_id,
                    user_id=request.user.id,
                    rule_count=len(rule_ids) if rule_ids else 0
                )
                return Response(results, status=status.HTTP_200_OK)
        except CorporateClient.DoesNotExist:
            log_with_context(
                logger, logging.ERROR, "Client not found",
                client_id=client_id,
                user_id=request.user.id
            )
            return Response({"error": "Client not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            # Log the full error for debugging but return generic message to user
            log_with_context(
                logger, logging.ERROR, "Error in CleanseView",
                exc_info=True,
                error_type=type(e).__name__,
                error_message=str(e),
                client_id=client_id,
                user_id=request.user.id
            )
            
            # Return generic error message in production to prevent information disclosure
            if settings.DEBUG:
                return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            else:
                return Response({"error": "An error occurred processing your request"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class DownloadView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, client_id):
        try:
            client = CorporateClient.objects.get(id=client_id)
            if not request.user.is_staff and client not in request.user.corporate_clients.all():
                return Response({"error": "Permission denied"}, status=status.HTTP_403_FORBIDDEN)
            
            # Check for optional parameters
            run_id = request.query_params.get('run_id')
            dataset_type = request.query_params.get('type')
            start_date = request.query_params.get('start_date')
            end_date = request.query_params.get('end_date')
            
            # Parse dates if provided
            parsed_start_date = None
            parsed_end_date = None
            if start_date and end_date:
                try:
                    parsed_start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
                    parsed_end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
                except ValueError:
                    return Response({"error": "Invalid date format. Use YYYY-MM-DD"}, status=status.HTTP_400_BAD_REQUEST)
            
            export_service = ExportService()
            
            run_ids = [int(run_id)] if run_id else None
            # Default to jobs if not specified (lowercase to match ExportService expectations)
            target_dataset_type = (dataset_type or 'job').lower()
            
            # Use ExportService to generate multi-tab Excel
            result = export_service.generate_export(
                client_ids=[client.id],
                dataset_type=target_dataset_type,
                start_date=parsed_start_date,
                end_date=parsed_end_date,
                run_ids=run_ids
            )
            
            file_path = result.get('filepath')
            if not file_path or not os.path.exists(file_path):
                 return Response(
                    {'error': 'Failed to generate export file'}, 
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

            run_suffix = f"_run{run_id}" if run_id else ""
            date_suffix = f"_{start_date}_to_{end_date}" if start_date and end_date and not run_id else ""
             
            safe_client_id = sanitize_client_id(client_id)
            filename = f"cleansing_report_{safe_client_id}{run_suffix}{date_suffix}.xlsx"
            safe_filename = sanitize_filename(filename)

            try:
                with open(file_path, 'rb') as f:
                    file_data = f.read()

                response = HttpResponse(
                    file_data, 
                    content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                )
                response['Content-Disposition'] = f'attachment; filename="{safe_filename}"'
                return response
            except Exception as e:
                raise
            
        except CorporateClient.DoesNotExist:
            return Response({"error": "Client not found"}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as e:
            # Handle validation errors (e.g., invalid paths)
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"Validation error in DownloadView: {str(e)}")
            return Response({"error": "Invalid request parameters"}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Error in DownloadView: {str(e)}", exc_info=True)
            
            if settings.DEBUG:
                return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            else:
                return Response({"error": "An error occurred processing your request"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

from .tasks import cleanse_dataset_task
from celery.result import AsyncResult
from rest_framework.decorators import api_view, permission_classes
from rules.models import RuleGroup
from django_ratelimit.decorators import ratelimit


@ratelimit(key='user', rate='30/h', method='POST')
@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def trigger_cleansing(request):
    """
    Trigger a cleansing task with date range and mode support.
    Rate limited to 30 cleansing operations per hour per user.
    """
    serializer = TriggerCleansingSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    data = serializer.validated_data
    client_id = data['client_id']
    # Authorize access to the requested client
    try:
        client = CorporateClient.objects.get(id=client_id)
    except CorporateClient.DoesNotExist:
        return Response({"error": "Client not found"}, status=status.HTTP_404_NOT_FOUND)

    if not request.user.is_staff and client not in request.user.corporate_clients.all():
        return Response({"error": "Permission denied"}, status=status.HTTP_403_FORBIDDEN)
    rule_group_ids = data['rule_group_ids']
    disabled_rule_ids = data.get('disabled_rule_ids', [])
    scheme_ids = data.get('scheme_ids', [])
    start_date = data['start_date']
    end_date = data['end_date']
    mode = data['mode']
    dataset_type = data['type']
    
    # Check if period is locked - prevent cleansing of locked periods
    from approvals.utils import check_period_locked
    is_locked, locked_period = check_period_locked(client_id, dataset_type, start_date, end_date)
    if is_locked:
        return Response({
            "error": f"Cannot cleanse: this period is {locked_period.status}. Unlock the period first to make changes.",
            "locked_period": {
                "id": locked_period.id,
                "status": locked_period.status,
                "start_date": str(locked_period.start_date),
                "end_date": str(locked_period.end_date)
            }
        }, status=status.HTTP_403_FORBIDDEN)
    
    # Check for committed overlap
    has_overlap, committed_runs = check_committed_overlap(
        client_id, dataset_type, start_date, end_date
    )
    
    if has_overlap and mode == 'replace':
        # In replace mode, we can still proceed but skip committed items
        # Just warn the user via the response
        pass
    
    # In replace mode, delete previous uncommitted overlapping runs for the exact same period
    deleted_runs_count = 0
    if mode == 'replace':
        # Find uncommitted runs that overlap with the new run's period
        overlapping_uncommitted = CleanseRun.objects.filter(
            client_id=client_id,
            dataset_type=dataset_type,
            is_committed=False,
            start_date__lte=end_date,
            end_date__gte=start_date
        )
        
        # Delete overlapping uncommitted runs and restore their items
        for old_run in overlapping_uncommitted:
            # Reset items that were cleansed by this run, but EXCLUDE approved/committed items
            if dataset_type == 'concierge':
                items_to_reset = ConciergeItem.objects.filter(cleanse_run=old_run, is_approved=False)
            else:
                items_to_reset = Job.objects.filter(cleanse_run=old_run, is_approved=False)
            
            # Reset items to uncleansed state (approved items are protected)
            items_to_reset.update(
                is_cleansed=False,
                cleansed_data={},
                cleansing_log=[],
                cleanse_run=None,
                is_deleted=False
            )
            deleted_runs_count += 1
        
        # Delete the runs
        overlapping_uncommitted.delete()
    
    # Get rule group details for history
    rule_groups = RuleGroup.objects.filter(id__in=rule_group_ids).values('id', 'name')
    rule_groups_info = list(rule_groups)
    
    # Create CleanseRun record
    cleanse_run = CleanseRun.objects.create(
        client_id=client_id,
        dataset_type=dataset_type,
        start_date=start_date,
        end_date=end_date,
        mode=mode,
        status='pending',
        rule_groups_applied=rule_groups_info,
        schemes_applied=scheme_ids,
        created_by=request.user
    )
    
    # Start the task
    task = cleanse_dataset_task.delay(
        client_id=client_id,
        rule_group_ids=rule_group_ids,
        disabled_rule_ids=disabled_rule_ids,
        scheme_ids=scheme_ids,
        dataset_type=dataset_type,
        start_date=start_date.isoformat(),
        end_date=end_date.isoformat(),
        mode=mode,
        cleanse_run_id=cleanse_run.id
    )
    
    # Update run with task ID
    cleanse_run.task_id = task.id
    cleanse_run.status = 'running'
    cleanse_run.save()
    
    return Response({
        "task_id": task.id,
        "run_id": cleanse_run.id,
        "status": "Processing started",
        "has_committed_overlap": has_overlap,
        "committed_runs_count": len(committed_runs) if has_overlap else 0,
        "deleted_previous_runs": deleted_runs_count
    }, status=status.HTTP_202_ACCEPTED)

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def get_task_status(request, task_id):
    """Get the status of a celery task.
    
    SECURITY: Sanitize task result to prevent leaking internal error details.
    """
    task_result = AsyncResult(task_id)
    
    # Sanitize the result — only return safe, expected fields
    safe_result = None
    if task_result.result and isinstance(task_result.result, dict):
        safe_result = {
            k: v for k, v in task_result.result.items()
            if k in ('status', 'items_processed', 'items_affected', 'rules_applied',
                      'error_count', 'message', 'stats', 'run_id')
        }
    elif task_result.status == 'FAILURE':
        safe_result = {"error": "Task failed. Check server logs for details."}
    
    result = {
        "task_id": task_id,
        "status": task_result.status,
        "result": safe_result
    }
    return Response(result)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def preview_cleansing(request):
    """
    Get preview statistics for a cleansing operation.
    Shows total items, available items, committed runs, etc.
    Optionally filters by scheme_ids if provided.
    """
    client_id = request.data.get('client_id')
    dataset_type = request.data.get('type', 'job')
    start_date_str = request.data.get('start_date')
    end_date_str = request.data.get('end_date')
    scheme_ids = request.data.get('scheme_ids', [])

    # Normalize and validate scheme_ids to avoid iterating over characters
    if scheme_ids is None:
        scheme_ids = []
    elif isinstance(scheme_ids, str):
        # Treat a single string ID as a list containing that ID
        scheme_ids = [scheme_ids]
    elif not isinstance(scheme_ids, (list, tuple)):
        return Response({"error": "scheme_ids must be a list of IDs"}, status=400)

    # Ensure we consistently work with a list (even if a tuple was provided)
    scheme_ids = [str(s) for s in scheme_ids]
    
    if not client_id:
        return Response({"error": "client_id is required"}, status=400)
    
    # Authorize access to the requested client
    try:
        client = CorporateClient.objects.get(id=client_id)
    except CorporateClient.DoesNotExist:
        return Response({"error": "Client not found"}, status=status.HTTP_404_NOT_FOUND)

    if not request.user.is_staff and client not in request.user.corporate_clients.all():
        return Response({"error": "Permission denied"}, status=status.HTTP_403_FORBIDDEN)
    
    if not start_date_str or not end_date_str:
        return Response({"error": "start_date and end_date are required"}, status=400)
    
    try:
        start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
        end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
    except ValueError:
        return Response({"error": "Invalid date format. Use YYYY-MM-DD"}, status=400)
    
    # Get base queryset
    if dataset_type == 'concierge':
        queryset = ConciergeItem.objects.filter(client_id=client_id, is_deleted=False)
    else:
        queryset = Job.objects.filter(client_id=client_id, is_deleted=False)
    
    total_items = queryset.count()
    
    # Get date range stats
    date_range_info = get_date_range_stats(queryset, dataset_type)
    
    # Filter to items in range
    items_in_range = filter_items_in_date_range(
        queryset, dataset_type, start_date, end_date
    )
    
    # Get available schemes from all items in range (before scheme filtering)
    from .utils import filter_items_by_schemes, get_available_schemes
    available_schemes = get_available_schemes(items_in_range, dataset_type)
    
    # Apply scheme filter if provided
    if scheme_ids:
        items_in_range = filter_items_by_schemes(items_in_range, dataset_type, scheme_ids)
    
    # Check for committed overlap
    has_overlap, committed_runs_data = check_committed_overlap(
        client_id, dataset_type, start_date, end_date
    )
    
    # Get items excluding those in committed runs
    available_items = get_items_excluding_committed(
        items_in_range, client_id, dataset_type, start_date, end_date
    )
    
    # Count previously cleansed items in the available set
    previously_cleansed = sum(1 for item in available_items if item.is_cleansed)
    
    # Get committed runs in this range
    committed_runs = CleanseRun.objects.filter(
        client_id=client_id,
        dataset_type=dataset_type,
        is_committed=True,
        start_date__lte=end_date,
        end_date__gte=start_date
    )
    
    # Get uncommitted runs in this range
    uncommitted_runs = CleanseRun.objects.filter(
        client_id=client_id,
        dataset_type=dataset_type,
        is_committed=False,
        status='completed',
        start_date__lte=end_date,
        end_date__gte=start_date
    )
    
    # Count items in committed runs
    in_committed = len(items_in_range) - len(available_items)
    
    response_data = {
        'total_items': total_items,
        'items_in_range': len(items_in_range),
        'available_for_cleansing': len(available_items),
        'previously_cleansed': previously_cleansed,
        'in_committed_runs': in_committed,
        'committed_runs': CleanseRunListSerializer(committed_runs, many=True).data,
        'uncommitted_runs': CleanseRunListSerializer(uncommitted_runs, many=True).data,
        'date_range_info': date_range_info,
        'available_schemes': available_schemes,
    }
    
    return Response(response_data)


class CleanseRunViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing cleanse runs.
    SECURITY: Queryset is scoped to the user's assigned clients to prevent IDOR.
    """
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = CleanseRunSerializer
    
    def get_queryset(self):
        queryset = CleanseRun.objects.all()
        
        # SECURITY: Non-staff users can only see runs for their assigned clients
        if not self.request.user.is_staff:
            queryset = queryset.filter(client__in=self.request.user.corporate_clients.all())
        
        client_id = self.request.query_params.get('client_id')
        dataset_type = self.request.query_params.get('type')
        
        if client_id:
            queryset = queryset.filter(client_id=client_id)
        if dataset_type:
            queryset = queryset.filter(dataset_type=dataset_type)
        
        return queryset.order_by('-created_at')
    
    def get_serializer_class(self):
        if self.action == 'list':
            return CleanseRunListSerializer
        return CleanseRunSerializer
    
    def destroy(self, request, pk=None):
        """
        Delete a cleanse run and restore affected items to pre-run state.
        Only allowed for uncommitted runs.
        """
        try:
            run = CleanseRun.objects.get(pk=pk)
        except CleanseRun.DoesNotExist:
            return Response({"error": "Run not found"}, status=404)
        
        # SECURITY: Verify user has access to the run's client
        if not request.user.is_staff and run.client not in request.user.corporate_clients.all():
            return Response({"error": "Permission denied"}, status=403)
        
        if run.is_committed:
            return Response(
                {"error": "Cannot delete a committed run. Uncommit first."},
                status=400
            )
        
        # Restore items affected by this run
        if run.dataset_type == 'concierge':
            items = ConciergeItem.objects.filter(cleanse_run=run)
        else:
            items = Job.objects.filter(cleanse_run=run)
        
        for item in items:
            new_state = recompute_item_state_after_run_deletion(item, run.id)
            item.cleansing_log = new_state['cleansing_log']
            item.is_deleted = new_state['is_deleted']
            
            # Get the cleanse_run_id from new_state
            new_run_id = new_state.get('cleanse_run_id')
            if new_run_id is not None:
                # Verify the run exists before setting it
                try:
                    new_run = CleanseRun.objects.get(id=new_run_id)
                    item.cleanse_run = new_run
                except CleanseRun.DoesNotExist:
                    # If the run doesn't exist, clear the relationship
                    item.cleanse_run = None
            else:
                # Clear the foreign key relationship
                item.cleanse_run = None
                
            if 'cleansed_data' in new_state:
                item.cleansed_data = new_state['cleansed_data']
            if 'is_cleansed' in new_state:
                item.is_cleansed = new_state['is_cleansed']
            item.save()
        
        run.delete()
        return Response({"status": "deleted", "items_restored": items.count()})
    
    @action(detail=True, methods=['post'])
    def commit(self, request, pk=None):
        """
        Commit a cleanse run, preventing further modifications to its items.
        Also marks all items in the run as committed (is_approved=True).
        """
        try:
            run = CleanseRun.objects.get(pk=pk)
        except CleanseRun.DoesNotExist:
            return Response({"error": "Run not found"}, status=404)
        
        # SECURITY: Verify user has access to the run's client
        if not request.user.is_staff and run.client not in request.user.corporate_clients.all():
            return Response({"error": "Permission denied"}, status=403)
        
        if run.is_committed:
            return Response({"error": "Run is already committed"}, status=400)
        
        if run.status != 'completed':
            return Response(
                {"error": "Can only commit completed runs"},
                status=400
            )
        
        run.is_committed = True
        run.committed_by = request.user
        run.committed_at = timezone.now()
        run.save()
        
        # Also mark all items in this run as committed
        if run.dataset_type == 'concierge':
            items_updated = ConciergeItem.objects.filter(cleanse_run=run).update(is_approved=True)
        else:
            items_updated = Job.objects.filter(cleanse_run=run).update(is_approved=True)
        
        return Response({
            "status": "committed",
            "committed_at": run.committed_at.isoformat(),
            "items_committed": items_updated
        })
    
    @action(detail=True, methods=['post'])
    def uncommit(self, request, pk=None):
        """
        Uncommit a cleanse run. Only allowed for staff/admin users.
        Also uncommits all items in the run (is_approved=False).
        """
        if not request.user.is_staff:
            return Response(
                {"error": "Only administrators can uncommit runs"},
                status=403
            )
        
        try:
            run = CleanseRun.objects.get(pk=pk)
        except CleanseRun.DoesNotExist:
            return Response({"error": "Run not found"}, status=404)
        
        if not run.is_committed:
            return Response({"error": "Run is not committed"}, status=400)
        
        run.is_committed = False
        run.committed_by = None
        run.committed_at = None
        run.save()
        
        # Also uncommit all items in this run
        if run.dataset_type == 'concierge':
            items_updated = ConciergeItem.objects.filter(cleanse_run=run).update(is_approved=False)
        else:
            items_updated = Job.objects.filter(cleanse_run=run).update(is_approved=False)
        
        return Response({
            "status": "uncommitted",
            "items_uncommitted": items_updated
        })
    
    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        """
        Download the output files for a specific cleanse run.
        """
        try:
            run = CleanseRun.objects.get(pk=pk)
        except CleanseRun.DoesNotExist:
            return Response({"error": "Run not found"}, status=404)
        
        if run.status != 'completed':
            return Response(
                {"error": "Can only download completed runs"},
                status=400
            )
        
        client = run.client
        if not request.user.is_staff and client not in request.user.corporate_clients.all():
            return Response({"error": "Permission denied"}, status=403)
        
        export_service = ExportService()
        result = export_service.generate_export(
            client_ids=[client.id],
            dataset_type=run.dataset_type,
            run_ids=[run.id]
        )
        
        file_path = result.get('filepath')
        if not file_path or not os.path.exists(file_path):
             return Response(
                {'error': 'Failed to generate export file'}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        safe_client_id = sanitize_client_id(client.id)
        filename = f"cleansing_report_{safe_client_id}_run{run.id}.xlsx"
        safe_filename = sanitize_filename(filename) 
        
        try:
            with open(file_path, 'rb') as f:
                file_data = f.read()
                
            response = HttpResponse(
                file_data, 
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            response['Content-Disposition'] = f'attachment; filename="{safe_filename}"'
            return response
        except Exception as e:
            raise

class ReviewViewSet(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def items(self, request):
        client_id = request.query_params.get('client_id')
        month = request.query_params.get('month') # Format: YYYY-MM
        item_type = request.query_params.get('type') # 'job' or 'concierge'
        
        if not client_id:
            return Response({"error": "client_id is required"}, status=400)

        # SECURITY: Verify user has access to this client
        try:
            client = CorporateClient.objects.get(id=client_id)
        except (CorporateClient.DoesNotExist, ValueError, TypeError):
            return Response({"error": "Client not found"}, status=404)
        if not request.user.is_staff and client not in request.user.corporate_clients.all():
            return Response({"error": "Permission denied"}, status=403)

        if item_type == 'job':
            queryset = Job.objects.filter(
                client_id=client_id, 
                is_cleansed=True, 
                is_approved=False,
                is_deleted=False
            )
            if month:
                # month is YYYY-MM (e.g., 2025-11)
                try:
                    year, mon = month.split('-')
                    # Target format in DB: DD/MM/YYYY ...
                    # We search for /MM/YYYY
                    search_term = f"/{mon}/{year}"
                    queryset = queryset.filter(job_brief_date__contains=search_term)
                except ValueError:
                    pass # Invalid format, ignore
                
            serializer = ReviewJobSerializer(queryset, many=True)
            return Response(serializer.data)
            
        elif item_type == 'concierge':
            queryset = ConciergeItem.objects.filter(
                client_id=client_id, 
                is_cleansed=True, 
                is_approved=False,
                is_deleted=False
            )
            if month:
                try:
                    year, mon = month.split('-')
                    search_term = f"/{mon}/{year}"
                    queryset = queryset.filter(concierge_item_created_time_est__contains=search_term)
                except ValueError:
                    pass

            serializer = ReviewConciergeItemSerializer(queryset, many=True)
            return Response(serializer.data)
            
        else:
            return Response({"error": "Invalid type. Must be 'job' or 'concierge'"}, status=400)

    @action(detail=True, methods=['post'])
    def update_item(self, request, pk=None):
        item_type = request.data.get('type')
        cleansed_data = request.data.get('cleansed_data')
        
        if item_type == 'job':
            try:
                item = Job.objects.get(pk=pk)
            except Job.DoesNotExist:
                return Response({"error": "Job not found"}, status=404)
        elif item_type == 'concierge':
            try:
                item = ConciergeItem.objects.get(pk=pk)
            except ConciergeItem.DoesNotExist:
                return Response({"error": "Concierge Item not found"}, status=404)
        else:
            return Response({"error": "Invalid type"}, status=400)
        
        # SECURITY: Verify user has access to the item's client
        if not request.user.is_staff and item.client not in request.user.corporate_clients.all():
            return Response({"error": "Permission denied"}, status=403)
            
        item.cleansed_data = cleansed_data
        item.cleansing_log.append({
            "action_type": "Manual Adjustment",
            "rule_name": "User Review",
            "details": "Manually updated during review"
        })
        item.save()
        
        return Response({"status": "updated"})

    @action(detail=False, methods=['post'])
    def commit(self, request):
        client_id = request.data.get('client_id')
        item_ids = request.data.get('item_ids', []) # List of IDs to approve
        item_type = request.data.get('type')
        
        if not client_id:
            return Response({"error": "client_id is required"}, status=400)
        
        # SECURITY: Verify user has access to this client
        try:
            client = CorporateClient.objects.get(id=client_id)
        except (CorporateClient.DoesNotExist, ValueError, TypeError):
            return Response({"error": "Client not found"}, status=404)
        if not request.user.is_staff and client not in request.user.corporate_clients.all():
            return Response({"error": "Permission denied"}, status=403)
            
        if item_type == 'job':
            Job.objects.filter(id__in=item_ids, client_id=client_id).update(is_approved=True)
        elif item_type == 'concierge':
            ConciergeItem.objects.filter(id__in=item_ids, client_id=client_id).update(is_approved=True)
        
        return Response({"status": "committed"})
