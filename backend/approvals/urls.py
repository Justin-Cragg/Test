"""
URL configuration for the Approvals module.
"""
from django.urls import path
from .views import (
    ApprovalPeriodsListView,
    ApprovalPeriodDetailView,
    LockPeriodView,
    UnlockPeriodView,
    SubmitPeriodView,
    ApprovePeriodView,
    ApprovalDashboardView,
    ApprovalSubmissionsListView,
    CheckPeriodLockedView,
    BatchLockPeriodsView,
    BatchApprovePeriodsView
)

urlpatterns = [
    # Approval periods CRUD
    path('periods/', ApprovalPeriodsListView.as_view(), name='approval-periods-list'),
    path('periods/<int:period_id>/', ApprovalPeriodDetailView.as_view(), name='approval-period-detail'),
    path('periods/<int:period_id>/submissions/', ApprovalSubmissionsListView.as_view(), name='approval-submissions-list'),
    
    # Period actions
    path('lock/', LockPeriodView.as_view(), name='approval-lock'),
    path('unlock/', UnlockPeriodView.as_view(), name='approval-unlock'),
    path('submit/', SubmitPeriodView.as_view(), name='approval-submit'),
    path('approve/', ApprovePeriodView.as_view(), name='approval-approve'),
    
    # Batch operations
    path('batch-lock/', BatchLockPeriodsView.as_view(), name='approval-batch-lock'),
    path('batch-approve/', BatchApprovePeriodsView.as_view(), name='approval-batch-approve'),
    
    # Dashboard and utilities
    path('dashboard/', ApprovalDashboardView.as_view(), name='approval-dashboard'),
    path('check-locked/', CheckPeriodLockedView.as_view(), name='approval-check-locked'),
]
