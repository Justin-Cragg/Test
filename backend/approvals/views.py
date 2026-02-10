"""
Views for the Approvals module.
Provides admin functionality for locking periods and approving data for client submission.
"""
import logging
from datetime import datetime
from django.db.models import Q, Count, Case, When, IntegerField
from django.utils import timezone
from rest_framework import status, permissions
from rest_framework.views import APIView
from rest_framework.response import Response

from jobs.models import Job, ConciergeItem
from clients.models import CorporateClient
from cleanser.models import CleanseRun
from cleanser.utils import filter_items_in_date_range
from cleanser.export_service import ExportService
from .models import ApprovalPeriod, ApprovalSubmission
from .serializers import (
    ApprovalPeriodSerializer, ApprovalPeriodCreateSerializer,
    ApprovalSubmissionSerializer, ApprovalDashboardSerializer,
    LockPeriodSerializer, UnlockPeriodSerializer,
    SubmitPeriodSerializer, ApprovePeriodSerializer,
    BatchLockPeriodsSerializer, BatchApprovePeriodsSerializer
)
from .utils import check_period_locked, commit_items_for_period

logger = logging.getLogger(__name__)


class IsAdminUser(permissions.BasePermission):
    """
    Custom permission to only allow admin users.
    """
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.is_staff


class ApprovalPeriodsListView(APIView):
    """
    List and create approval periods.
    GET: List all approval periods, optionally filtered by client.
    POST: Create a new approval period (and optionally lock it immediately).
    """
    permission_classes = [IsAdminUser]
    
    def get(self, request):
        client_id = request.query_params.get('client_id')
        status_filter = request.query_params.get('status')
        dataset_type = request.query_params.get('dataset_type')
        
        queryset = ApprovalPeriod.objects.select_related(
            'client', 'locked_by', 'submitted_by', 'approved_by', 'created_by'
        )
        
        if client_id:
            queryset = queryset.filter(client_id=client_id)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if dataset_type:
            queryset = queryset.filter(dataset_type=dataset_type)
        
        serializer = ApprovalPeriodSerializer(queryset, many=True)
        return Response(serializer.data)
    
    def post(self, request):
        serializer = ApprovalPeriodCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        # Check for overlapping periods
        existing = ApprovalPeriod.objects.filter(
            client_id=serializer.validated_data['client'].id,
            dataset_type__in=[serializer.validated_data['dataset_type'], 'all'],
            start_date__lte=serializer.validated_data['end_date'],
            end_date__gte=serializer.validated_data['start_date']
        ).exclude(status='open')
        
        if existing.exists():
            return Response(
                {"error": "An overlapping locked/submitted/approved period already exists for this client"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Create the period
        period = serializer.save(created_by=request.user)
        
        # Optionally lock immediately
        if request.data.get('lock_immediately', False):
            period.status = 'locked'
            period.locked_by = request.user
            period.locked_at = timezone.now()
            period.save()
        
        return Response(
            ApprovalPeriodSerializer(period).data,
            status=status.HTTP_201_CREATED
        )


class ApprovalPeriodDetailView(APIView):
    """
    Get, update, or delete a specific approval period.
    """
    permission_classes = [IsAdminUser]
    
    def get(self, request, period_id):
        try:
            period = ApprovalPeriod.objects.select_related(
                'client', 'locked_by', 'submitted_by', 'approved_by', 'created_by'
            ).get(id=period_id)
        except ApprovalPeriod.DoesNotExist:
            return Response({"error": "Approval period not found"}, status=status.HTTP_404_NOT_FOUND)
        
        return Response(ApprovalPeriodSerializer(period).data)
    
    def delete(self, request, period_id):
        try:
            period = ApprovalPeriod.objects.get(id=period_id)
        except ApprovalPeriod.DoesNotExist:
            return Response({"error": "Approval period not found"}, status=status.HTTP_404_NOT_FOUND)
        
        # Only allow deletion of open periods
        if period.status != 'open':
            return Response(
                {"error": "Cannot delete a locked, submitted, or approved period. Unlock it first."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        period.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class LockPeriodView(APIView):
    """
    Lock a period to prevent further modifications.
    Creates a new ApprovalPeriod if one doesn't exist, or locks an existing open period.
    """
    permission_classes = [IsAdminUser]
    
    def post(self, request):
        serializer = LockPeriodSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        data = serializer.validated_data
        client_id = data['client_id']
        dataset_type = data['dataset_type']
        start_date = data['start_date']
        end_date = data['end_date']
        lock_reason = data.get('lock_reason', '')
        
        # Check client exists
        try:
            client = CorporateClient.objects.get(id=client_id)
        except CorporateClient.DoesNotExist:
            return Response({"error": "Client not found"}, status=status.HTTP_404_NOT_FOUND)
        
        # Check for existing locked periods that overlap
        existing_locked = ApprovalPeriod.objects.filter(
            client_id=client_id,
            start_date__lte=end_date,
            end_date__gte=start_date,
            status__in=['locked', 'submitted', 'approved']
        ).filter(
            Q(dataset_type=dataset_type) | Q(dataset_type='all') | Q(dataset_type__in=['job', 'concierge']) if dataset_type == 'all' else Q(dataset_type__in=[dataset_type, 'all'])
        )
        
        if existing_locked.exists():
            return Response(
                {"error": "An overlapping period is already locked for this client"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check for existing open period that matches exactly
        existing_open = ApprovalPeriod.objects.filter(
            client_id=client_id,
            dataset_type=dataset_type,
            start_date=start_date,
            end_date=end_date,
            status='open'
        ).first()
        
        if existing_open:
            # Lock the existing period
            period = existing_open
            period.status = 'locked'
            period.locked_by = request.user
            period.locked_at = timezone.now()
            period.lock_reason = lock_reason
            period.save()
        else:
            # Create a new locked period
            period = ApprovalPeriod.objects.create(
                client=client,
                dataset_type=dataset_type,
                start_date=start_date,
                end_date=end_date,
                status='locked',
                locked_by=request.user,
                locked_at=timezone.now(),
                lock_reason=lock_reason,
                created_by=request.user
            )
        
        # Auto-commit all items and cleanse runs for this period
        commit_stats = commit_items_for_period(client_id, dataset_type, start_date, end_date)
        
        response_data = ApprovalPeriodSerializer(period).data
        response_data['commit_stats'] = commit_stats
        
        return Response(response_data)


class UnlockPeriodView(APIView):
    """
    Unlock a previously locked period.
    Only works on 'locked' status periods (not submitted or approved).
    """
    permission_classes = [IsAdminUser]
    
    def post(self, request):
        serializer = UnlockPeriodSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        period_id = serializer.validated_data['period_id']
        
        try:
            period = ApprovalPeriod.objects.get(id=period_id)
        except ApprovalPeriod.DoesNotExist:
            return Response({"error": "Approval period not found"}, status=status.HTTP_404_NOT_FOUND)
        
        if period.status != 'locked':
            return Response(
                {"error": f"Cannot unlock a period with status '{period.status}'. Only 'locked' periods can be unlocked."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        period.status = 'open'
        period.locked_by = None
        period.locked_at = None
        period.lock_reason = ''
        period.save()
        
        return Response(ApprovalPeriodSerializer(period).data)


class SubmitPeriodView(APIView):
    """
    Submit a locked period for client review.
    Creates an ApprovalSubmission with current statistics.
    """
    permission_classes = [IsAdminUser]
    
    def post(self, request):
        serializer = SubmitPeriodSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        period_id = serializer.validated_data['period_id']
        submission_notes = serializer.validated_data.get('submission_notes', '')
        generate_export = serializer.validated_data.get('generate_export', True)
        
        try:
            period = ApprovalPeriod.objects.get(id=period_id)
        except ApprovalPeriod.DoesNotExist:
            return Response({"error": "Approval period not found"}, status=status.HTTP_404_NOT_FOUND)
        
        if period.status != 'locked':
            return Response(
                {"error": "Only locked periods can be submitted. Lock the period first."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Calculate statistics
        stats = self._calculate_period_stats(period)
        
        # Generate export if requested
        export_file_path = ''
        if generate_export:
            try:
                export_service = ExportService()
                result = export_service.generate_export(
                    client_ids=[period.client.id],
                    dataset_type=period.dataset_type if period.dataset_type != 'all' else 'concierge',
                    start_date=period.start_date,
                    end_date=period.end_date,
                    include_original=True,
                    include_summary=True
                )
                export_file_path = result.get('filepath', '')
            except Exception as e:
                logger.error(f"Error generating export for submission: {e}")
        
        # Create submission record
        submission = ApprovalSubmission.objects.create(
            approval_period=period,
            total_items=stats['total_items'],
            cleansed_items=stats['cleansed_items'],
            deleted_items=stats['deleted_items'],
            committed_items=stats['committed_items'],
            uncommitted_items=stats['uncommitted_items'],
            stats_by_rule_type=stats['by_rule_type'],
            stats_by_action=stats['by_action'],
            export_file_path=export_file_path,
            notes=submission_notes,
            created_by=request.user
        )
        
        # Update period status
        period.status = 'submitted'
        period.submitted_by = request.user
        period.submitted_at = timezone.now()
        period.submission_notes = submission_notes
        period.save()
        
        return Response({
            'period': ApprovalPeriodSerializer(period).data,
            'submission': ApprovalSubmissionSerializer(submission).data
        })
    
    def _calculate_period_stats(self, period):
        """Calculate statistics for items in the period."""
        # Get items based on dataset type
        if period.dataset_type == 'job':
            items = list(filter_items_in_date_range(
                Job.objects.filter(client=period.client),
                'job', period.start_date, period.end_date
            ))
        elif period.dataset_type == 'concierge':
            items = list(filter_items_in_date_range(
                ConciergeItem.objects.filter(client=period.client),
                'concierge', period.start_date, period.end_date
            ))
        else:  # 'all'
            jobs = list(filter_items_in_date_range(
                Job.objects.filter(client=period.client),
                'job', period.start_date, period.end_date
            ))
            concierge = list(filter_items_in_date_range(
                ConciergeItem.objects.filter(client=period.client),
                'concierge', period.start_date, period.end_date
            ))
            items = jobs + concierge
        
        stats = {
            'total_items': len(items),
            'cleansed_items': sum(1 for i in items if i.is_cleansed),
            'deleted_items': sum(1 for i in items if i.is_deleted),
            'committed_items': sum(1 for i in items if i.is_approved),
            'uncommitted_items': sum(1 for i in items if not i.is_approved),
            'by_rule_type': {'standard': 0, 'ai': 0, 'manual': 0, 'none': 0},
            'by_action': {'update': 0, 'delete': 0, 'highlight': 0, 'split': 0, 'none': 0}
        }
        
        for item in items:
            # Determine rule types applied
            log = item.cleansing_log or []
            if not log:
                stats['by_rule_type']['none'] += 1
                stats['by_action']['none'] += 1
            else:
                rule_types_in_log = set()
                action_types_in_log = set()
                for entry in log:
                    rule_name = entry.get('rule_name', '').lower()
                    action_type = entry.get('action_type', '').lower()
                    
                    if 'ai' in rule_name:
                        rule_types_in_log.add('ai')
                    elif 'manual' in rule_name:
                        rule_types_in_log.add('manual')
                    elif entry.get('run_id') is not None:
                        rule_types_in_log.add('standard')
                    
                    if action_type in ['update', 'delete', 'highlight', 'split']:
                        action_types_in_log.add(action_type)
                
                for rt in rule_types_in_log or ['none']:
                    if rt in stats['by_rule_type']:
                        stats['by_rule_type'][rt] += 1
                
                for at in action_types_in_log or ['none']:
                    if at in stats['by_action']:
                        stats['by_action'][at] += 1
        
        return stats


class ApprovePeriodView(APIView):
    """
    Final approval of a submitted period.
    Marks the period as approved after client confirmation.
    """
    permission_classes = [IsAdminUser]
    
    def post(self, request):
        serializer = ApprovePeriodSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        period_id = serializer.validated_data['period_id']
        approval_notes = serializer.validated_data.get('approval_notes', '')
        
        try:
            period = ApprovalPeriod.objects.get(id=period_id)
        except ApprovalPeriod.DoesNotExist:
            return Response({"error": "Approval period not found"}, status=status.HTTP_404_NOT_FOUND)
        
        if period.status != 'submitted':
            return Response(
                {"error": "Only submitted periods can be approved."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        period.status = 'approved'
        period.approved_by = request.user
        period.approved_at = timezone.now()
        period.approval_notes = approval_notes
        period.save()
        
        return Response(ApprovalPeriodSerializer(period).data)


class ApprovalDashboardView(APIView):
    """
    Get a comprehensive dashboard view for approval management.
    Shows summary statistics for a client/period including warnings about uncommitted items.
    """
    permission_classes = [IsAdminUser]
    
    def get(self, request):
        client_id = request.query_params.get('client_id')
        dataset_type = request.query_params.get('type', 'concierge')
        start_date_str = request.query_params.get('start_date')
        end_date_str = request.query_params.get('end_date')
        
        if not client_id:
            return Response({"error": "client_id is required"}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            client = CorporateClient.objects.get(id=client_id)
        except CorporateClient.DoesNotExist:
            return Response({"error": "Client not found"}, status=status.HTTP_404_NOT_FOUND)
        
        # Parse dates
        try:
            start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date() if start_date_str else None
            end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date() if end_date_str else None
        except ValueError:
            return Response({"error": "Invalid date format. Use YYYY-MM-DD."}, status=status.HTTP_400_BAD_REQUEST)
        
        if not start_date or not end_date:
            return Response({"error": "start_date and end_date are required"}, status=status.HTTP_400_BAD_REQUEST)
        
        # Get items
        if dataset_type == 'job':
            items = list(filter_items_in_date_range(
                Job.objects.filter(client=client),
                'job', start_date, end_date
            ))
        else:
            items = list(filter_items_in_date_range(
                ConciergeItem.objects.filter(client=client),
                'concierge', start_date, end_date
            ))
        
        # Calculate statistics
        total_items = len(items)
        cleansed_items = sum(1 for i in items if i.is_cleansed)
        uncleansed_items = total_items - cleansed_items
        deleted_items = sum(1 for i in items if i.is_deleted)
        committed_items = sum(1 for i in items if i.is_approved)
        uncommitted_items = sum(1 for i in items if not i.is_approved)
        
        # Breakdown by rule type
        items_by_rule_type = {'standard': 0, 'ai': 0, 'manual': 0, 'none': 0}
        items_by_action = {'update': 0, 'delete': 0, 'highlight': 0, 'split': 0, 'none': 0}
        
        for item in items:
            log = item.cleansing_log or []
            if not log:
                items_by_rule_type['none'] += 1
                items_by_action['none'] += 1
            else:
                rule_types_in_log = set()
                action_types_in_log = set()
                for entry in log:
                    rule_name = entry.get('rule_name', '').lower()
                    action_type = entry.get('action_type', '').lower()
                    
                    if 'ai' in rule_name:
                        rule_types_in_log.add('ai')
                    elif 'manual' in rule_name or entry.get('run_id') is None:
                        rule_types_in_log.add('manual')
                    else:
                        rule_types_in_log.add('standard')
                    
                    if action_type in items_by_action:
                        action_types_in_log.add(action_type)
                
                for rt in rule_types_in_log or ['none']:
                    if rt in items_by_rule_type:
                        items_by_rule_type[rt] += 1
                
                for at in action_types_in_log or ['none']:
                    if at in items_by_action:
                        items_by_action[at] += 1
        
        # Check for existing approval period
        approval_period = ApprovalPeriod.objects.filter(
            client=client,
            start_date__lte=end_date,
            end_date__gte=start_date
        ).filter(
            Q(dataset_type=dataset_type) | Q(dataset_type='all')
        ).first()
        
        # Generate warnings
        warnings = []
        if uncommitted_items > 0:
            warnings.append(f"{uncommitted_items} items have not been committed for approval")
        if uncleansed_items > 0:
            warnings.append(f"{uncleansed_items} items have not been cleansed")
        if deleted_items > 0:
            warnings.append(f"{deleted_items} items are marked for deletion")
        
        # Get cleanse runs for this period
        cleanse_runs = CleanseRun.objects.filter(
            client=client,
            dataset_type=dataset_type,
            start_date__lte=end_date,
            end_date__gte=start_date
        ).order_by('-created_at')
        
        runs_not_committed = cleanse_runs.filter(is_committed=False).count()
        if runs_not_committed > 0:
            warnings.append(f"{runs_not_committed} cleanse runs have not been committed")
        
        response_data = {
            'client_id': client.id,
            'client_name': client.name,
            'dataset_type': dataset_type,
            'start_date': start_date,
            'end_date': end_date,
            'total_items': total_items,
            'cleansed_items': cleansed_items,
            'uncleansed_items': uncleansed_items,
            'deleted_items': deleted_items,
            'committed_items': committed_items,
            'uncommitted_items': uncommitted_items,
            'items_by_rule_type': items_by_rule_type,
            'items_by_action': items_by_action,
            'approval_period': ApprovalPeriodSerializer(approval_period).data if approval_period else None,
            'warnings': warnings,
            'cleanse_runs_count': cleanse_runs.count(),
            'cleanse_runs_not_committed': runs_not_committed
        }
        
        return Response(response_data)


class ApprovalSubmissionsListView(APIView):
    """
    List submissions for a period.
    """
    permission_classes = [IsAdminUser]
    
    def get(self, request, period_id):
        try:
            period = ApprovalPeriod.objects.get(id=period_id)
        except ApprovalPeriod.DoesNotExist:
            return Response({"error": "Approval period not found"}, status=status.HTTP_404_NOT_FOUND)
        
        submissions = ApprovalSubmission.objects.filter(
            approval_period=period
        ).select_related('created_by')
        
        return Response(ApprovalSubmissionSerializer(submissions, many=True).data)


class CheckPeriodLockedView(APIView):
    """
    Check if a period is locked for a specific client and date range.
    Used by other modules to prevent modifications to locked periods.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        client_id = request.query_params.get('client_id')
        dataset_type = request.query_params.get('type', 'concierge')
        start_date_str = request.query_params.get('start_date')
        end_date_str = request.query_params.get('end_date')
        
        if not all([client_id, start_date_str, end_date_str]):
            return Response(
                {"error": "client_id, start_date, and end_date are required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
            end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
        except ValueError:
            return Response({"error": "Invalid date format"}, status=status.HTTP_400_BAD_REQUEST)
        
        locked_period = ApprovalPeriod.objects.filter(
            client_id=client_id,
            start_date__lte=end_date,
            end_date__gte=start_date,
            status__in=['locked', 'submitted', 'approved']
        ).filter(
            Q(dataset_type=dataset_type) | Q(dataset_type='all')
        ).first()
        
        if locked_period:
            return Response({
                'is_locked': True,
                'period': ApprovalPeriodSerializer(locked_period).data,
                'message': f"This period is {locked_period.status} and cannot be modified."
            })
        
        return Response({
            'is_locked': False,
            'period': None,
            'message': "Period is open for modifications."
        })


class BatchLockPeriodsView(APIView):
    """
    Lock multiple periods at once across different clients.
    Useful for end-of-month processing.
    """
    permission_classes = [IsAdminUser]
    
    def post(self, request):
        serializer = BatchLockPeriodsSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        periods_data = serializer.validated_data['periods']
        lock_reason = serializer.validated_data.get('lock_reason', '')
        
        results = {
            'success': [],
            'failed': [],
            'total_items_committed': 0,
            'total_runs_committed': 0
        }
        
        for period_data in periods_data:
            try:
                client_id = period_data['client_id']
                dataset_type = period_data['dataset_type']
                start_date = datetime.strptime(str(period_data['start_date']), "%Y-%m-%d").date() if isinstance(period_data['start_date'], str) else period_data['start_date']
                end_date = datetime.strptime(str(period_data['end_date']), "%Y-%m-%d").date() if isinstance(period_data['end_date'], str) else period_data['end_date']
                
                # Check client exists
                try:
                    client = CorporateClient.objects.get(id=client_id)
                except CorporateClient.DoesNotExist:
                    results['failed'].append({
                        'client_id': client_id,
                        'error': 'Client not found'
                    })
                    continue
                
                # Check for existing locked periods
                existing_locked = ApprovalPeriod.objects.filter(
                    client_id=client_id,
                    start_date__lte=end_date,
                    end_date__gte=start_date,
                    status__in=['locked', 'submitted', 'approved']
                ).filter(
                    Q(dataset_type=dataset_type) | Q(dataset_type='all')
                )
                
                if existing_locked.exists():
                    results['failed'].append({
                        'client_id': client_id,
                        'client_name': client.name,
                        'error': 'Overlapping period already locked'
                    })
                    continue
                
                # Create or lock period
                period = ApprovalPeriod.objects.create(
                    client=client,
                    dataset_type=dataset_type,
                    start_date=start_date,
                    end_date=end_date,
                    status='locked',
                    locked_by=request.user,
                    locked_at=timezone.now(),
                    lock_reason=lock_reason,
                    created_by=request.user
                )
                
                # Auto-commit items
                commit_stats = commit_items_for_period(client_id, dataset_type, start_date, end_date)
                results['total_items_committed'] += commit_stats['items_committed']
                results['total_runs_committed'] += commit_stats['runs_committed']
                
                results['success'].append({
                    'period_id': period.id,
                    'client_id': client_id,
                    'client_name': client.name,
                    'items_committed': commit_stats['items_committed'],
                    'runs_committed': commit_stats['runs_committed']
                })
                
            except Exception as e:
                logger.exception(
                    'BatchLockPeriodsView: error processing period for client %s',
                    period_data.get('client_id'),
                )
                logging.getLogger(__name__).exception('BatchLockPeriodsView: error processing period for client %s', period_data.get('client_id'))
                results['failed'].append({
                    'client_id': period_data.get('client_id'),
                    'error': 'An unexpected error occurred while processing this period.'
                })
        
        return Response(results)


class BatchApprovePeriodsView(APIView):
    """
    Approve multiple periods at once.
    Only works on periods that have been submitted.
    """
    permission_classes = [IsAdminUser]
    
    def post(self, request):
        serializer = BatchApprovePeriodsSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        period_ids = serializer.validated_data['period_ids']
        approval_notes = serializer.validated_data.get('approval_notes', '')
        
        results = {'success': [], 'failed': []}
        
        for period_id in period_ids:
            try:
                period = ApprovalPeriod.objects.get(id=period_id)
                
                if period.status != 'submitted':
                    results['failed'].append({
                        'period_id': period_id,
                        'error': f"Period status is '{period.status}', must be 'submitted' to approve"
                    })
                    continue
                
                period.status = 'approved'
                period.approved_by = request.user
                period.approved_at = timezone.now()
                period.approval_notes = approval_notes
                period.save()
                
                results['success'].append({
                    'period_id': period_id,
                    'client_name': period.client.name
                })
                
            except ApprovalPeriod.DoesNotExist:
                results['failed'].append({
                    'period_id': period_id,
                    'error': 'Period not found'
                })
            except Exception as e:
                logging.getLogger(__name__).exception('BatchApprovePeriodsView: error processing period %s', period_id)
                results['failed'].append({
                    'period_id': period_id,
                    'error': 'An unexpected error occurred while processing this period.'
                })
        
        return Response(results)
