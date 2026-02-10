"""
Sharing views for the Rules module.
Provides ViewSets for rule group sharing and global rule requests.
"""
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.db import models

from ..data.models import Rule, RuleGroup
from ..data.sharing_models import RuleGroupShareInvite, GlobalRuleRequest
from .serializers import RuleGroupShareInviteSerializer, GlobalRuleRequestSerializer

User = get_user_model()


class IsAdminUser(permissions.BasePermission):
    """Permission class for admin-only actions"""
    def has_permission(self, request, view):
        return request.user and request.user.is_staff


class RuleGroupShareInviteViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing rule group share invites.
    
    - Users can create invites to share rule groups with other clients
    - Users assigned to target client can accept/reject invites
    - Accepting clones the rule group to the target client
    """
    serializer_class = RuleGroupShareInviteSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        
        if user.is_staff:
            return RuleGroupShareInvite.objects.all()
        
        # Users see invites they sent or for clients they're assigned to
        user_clients = user.corporate_clients.all()
        return RuleGroupShareInvite.objects.filter(
            models.Q(from_user=user) | 
            models.Q(to_client__in=user_clients)
        )
    
    def perform_create(self, serializer):
        user = self.request.user
        rule_group = serializer.validated_data.get('rule_group')
        to_client = serializer.validated_data.get('to_client')
        
        # Check user has access to the rule group (owns client or is admin)
        user_clients = user.corporate_clients.all()
        if not user.is_staff and rule_group.client not in user_clients:
            raise PermissionDenied("You do not have access to this rule group.")
        
        # Can't share with the same client
        if rule_group.client == to_client:
            raise PermissionDenied("Cannot share a rule group with its own client.")
        
        serializer.save(
            from_user=user,
            status='pending'
        )
    
    @action(detail=True, methods=['post'])
    def accept(self, request, pk=None):
        """Accept a share invite - clones rule group to target client"""
        invite = self.get_object()
        
        # Only users assigned to target client can accept
        if invite.to_client not in request.user.corporate_clients.all() and not request.user.is_staff:
            raise PermissionDenied("Only users assigned to the target client can accept this invite.")
        
        if invite.status != 'pending':
            return Response(
                {"error": f"Invite is already {invite.status}."}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Clone the rule group to the target client
        original_group = invite.rule_group
        
        # Create new rule group for target client
        new_group = RuleGroup.objects.create(
            client=invite.to_client,
            created_by=request.user,
            name=original_group.name,
            description=original_group.description,
            is_active=original_group.is_active,
            is_global=False  # Cloned groups are not global
        )
        
        # Clone all rules from original group
        for rule in original_group.rules.all():
            Rule.objects.create(
                client=invite.to_client,
                group=new_group,
                name=rule.name,
                description=rule.description,
                rule_type=rule.rule_type,
                conditions=rule.conditions,
                ai_prompt=rule.ai_prompt,
                action=rule.action,
                order=rule.order,
                is_active=rule.is_active
            )
        
        # Update invite status
        invite.status = 'accepted'
        invite.accepted_by = request.user
        invite.cloned_rule_group = new_group
        invite.save()
        
        return Response({
            "message": f"Rule group '{new_group.name}' has been cloned to {invite.to_client.name}.",
            "rule_group_id": new_group.id
        })
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject a share invite"""
        invite = self.get_object()
        
        # Only users assigned to target client can reject
        if invite.to_client not in request.user.corporate_clients.all() and not request.user.is_staff:
            raise PermissionDenied("Only users assigned to the target client can reject this invite.")
        
        if invite.status != 'pending':
            return Response(
                {"error": f"Invite is already {invite.status}."}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        invite.status = 'rejected'
        invite.save()
        
        return Response({"message": "Invite rejected."})
    
    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Get pending invites for the current user's clients"""
        user_clients = request.user.corporate_clients.all()
        invites = RuleGroupShareInvite.objects.filter(
            to_client__in=user_clients,
            status='pending'
        )
        serializer = self.get_serializer(invites, many=True)
        return Response(serializer.data)


class GlobalRuleRequestViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing global rule requests.
    
    - Users can request their rule groups become global
    - Admins can approve/reject requests
    - Approved requests make the rule group globally visible
    """
    serializer_class = GlobalRuleRequestSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        
        if user.is_staff:
            return GlobalRuleRequest.objects.all()
        
        # Non-admins see only their own requests
        return GlobalRuleRequest.objects.filter(requested_by=user)
    
    def perform_create(self, serializer):
        user = self.request.user
        rule_group = serializer.validated_data.get('rule_group')
        
        # Check user has access to the rule group
        user_clients = user.corporate_clients.all()
        if not user.is_staff and rule_group.client not in user_clients:
            raise PermissionDenied("You do not have access to this rule group.")
        
        # Check rule group is not already global
        if rule_group.is_global:
            raise PermissionDenied("This rule group is already global.")
        
        serializer.save(
            requested_by=user,
            status='pending'
        )
    
    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def approve(self, request, pk=None):
        """Approve a global rule request - makes the rule group global"""
        global_request = self.get_object()
        
        if global_request.status != 'pending':
            return Response(
                {"error": f"Request is already {global_request.status}."}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Make the rule group global
        global_request.rule_group.is_global = True
        global_request.rule_group.save()
        
        # Update request status
        global_request.status = 'approved'
        global_request.reviewed_by = request.user
        global_request.reviewed_at = timezone.now()
        global_request.review_notes = request.data.get('notes', '')
        global_request.save()
        
        return Response({
            "message": "Request approved. Rule group is now global.",
            "rule_group_id": global_request.rule_group.id
        })
    
    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def reject(self, request, pk=None):
        """Reject a global rule request"""
        global_request = self.get_object()
        
        if global_request.status != 'pending':
            return Response(
                {"error": f"Request is already {global_request.status}."}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        global_request.status = 'rejected'
        global_request.reviewed_by = request.user
        global_request.reviewed_at = timezone.now()
        global_request.review_notes = request.data.get('notes', '')
        global_request.save()
        
        return Response({"message": "Request rejected."})
    
    @action(detail=False, methods=['get'], permission_classes=[IsAdminUser])
    def pending(self, request):
        """Get all pending global rule requests (admin only)"""
        requests = GlobalRuleRequest.objects.filter(status='pending')
        serializer = self.get_serializer(requests, many=True)
        return Response(serializer.data)
