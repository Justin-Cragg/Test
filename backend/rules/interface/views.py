from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django.db import models
from ..data.models import Rule, RuleGroup
from .serializers import RuleGroupSerializer, RuleSerializer, RuleGroupDetailSerializer


class RuleGroupViewSet(viewsets.ModelViewSet):
    serializer_class = RuleGroupSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = RuleGroup.objects.all()
        
        if not user.is_staff:
            # User can see:
            # 1. Groups owned by their clients (client-based visibility)
            # 2. Global groups
            user_clients = user.corporate_clients.all()
            queryset = queryset.filter(
                models.Q(client__in=user_clients) | 
                models.Q(is_global=True)
            ).distinct()
        
        client_id = self.request.query_params.get('client')
        if client_id:
            # Return groups owned by this client OR global groups
            queryset = queryset.filter(
                models.Q(client_id=client_id) |
                models.Q(is_global=True)
            ).distinct()
            
        return queryset
    
    def perform_create(self, serializer):
        user = self.request.user
        client = serializer.validated_data.get('client')
        is_global = serializer.validated_data.get('is_global', False)
        
        # Ensure client is valid for user
        if not user.is_staff and client not in user.corporate_clients.all():
            raise PermissionDenied("You do not have access to this client.")
        
        # Only staff/admin can create global rule groups
        if is_global and not user.is_staff:
            raise PermissionDenied("Only administrators can create global rule groups.")
        
        # Auto-set created_by to current user
        serializer.save(created_by=user)

    def perform_update(self, serializer):
        user = self.request.user
        is_global = serializer.validated_data.get('is_global')
        
        # Only staff/admin can set is_global to True
        if is_global and not user.is_staff:
            raise PermissionDenied("Only administrators can make rule groups global.")
        
        serializer.save()

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        # Only allow deletion if the user has access to the owning client
        if not request.user.is_staff and instance.client not in request.user.corporate_clients.all():
            raise PermissionDenied("You can only delete groups owned by your clients.")
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=['get'])
    def with_rules(self, request, pk=None):
        """Get rule group with its associated rules"""
        rule_group = self.get_object()
        serializer = RuleGroupDetailSerializer(rule_group)
        return Response(serializer.data)


class RuleViewSet(viewsets.ModelViewSet):
    serializer_class = RuleSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = Rule.objects.all()
        if not user.is_staff:
            queryset = queryset.filter(client__users=user)
        
        # Filter by group
        group_id = self.request.query_params.get('group')
        if group_id:
            queryset = queryset.filter(group_id=group_id)
            
        return queryset

    def perform_create(self, serializer):
        client = serializer.validated_data.get('client')
        group = serializer.validated_data.get('group')
        
        # Determine strict scope for ordering
        scope_filter = {'client': client, 'group': group}
        
        # Check if order is explicitly provided
        if 'order' in serializer.validated_data:
            order = serializer.validated_data['order']
            # If collision, shift existing rules
            if Rule.objects.filter(**scope_filter, order=order).exists():
                Rule.objects.filter(**scope_filter, order__gte=order).update(order=models.F('order') + 1)
        else:
            # If order not provided, append to end
            max_order_agg = Rule.objects.filter(**scope_filter).aggregate(models.Max('order'))
            max_order = max_order_agg['order__max']
            new_order = (max_order + 1) if max_order is not None else 0
            serializer.save(order=new_order)
            return

        serializer.save()

    def perform_update(self, serializer):
        instance = serializer.instance
        
        # Get new values or fallback to instance
        client = serializer.validated_data.get('client', instance.client)
        group = serializer.validated_data.get('group', instance.group)
        new_order = serializer.validated_data.get('order')
        
        if new_order is not None and new_order != instance.order:
            scope_filter = {'client': client, 'group': group}
            
            # Check for collision excluding self
            if Rule.objects.filter(**scope_filter, order=new_order).exclude(pk=instance.pk).exists():
                Rule.objects.filter(**scope_filter, order__gte=new_order).exclude(pk=instance.pk).update(order=models.F('order') + 1)
        
        serializer.save()

