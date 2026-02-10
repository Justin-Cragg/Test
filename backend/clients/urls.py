from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CorporateClientViewSet, SchemeViewSet

router = DefaultRouter()
router.register(r'schemes', SchemeViewSet)
router.register(r'', CorporateClientViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
