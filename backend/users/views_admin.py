"""
Admin utilities endpoints for system maintenance.
"""
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth import get_user_model

User = get_user_model()


class ActivateInactiveUsersView(APIView):
    """
    Admin-only endpoint to activate all inactive users.
    Useful for fixing user access issues without redeploying.
    
    GET - Check how many inactive users exist
    POST - Activate all inactive users
    """
    permission_classes = [permissions.IsAdminUser]
    
    def get(self, request):
        """Check status of inactive users."""
        inactive_count = User.objects.filter(is_active=False).count()
        active_count = User.objects.filter(is_active=True).count()
        
        return Response({
            'status': 'ok',
            'active_users': active_count,
            'inactive_users': inactive_count,
            'message': f'{inactive_count} inactive user(s) found' if inactive_count > 0 else 'All users are active'
        })
    
    def post(self, request):
        """Activate all inactive users."""
        inactive_users = User.objects.filter(is_active=False)
        count = inactive_users.count()
        
        if count == 0:
            return Response({
                'status': 'success',
                'message': 'All users are already active',
                'activated_count': 0
            })
        
        # Store user data before activation
        users_data = [
            {
                'id': user.id,
                'username': user.username,
                'email': user.email
            }
            for user in inactive_users
        ]
        
        # Activate all inactive users
        for user in inactive_users:
            user.is_active = True
            user.save()
        
        return Response({
            'status': 'success',
            'message': f'Successfully activated {count} user(s)',
            'activated_count': count,
            'users': users_data
        }, status=status.HTTP_200_OK)
