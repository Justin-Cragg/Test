from rest_framework import viewsets, permissions, filters, pagination
from django.contrib.auth import get_user_model
from .serializers import AdminUserSerializer

User = get_user_model()

class StandardResultsSetPagination(pagination.PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100

class UserViewSet(viewsets.ModelViewSet):
    """Admin-only viewset for user management.
    Uses AdminUserSerializer which allows is_staff/is_superuser writes.
    """
    queryset = User.objects.all().order_by('username')
    serializer_class = AdminUserSerializer
    permission_classes = [permissions.IsAdminUser]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['username', 'email']
    ordering_fields = ['username', 'email', 'is_staff']
