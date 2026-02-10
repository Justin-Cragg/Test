"""
Views for the Review & Approve module.
Provides a separate service for reviewing and approving cleansed items.
"""
import logging
from django.conf import settings
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Q
from datetime import datetime

from jobs.models import Job, ConciergeItem
from clients.models import CorporateClient
from cleanser.models import CleanseRun
from cleanser.utils import filter_items_in_date_range
from rules.models import Rule
from .serializers import (
    CleanseRunSelectSerializer, ReviewItemSerializer,
    BulkActionSerializer, SingleItemUpdateSerializer, ApplyRuleSerializer
)
from config.security_utils import sanitize_filename, validate_file_path, sanitize_client_id

logger = logging.getLogger(__name__)


def _check_client_access(user, client_id):
    """
    Verify the user has access to the specified client.
    Returns (client, None) on success or (None, error_response) on failure.
    
    SECURITY: Prevents IDOR by ensuring non-staff users can only access
    clients they are explicitly assigned to.
    """
    try:
        client = CorporateClient.objects.get(id=client_id)
    except (CorporateClient.DoesNotExist, ValueError, TypeError):
        return None, Response({"error": "Client not found"}, status=404)
    
    if not user.is_staff and client not in user.corporate_clients.all():
        return None, Response({"error": "Permission denied"}, status=403)
    
    return client, None


class ReviewRunsView(APIView):
    """
    Get available cleanse runs for a client and period.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        client_id = request.query_params.get('client_id')
        dataset_type = request.query_params.get('type', 'concierge')
        start_date_str = request.query_params.get('start_date')
        end_date_str = request.query_params.get('end_date')
        
        if not client_id:
            return Response({"error": "client_id is required"}, status=400)
        
        # SECURITY: Verify user has access to this client
        client, error_response = _check_client_access(request.user, client_id)
        if error_response:
            return error_response
        
        queryset = CleanseRun.objects.filter(
            client_id=client_id,
            dataset_type=dataset_type,
            status='completed'
        ).order_by('-created_at')
        
        # Filter by date range if provided
        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
                queryset = queryset.filter(
                    start_date__lte=end_date,
                    end_date__gte=start_date
                )
            except ValueError:
                pass
        
        serializer = CleanseRunSelectSerializer(queryset, many=True)
        return Response(serializer.data)


class ReviewItemsView(APIView):
    """
    Get items for review based on selected runs.
    Supports filtering by rule type and rule name (multi-select).
    Always includes items with no rules applied ('none' type).
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        client_id = request.query_params.get('client_id')
        dataset_type = request.query_params.get('type', 'concierge')
        run_ids_str = request.query_params.get('run_ids', '')
        rule_types_filter = request.query_params.get('rule_types', '')  # Comma-separated list
        rule_names_filter = request.query_params.get('rule_names', '')  # Comma-separated list
        start_date_str = request.query_params.get('start_date')
        end_date_str = request.query_params.get('end_date')
        
        if not client_id:
            return Response({"error": "client_id is required"}, status=400)
        
        # SECURITY: Verify user has access to this client
        client, error_response = _check_client_access(request.user, client_id)
        if error_response:
            return error_response
        
        # Parse run_ids
        run_ids = []
        if run_ids_str:
            try:
                run_ids = [int(x) for x in run_ids_str.split(',') if x.strip()]
            except ValueError:
                return Response({"error": "Invalid run_ids format"}, status=400)
        
        # Parse filter lists (multi-select)
        rule_types_list = [rt.strip().lower() for rt in rule_types_filter.split(',') if rt.strip()] if rule_types_filter else []
        rule_names_list = [rn.strip() for rn in rule_names_filter.split(',') if rn.strip()] if rule_names_filter else []
        
        # Get items
        if dataset_type == 'concierge':
            queryset = ConciergeItem.objects.filter(
                client_id=client_id,
                is_cleansed=True
            )
        else:
            queryset = Job.objects.filter(
                client_id=client_id,
                is_cleansed=True
            )
        
        # Filter by date range if provided
        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
                queryset = filter_items_in_date_range(queryset, dataset_type, start_date, end_date)
            except ValueError:
                pass
        else:
            queryset = list(queryset)
        
        # Filter by run_ids - items must have at least one log entry from these runs
        # OR have no rules applied (always include items with no rules)
        if run_ids:
            filtered_items = []
            for item in queryset:
                item_run_ids = set(log.get('run_id') for log in (item.cleansing_log or []))
                has_matching_run = bool(item_run_ids & set(run_ids))  # Intersection
                has_no_rules = not item.cleansing_log or len(item.cleansing_log) == 0
                
                if has_matching_run or has_no_rules:
                    filtered_items.append(item)
            queryset = filtered_items
        
        # Serialize with run context
        serializer = ReviewItemSerializer(
            queryset, 
            many=True, 
            context={'run_ids': run_ids}
        )
        items_data = serializer.data
        
        # Apply filters on serialized data (multi-select)
        if rule_types_list:
            items_data = [item for item in items_data if item['rule_type'].lower() in rule_types_list]
        
        if rule_names_list:
            items_data = [
                item for item in items_data 
                if any(rn.lower() in item['rule_name'].lower() for rn in rule_names_list)
            ]
        
        # Get available rule types and names for filter dropdowns
        # Always include 'none' in rule_types
        all_rule_types = set()
        all_rule_names = set()
        for item in serializer.data:
            all_rule_types.add(item['rule_type'])
            for name in item['rule_name'].split(', '):
                if name and name != 'None':
                    all_rule_names.add(name)
        
        # Ensure 'none' is always in the list
        all_rule_types.add('none')
        
        return Response({
            'items': items_data,
            'total_count': len(items_data),
            'filter_options': {
                'rule_types': sorted(list(all_rule_types)),
                'rule_names': sorted(list(all_rule_names))
            }
        })


class BulkActionsView(APIView):
    """
    Handle bulk actions on review items.
    Committed items are protected from modifications.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        serializer = BulkActionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)
        
        data = serializer.validated_data
        item_ids = data['item_ids']
        item_type = data['item_type']
        action = data['action']
        
        # SECURITY: Verify user has access to the items' client
        if item_ids:
            if item_type == 'concierge':
                sample_item = ConciergeItem.objects.filter(id=item_ids[0]).first()
            else:
                sample_item = Job.objects.filter(id=item_ids[0]).first()
            if sample_item:
                _, error_response = _check_client_access(request.user, sample_item.client_id)
                if error_response:
                    return error_response
        reason = data.get('reason', '')
        apply_mode = data.get('apply_mode', 'stack')  # 'stack' or 'replace'
        
        # Get items
        if item_type == 'concierge':
            items = ConciergeItem.objects.filter(id__in=item_ids)
        else:
            items = Job.objects.filter(id__in=item_ids)
        
        results = {'success': 0, 'failed': 0, 'skipped_committed': 0, 'errors': []}
        
        for item in items:
            # Check if item is committed - only allow uncommit action on committed items
            if item.is_approved and action != 'uncommit_item':
                results['skipped_committed'] += 1
                results['errors'].append({
                    'item_id': item.id,
                    'error': 'Item is committed and cannot be modified. Uncommit it first.'
                })
                continue
            
            try:
                # In replace mode, clear existing manual changes first (except for delete action on already deleted)
                if apply_mode == 'replace' and action not in ['restore', 'remove_rule']:
                    # Keep only non-manual log entries
                    item.cleansing_log = [
                        log for log in (item.cleansing_log or [])
                        if log.get('run_id') is not None  # Keep rule-based entries
                    ]
                    # Reset cleansed_data to raw_data before applying new action
                    item.cleansed_data = item.raw_data.copy()
                    item.is_deleted = False
                
                if action == 'remove_rule':
                    self._remove_rule(item, data.get('run_id'), reason)
                elif action == 'delete':
                    self._apply_delete(item, reason)
                elif action == 'highlight':
                    self._apply_highlight(item, data.get('highlight_color', 'yellow'), reason)
                elif action == 'update':
                    self._apply_update(item, data.get('updates', []), reason)
                elif action == 'split':
                    self._apply_split(item, data.get('split_config', {}), reason)
                elif action == 'restore':
                    self._restore_item(item, reason)
                
                item.save()
                results['success'] += 1
            except Exception as e:
                results['failed'] += 1
                results['errors'].append({
                    'item_id': item.id,
                    'error': str(e)
                })
        
        return Response(results)
    
    def _remove_rule(self, item, run_id=None, reason=''):
        """Remove rule effects from an item."""
        if run_id:
            # Remove only changes from specific run
            item.cleansing_log = [
                log for log in (item.cleansing_log or [])
                if log.get('run_id') != run_id
            ]
        else:
            # Remove all changes
            item.cleansing_log = []
        
        # Reset cleansed_data to raw_data
        item.cleansed_data = item.raw_data.copy()
        item.is_deleted = False
        
        # Add manual log entry
        item.cleansing_log.append({
            'action_type': 'manual_remove',
            'rule_name': 'Manual Review',
            'details': 'Rule effect removed by reviewer',
            'reason': reason,
            'run_id': None  # Manual action
        })
    
    def _apply_delete(self, item, reason=''):
        """Mark item as deleted."""
        item.is_deleted = True
        if not item.cleansing_log:
            item.cleansing_log = []
        item.cleansing_log.append({
            'action_type': 'delete',
            'rule_name': 'Manual Review',
            'details': 'Marked for deletion by reviewer',
            'reason': reason,
            'run_id': None
        })
    
    def _apply_highlight(self, item, color, reason=''):
        """Apply highlight to item."""
        cleansed_data = item.cleansed_data or item.raw_data.copy()
        highlights = cleansed_data.get('_highlights', [])
        
        # Check if already highlighted with this color
        existing_colors = [h.get('color') for h in highlights]
        if color not in existing_colors:
            highlights.append({
                'color': color,
                'applied_by': 'Manual Review'
            })
        
        cleansed_data['_highlights'] = highlights
        item.cleansed_data = cleansed_data
        
        if not item.cleansing_log:
            item.cleansing_log = []
        item.cleansing_log.append({
            'action_type': 'highlight',
            'rule_name': 'Manual Review',
            'details': f'Highlighted {color} by reviewer',
            'reason': reason,
            'run_id': None
        })
    
    def _apply_update(self, item, updates, reason=''):
        """Apply field updates to item."""
        cleansed_data = item.cleansed_data or item.raw_data.copy()
        
        changes = []
        for update in updates:
            field = update.get('field')
            value = update.get('value')
            if field:
                old_value = cleansed_data.get(field, '')
                cleansed_data[field] = value
                changes.append(f"{field}: '{old_value}' -> '{value}'")
        
        item.cleansed_data = cleansed_data
        
        if changes:
            if not item.cleansing_log:
                item.cleansing_log = []
            item.cleansing_log.append({
                'action_type': 'update',
                'rule_name': 'Manual Review',
                'details': f"Updated by reviewer: {', '.join(changes)}",
                'reason': reason,
                'run_id': None
            })
    
    def _apply_split(self, item, split_config, reason=''):
        """Apply split to item - creates split rows in cleansed_data."""
        cleansed_data = item.cleansed_data or item.raw_data.copy()
        split_field = split_config.get('field')
        delimiter = split_config.get('delimiter', ',')
        
        if not split_field or split_field not in cleansed_data:
            raise ValueError(f"Split field '{split_field}' not found in item data")
        
        value = cleansed_data.get(split_field, '')
        if not value or delimiter not in str(value):
            raise ValueError(f"Cannot split: field '{split_field}' doesn't contain delimiter '{delimiter}'")
        
        parts = str(value).split(delimiter)
        split_rows = []
        for i, part in enumerate(parts):
            row = cleansed_data.copy()
            row[split_field] = part.strip()
            row['_split_index'] = i
            row.pop('_highlights', None)  # Remove highlights from split rows
            split_rows.append(row)
        
        item.cleansed_data = {'_split_rows': split_rows}
        if not item.cleansing_log:
            item.cleansing_log = []
        item.cleansing_log.append({
            'action_type': 'split',
            'rule_name': 'Manual Review',
            'details': f"Split on '{split_field}' by '{delimiter}' into {len(parts)} rows",
            'reason': reason,
            'run_id': None
        })
    
    def _restore_item(self, item, reason=''):
        """Restore item to original raw data state."""
        item.cleansed_data = item.raw_data.copy()
        item.is_deleted = False
        item.cleansing_log = [{
            'action_type': 'restore',
            'rule_name': 'Manual Review',
            'details': 'Restored to original state by reviewer',
            'reason': reason,
            'run_id': None
        }]


class SingleItemView(APIView):
    """
    Handle single item operations.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, item_id):
        """Get a single item's full details."""
        item_type = request.query_params.get('type', 'concierge')
        
        try:
            if item_type == 'concierge':
                item = ConciergeItem.objects.get(id=item_id)
            else:
                item = Job.objects.get(id=item_id)
        except (Job.DoesNotExist, ConciergeItem.DoesNotExist):
            return Response({"error": "Item not found"}, status=404)
        
        # SECURITY: Verify user has access to the item's client
        _, error_response = _check_client_access(request.user, item.client_id)
        if error_response:
            return error_response
        
        serializer = ReviewItemSerializer(item)
        return Response(serializer.data)
    
    def patch(self, request, item_id):
        """Update a single item's cleansed_data."""
        serializer = SingleItemUpdateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)
        
        item_type = serializer.validated_data['item_type']
        cleansed_data = serializer.validated_data['cleansed_data']
        
        try:
            if item_type == 'concierge':
                item = ConciergeItem.objects.get(id=item_id)
            else:
                item = Job.objects.get(id=item_id)
        except (Job.DoesNotExist, ConciergeItem.DoesNotExist):
            return Response({"error": "Item not found"}, status=404)
        
        # SECURITY: Verify user has access to the item's client
        _, error_response = _check_client_access(request.user, item.client_id)
        if error_response:
            return error_response
        
        item.cleansed_data = cleansed_data
        item.cleansing_log.append({
            'action_type': 'manual_edit',
            'rule_name': 'Manual Review',
            'details': 'Data manually edited by reviewer',
            'run_id': None
        })
        item.save()
        
        return Response(ReviewItemSerializer(item).data)


class ApproveItemsView(APIView):
    """
    Commit or uncommit reviewed items.
    Note: Committed items are protected from being modified by replace mode cleanse runs.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        item_ids = request.data.get('item_ids', [])
        item_type = request.data.get('item_type', 'concierge')
        approve = request.data.get('approve', True)  # True to commit, False to uncommit
        
        if not item_ids:
            return Response({"error": "item_ids is required"}, status=400)
        
        # SECURITY: Verify user has access to the items' client
        if item_type == 'concierge':
            sample_item = ConciergeItem.objects.filter(id__in=item_ids).first()
        else:
            sample_item = Job.objects.filter(id__in=item_ids).first()
        if sample_item:
            _, error_response = _check_client_access(request.user, sample_item.client_id)
            if error_response:
                return error_response
        
        if item_type == 'concierge':
            count = ConciergeItem.objects.filter(id__in=item_ids).update(is_approved=approve)
        else:
            count = Job.objects.filter(id__in=item_ids).update(is_approved=approve)
        
        return Response({
            "status": "committed" if approve else "uncommitted",
            "count": count
        })


class FieldsListView(APIView):
    """
    Get list of available fields for a dataset type.
    Useful for the update/split dialogs.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        client_id = request.query_params.get('client_id')
        dataset_type = request.query_params.get('type', 'concierge')
        
        if not client_id:
            return Response({"error": "client_id is required"}, status=400)
        
        # SECURITY: Verify user has access to this client
        client, error_response = _check_client_access(request.user, client_id)
        if error_response:
            return error_response
        
        # Get a sample item to extract field names
        if dataset_type == 'concierge':
            sample = ConciergeItem.objects.filter(client_id=client_id).first()
        else:
            sample = Job.objects.filter(client_id=client_id).first()
        
        if not sample:
            return Response({"fields": []})
        
        # Get fields from raw_data
        fields = list((sample.raw_data or {}).keys())
        
        # Remove internal fields
        internal_fields = ['_highlights', '_split_rows', '_split_index']
        fields = [f for f in fields if f not in internal_fields]
        
        return Response({"fields": sorted(fields)})


class RuleDetailView(APIView):
    """
    Get details of a specific rule by ID or name.
    Used when clicking on applied rules in the review interface.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, rule_id=None):
        """Get rule details by ID."""
        try:
            rule = Rule.objects.select_related('client', 'group').get(id=rule_id)
        except Rule.DoesNotExist:
            return Response({"error": "Rule not found"}, status=404)
        
        # Check permission - user must have access to the client
        if not request.user.is_staff and rule.client not in request.user.corporate_clients.all():
            return Response({"error": "Permission denied"}, status=403)
        
        return Response({
            "id": rule.id,
            "name": rule.name,
            "description": rule.description,
            "rule_type": rule.rule_type,
            "conditions": rule.conditions,
            "ai_prompt": rule.ai_prompt,
            "action": rule.action,
            "order": rule.order,
            "is_active": rule.is_active,
            "group": {
                "id": rule.group.id,
                "name": rule.group.name
            } if rule.group else None,
            "client": {
                "id": rule.client.id,
                "name": rule.client.name
            },
            "created_at": rule.created_at.isoformat() if rule.created_at else None,
            "updated_at": rule.updated_at.isoformat() if rule.updated_at else None
        })


from django.http import HttpResponse
from cleanser.export_service import ExportService
from collections import Counter


class ReviewSummaryView(APIView):
    """
    Get summary statistics for reviewed items.
    Returns aggregated counts by rule type, rule name, action type, etc.
    Similar to analytics but focused on the review context.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        client_id = request.query_params.get('client_id')
        dataset_type = request.query_params.get('type', 'concierge')
        run_ids_str = request.query_params.get('run_ids', '')
        start_date_str = request.query_params.get('start_date')
        end_date_str = request.query_params.get('end_date')
        
        if not client_id:
            return Response({"error": "client_id is required"}, status=400)
        
        # SECURITY: Verify user has access to this client
        client, error_response = _check_client_access(request.user, client_id)
        if error_response:
            return error_response
        
        # Parse run_ids
        run_ids = []
        if run_ids_str:
            try:
                run_ids = [int(x) for x in run_ids_str.split(',') if x.strip()]
            except ValueError:
                return Response({"error": "Invalid run_ids format"}, status=400)
        
        # Get items
        if dataset_type == 'concierge':
            queryset = ConciergeItem.objects.filter(
                client_id=client_id,
                is_cleansed=True
            )
        else:
            queryset = Job.objects.filter(
                client_id=client_id,
                is_cleansed=True
            )
        
        # Filter by date range if provided
        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
                queryset = filter_items_in_date_range(queryset, dataset_type, start_date, end_date)
            except ValueError:
                return Response(
                    {
                        "error": "Invalid date format for start_date or end_date. "
                                 "Expected YYYY-MM-DD."
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            queryset = list(queryset)
        
        # Filter by run_ids if provided
        if run_ids:
            filtered_items = []
            for item in queryset:
                item_run_ids = set(log.get('run_id') for log in (item.cleansing_log or []))
                has_matching_run = bool(item_run_ids & set(run_ids))
                has_no_rules = not item.cleansing_log or len(item.cleansing_log) == 0
                
                if has_matching_run or has_no_rules:
                    filtered_items.append(item)
            queryset = filtered_items
        
        # Collect statistics
        total_items = len(queryset)
        deleted_items = 0
        committed_items = 0
        action_type_counts = Counter()
        rule_type_counts = Counter()
        rule_name_counts = Counter()
        rule_details = {}  # (rule_name, action_type) -> {count, deleted_count, rule_id}
        
        for item in queryset:
            if item.is_deleted:
                deleted_items += 1
            if item.is_approved:
                committed_items += 1
            
            cleansing_log = item.cleansing_log or []
            
            if not cleansing_log:
                rule_type_counts['none'] += 1
            else:
                item_rule_types = set()
                item_rule_names = set()
                
                for log in cleansing_log:
                    action_type = log.get('action_type', 'unknown')
                    rule_name = log.get('rule_name', 'Unknown')
                    
                    action_type_counts[action_type] += 1
                    item_rule_types.add(action_type)
                    item_rule_names.add(rule_name)
                    
                    key = (rule_name, action_type)
                    if key not in rule_details:
                        rule_details[key] = {
                            'count': 0,
                            'deleted_count': 0,
                            'rule_id': log.get('rule_id')
                        }
                    rule_details[key]['count'] += 1
                    if item.is_deleted:
                        rule_details[key]['deleted_count'] += 1
                
                for rt in item_rule_types:
                    rule_type_counts[rt] += 1
                for rn in item_rule_names:
                    rule_name_counts[rn] += 1
        
        # Format rule details as a sorted list
        rule_breakdown = [
            {
                'rule_name': rule_name,
                'action_type': action_type,
                'item_count': details['count'],
                'deleted_count': details['deleted_count'],
                'rule_id': details['rule_id']
            }
            for (rule_name, action_type), details in rule_details.items()
        ]
        rule_breakdown.sort(key=lambda x: x['item_count'], reverse=True)
        
        return Response({
            'summary': {
                'total_items': total_items,
                'deleted_items': deleted_items,
                'committed_items': committed_items,
                'active_items': total_items - deleted_items,
                'pending_items': total_items - committed_items
            },
            'by_action_type': dict(action_type_counts),
            'by_rule_type': dict(rule_type_counts),
            'by_rule_name': dict(rule_name_counts),
            'rule_breakdown': rule_breakdown
        })


class ExportReviewDataView(APIView):
    """
    Export review data as a multi-tab Excel file containing:
    - Original Data: The original raw data
    - Cleansed Data: The cleansed data (excluding deleted items)
    - Deleted Jobs: Items that were marked as deleted
    - Applied Rules: Log of all changes made
    - Summary: Export statistics
    
    Uses the shared ExportService for consistency across the application.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        client_id = request.query_params.get('client_id')
        dataset_type = request.query_params.get('type', 'concierge')
        run_ids_str = request.query_params.get('run_ids', '')
        start_date_str = request.query_params.get('start_date')
        end_date_str = request.query_params.get('end_date')
        
        if not client_id:
            return Response({"error": "client_id is required"}, status=400)
        
        # SECURITY: Verify user has access to this client
        client, error_response = _check_client_access(request.user, client_id)
        if error_response:
            return error_response
        
        # Parse run_ids
        run_ids = None
        if run_ids_str:
            try:
                run_ids = [int(x) for x in run_ids_str.split(',') if x.strip()]
            except ValueError:
                return Response({"error": "Invalid run_ids format"}, status=400)
        
        # Parse dates
        start_date = None
        end_date = None
        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
            except ValueError:
                return Response({"error": "Invalid date format"}, status=400)
        
        try:
            # Use shared export service
            export_service = ExportService()
            result = export_service.generate_export(
                client_ids=[int(client_id)],
                dataset_type=dataset_type,
                start_date=start_date,
                end_date=end_date,
                run_ids=run_ids,
                include_original=True,
                include_summary=True
            )
            
            with open(result['filepath'], 'rb') as zip_file:
                response = HttpResponse(
                    zip_file.read(),
                    content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                )
                # SECURITY: Sanitize filename to prevent Content-Disposition header injection
                safe_export_filename = sanitize_filename(result.get('filename', 'export.xlsx'))
                response['Content-Disposition'] = f'attachment; filename="{safe_export_filename}"'
                return response
        except Exception as e:
            logger.error(f"Error generating export: {str(e)}", exc_info=True)
            return Response({"error": "An error occurred generating the export"}, status=500)
