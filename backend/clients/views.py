from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import CorporateClient, Scheme
from .serializers import CorporateClientSerializer, CorporateClientMinimalSerializer, SchemeSerializer

class IsAdminOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return request.user and request.user.is_authenticated
        return request.user and request.user.is_staff

class CorporateClientViewSet(viewsets.ModelViewSet):
    queryset = CorporateClient.objects.all()
    serializer_class = CorporateClientSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return CorporateClient.objects.all()
        # Non-admin users only see their assigned clients
        return CorporateClient.objects.filter(users=user)

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def for_sharing(self, request):
        """
        Return all clients for sharing purposes (minimal data only).
        SECURITY: Uses CorporateClientMinimalSerializer to only expose id and name,
        preventing data leakage of full client details to non-staff users.
        """
        clients = CorporateClient.objects.all()
        serializer = CorporateClientMinimalSerializer(clients, many=True)
        return Response(serializer.data)

class SchemeViewSet(viewsets.ModelViewSet):
    queryset = Scheme.objects.all()
    serializer_class = SchemeSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Scheme.objects.all()
        # Only show schemes for clients the user is assigned to
        return Scheme.objects.filter(client__users=user)
