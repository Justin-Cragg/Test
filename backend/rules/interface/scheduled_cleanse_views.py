"""
API views for scheduled cleanse configuration.

Provides endpoints for:
- CRUD operations on scheduled cleanse configurations
- Managing rule groups within scheduled cleanses
- Viewing scheduled cleanse run history
"""
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django.db import models, transaction

from ..data.scheduled_cleanse_models import (
    ScheduledCleanse,
    ScheduledCleanseRuleGroup,
    ScheduledCleanseDisabledRule,
    ScheduledCleanseRun
)
from ..data.models import RuleGroup
from .scheduled_cleanse_serializers import (
    ScheduledCleanseSerializer,
    ScheduledCleanseCreateUpdateSerializer,
    ScheduledCleanseRuleGroupSerializer,
    ScheduledCleanseRunSerializer,
    RuleGroupForScheduleSerializer
)


class ScheduledCleanseViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing scheduled cleanse configurations.
    
    Endpoints:
    - GET /scheduled_cleanses/ - List all scheduled cleanses for user's clients
    - POST /scheduled_cleanses/ - Create a new scheduled cleanse
    - GET /scheduled_cleanses/{id}/ - Get scheduled cleanse details
    - PUT/PATCH /scheduled_cleanses/{id}/ - Update scheduled cleanse
    - DELETE /scheduled_cleanses/{id}/ - Delete scheduled cleanse
    - GET /scheduled_cleanses/for_client/ - Get scheduled cleanses for a specific client
    - GET /scheduled_cleanses/{id}/available_groups/ - Get available rule groups
    - POST /scheduled_cleanses/{id}/toggle/ - Toggle enabled status
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return ScheduledCleanseCreateUpdateSerializer
        return ScheduledCleanseSerializer
    
    def get_queryset(self):
        user = self.request.user
        queryset = ScheduledCleanse.objects.all().select_related('client', 'created_by')
        
        if not user.is_staff:
            # Only show scheduled cleanses for user's clients
            user_clients = user.corporate_clients.all()
            queryset = queryset.filter(client__in=user_clients)
        
        # Filter by client if specified
        client_id = self.request.query_params.get('client')
        if client_id:
            queryset = queryset.filter(client_id=client_id)
        
        # Filter by dataset type if specified
        dataset_type = self.request.query_params.get('dataset_type')
        if dataset_type:
            queryset = queryset.filter(dataset_type=dataset_type)
        
        return queryset.prefetch_related(
            'rule_group_configs__rule_group',
            'rule_group_configs__disabled_rules__rule'
        )
    
    def perform_create(self, serializer):
        user = self.request.user
        client = serializer.validated_data.get('client')
        
        # Check permission
        if not user.is_staff and client not in user.corporate_clients.all():
            raise PermissionDenied("You do not have access to this client.")
        
        serializer.save(created_by=user)
    
    def perform_update(self, serializer):
        user = self.request.user
        instance = self.get_object()
        
        # Check permission
        if not user.is_staff and instance.client not in user.corporate_clients.all():
            raise PermissionDenied("You do not have access to this client.")
        
        serializer.save()
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        
        if not request.user.is_staff and instance.client not in request.user.corporate_clients.all():
            raise PermissionDenied("You do not have access to this client.")
        
        return super().destroy(request, *args, **kwargs)
    
    @action(detail=False, methods=['get'])
    def for_client(self, request):
        """Get or create scheduled cleanses for a specific client."""
        client_id = request.query_params.get('client_id')
        dataset_type = request.query_params.get('dataset_type')
        
        if not client_id:
            return Response(
                {'error': 'client_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        queryset = self.get_queryset().filter(client_id=client_id)
        if dataset_type:
            queryset = queryset.filter(dataset_type=dataset_type)
        
        serializer = ScheduledCleanseSerializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def available_groups(self, request, pk=None):
        """Get available rule groups for this scheduled cleanse's client."""
        scheduled_cleanse = self.get_object()
        client = scheduled_cleanse.client
        
        # Get rule groups available to this client (owned + global)
        rule_groups = RuleGroup.objects.filter(
            models.Q(client=client) | models.Q(is_global=True),
            is_active=True
        ).distinct().prefetch_related('rules')
        
        serializer = RuleGroupForScheduleSerializer(rule_groups, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def toggle(self, request, pk=None):
        """Toggle the enabled status of a scheduled cleanse."""
        scheduled_cleanse = self.get_object()
        scheduled_cleanse.is_enabled = not scheduled_cleanse.is_enabled
        scheduled_cleanse.save()
        
        serializer = ScheduledCleanseSerializer(scheduled_cleanse)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def update_rule_groups(self, request, pk=None):
        """Update rule group configurations for a scheduled cleanse."""
        scheduled_cleanse = self.get_object()
        rule_groups_data = request.data.get('rule_groups', [])
        
        with transaction.atomic():
            # Clear existing configurations
            scheduled_cleanse.rule_group_configs.all().delete()
            
            # Create new configurations
            for idx, group_data in enumerate(rule_groups_data):
                rule_group_id = group_data.get('rule_group_id')
                is_enabled = group_data.get('is_enabled', True)
                disabled_rule_ids = group_data.get('disabled_rule_ids', [])
                order = group_data.get('order', idx)
                
                if not rule_group_id:
                    continue
                
                try:
                    rule_group = RuleGroup.objects.get(id=rule_group_id)
                except RuleGroup.DoesNotExist:
                    continue
                
                config = ScheduledCleanseRuleGroup.objects.create(
                    scheduled_cleanse=scheduled_cleanse,
                    rule_group=rule_group,
                    order=order,
                    is_enabled=is_enabled
                )
                
                # Add disabled rules
                for rule_id in disabled_rule_ids:
                    try:
                        from ..data.models import Rule
                        rule = Rule.objects.get(id=rule_id, group=rule_group)
                        ScheduledCleanseDisabledRule.objects.create(
                            rule_group_config=config,
                            rule=rule
                        )
                    except:
                        continue
        
        serializer = ScheduledCleanseSerializer(scheduled_cleanse)
        return Response(serializer.data)


class ScheduledCleanseRunViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Read-only ViewSet for viewing scheduled cleanse run history.
    
    Endpoints:
    - GET /scheduled_cleanse_runs/ - List run history
    - GET /scheduled_cleanse_runs/{id}/ - Get run details
    """
    serializer_class = ScheduledCleanseRunSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        queryset = ScheduledCleanseRun.objects.all().select_related(
            'scheduled_cleanse__client',
            'cleanse_run'
        )
        
        if not user.is_staff:
            user_clients = user.corporate_clients.all()
            queryset = queryset.filter(scheduled_cleanse__client__in=user_clients)
        
        # Filter by client
        client_id = self.request.query_params.get('client_id')
        if client_id:
            queryset = queryset.filter(scheduled_cleanse__client_id=client_id)
        
        # Filter by scheduled cleanse
        scheduled_cleanse_id = self.request.query_params.get('scheduled_cleanse_id')
        if scheduled_cleanse_id:
            queryset = queryset.filter(scheduled_cleanse_id=scheduled_cleanse_id)
        
        # Filter by status
        filter_status = self.request.query_params.get('status')
        if filter_status:
            queryset = queryset.filter(status=filter_status)
        
        return queryset.order_by('-started_at')[:100]  # Limit to last 100 runs
