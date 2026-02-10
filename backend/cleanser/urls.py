from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'review', views.ReviewViewSet, basename='review')
router.register(r'runs', views.CleanseRunViewSet, basename='cleanse-runs')

urlpatterns = [
    path('trigger/', views.trigger_cleansing, name='trigger_cleansing'),
    path('preview/', views.preview_cleansing, name='preview_cleansing'),
    path('status/<str:task_id>/', views.get_task_status, name='get_task_status'),
    path('cleanse/', views.CleanseView.as_view(), name='cleanse'),
    path('download/<int:client_id>/', views.DownloadView.as_view(), name='download'),
    path('', include(router.urls)),
]
