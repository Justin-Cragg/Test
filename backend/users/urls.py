from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import UserViewSet
from .views_admin import ActivateInactiveUsersView

router = DefaultRouter()
router.register(r'', UserViewSet, basename='user')

urlpatterns = [
    path('', include(router.urls)),
    path('admin/activate-inactive/', ActivateInactiveUsersView.as_view(), name='activate-inactive-users'),
]
