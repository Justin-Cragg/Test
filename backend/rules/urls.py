from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .interface.views import RuleViewSet, RuleGroupViewSet
from .interface.sharing_views import RuleGroupShareInviteViewSet, GlobalRuleRequestViewSet
from .interface.scheduled_cleanse_views import ScheduledCleanseViewSet, ScheduledCleanseRunViewSet

router = DefaultRouter()
router.register(r'rules', RuleViewSet, basename='rule')
router.register(r'rule_groups', RuleGroupViewSet, basename='rulegroup')
router.register(r'share_invites', RuleGroupShareInviteViewSet, basename='rulegroupshareinvite')
router.register(r'global_requests', GlobalRuleRequestViewSet, basename='globalrulerequest')
router.register(r'scheduled_cleanses', ScheduledCleanseViewSet, basename='scheduledcleanse')
router.register(r'scheduled_cleanse_runs', ScheduledCleanseRunViewSet, basename='scheduledcleanserun')

urlpatterns = [
    path('', include(router.urls)),
]
