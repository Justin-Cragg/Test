"""
Tests for Rule Group Sharing and Permissions.

This module tests:
- Admin-only global rule group creation
- Share invite workflows (create, accept, reject)
- Global rule request workflows (create, approve, reject)
- Permission enforcement for non-admin users
"""
import pytest
from django.urls import reverse
from rest_framework import status
from django.contrib.auth import get_user_model

from rules.models import RuleGroup, Rule, RuleGroupShareInvite, GlobalRuleRequest
from clients.models import CorporateClient

User = get_user_model()


# ============================================================================
# ADMIN-ONLY GLOBAL RULE GROUPS
# ============================================================================

class TestAdminOnlyGlobalRules:
    """Tests for restricting global rule creation to admins only."""
    
    def test_staff_can_create_global_rule_group(self, staff_client, corporate_client):
        """Test that staff users can create global rule groups."""
        url = reverse('rulegroup-list')
        data = {
            'client': corporate_client.id,
            'name': 'Global Rule Group',
            'description': 'A global group',
            'is_global': True
        }
        response = staff_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['is_global'] is True
    
    def test_regular_user_cannot_create_global_rule_group(
        self, authenticated_client, corporate_client_with_user, regular_user
    ):
        """Test that regular users cannot create global rule groups."""
        url = reverse('rulegroup-list')
        data = {
            'client': corporate_client_with_user.id,
            'name': 'Try Global',
            'description': 'Attempting to create a global group',
            'is_global': True
        }
        response = authenticated_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert 'Only administrators' in str(response.data)
    
    def test_regular_user_can_create_non_global_rule_group(
        self, authenticated_client, corporate_client_with_user
    ):
        """Test that regular users can create non-global rule groups."""
        url = reverse('rulegroup-list')
        data = {
            'client': corporate_client_with_user.id,
            'name': 'My Rule Group',
            'description': 'A non-global rule group',
            'is_global': False
        }
        response = authenticated_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['is_global'] is False
    
    def test_regular_user_cannot_update_to_global(
        self, authenticated_client, corporate_client_with_user, regular_user
    ):
        """Test that regular users cannot make an existing group global."""
        # Create a non-global group
        group = RuleGroup.objects.create(
            client=corporate_client_with_user,
            name='Existing Group',
            is_global=False,
            created_by=regular_user
        )
        
        url = reverse('rulegroup-detail', kwargs={'pk': group.id})
        data = {'is_global': True}
        response = authenticated_client.patch(url, data, format='json')
        assert response.status_code == status.HTTP_403_FORBIDDEN


# ============================================================================
# SHARE INVITE TESTS
# ============================================================================

class TestShareInviteWorkflow:
    """Tests for the share invite workflow - now client-based."""
    
    @pytest.fixture
    def share_setup(self, db, staff_user, another_user, corporate_client, another_corporate_client):
        """Setup for share tests - with source and target clients."""
        # Source group in first client
        group = RuleGroup.objects.create(
            client=corporate_client,
            name='Shareable Group',
            created_by=staff_user
        )
        # Target client for sharing
        another_corporate_client.users.add(another_user)
        return {
            'group': group,
            'owner': staff_user,
            'recipient': another_user,
            'source_client': corporate_client,
            'target_client': another_corporate_client
        }
    
    def test_create_share_invite(self, staff_client, share_setup):
        """Test creating a share invite to another client."""
        url = reverse('rulegroupshareinvite-list')
        data = {
            'rule_group': share_setup['group'].id,
            'to_client': share_setup['target_client'].id
        }
        response = staff_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['status'] == 'pending'
        assert response.data['to_client'] == share_setup['target_client'].id
    
    def test_accept_share_invite(self, api_client, share_setup):
        """Test accepting a share invite clones the rule group."""
        # Create invite
        invite = RuleGroupShareInvite.objects.create(
            rule_group=share_setup['group'],
            from_user=share_setup['owner'],
            to_client=share_setup['target_client'],
            status='pending'
        )
        
        # Accept as user of target client
        api_client.force_authenticate(user=share_setup['recipient'])
        url = reverse('rulegroupshareinvite-accept', kwargs={'pk': invite.id})
        response = api_client.post(url)
        assert response.status_code == status.HTTP_200_OK
        
        # Verify a NEW group was created for target client
        invite.refresh_from_db()
        assert invite.status == 'accepted'
        assert invite.cloned_rule_group is not None
        assert invite.cloned_rule_group.client == share_setup['target_client']
        assert invite.cloned_rule_group.name == share_setup['group'].name
    
    def test_reject_share_invite(self, api_client, share_setup):
        """Test rejecting a share invite."""
        invite = RuleGroupShareInvite.objects.create(
            rule_group=share_setup['group'],
            from_user=share_setup['owner'],
            to_client=share_setup['target_client'],
            status='pending'
        )
        
        api_client.force_authenticate(user=share_setup['recipient'])
        url = reverse('rulegroupshareinvite-reject', kwargs={'pk': invite.id})
        response = api_client.post(url)
        assert response.status_code == status.HTTP_200_OK
        
        invite.refresh_from_db()
        assert invite.status == 'rejected'
        # No cloned group should exist
        assert invite.cloned_rule_group is None
    
    def test_cannot_accept_others_invite(self, api_client, share_setup, regular_user):
        """Test that you cannot accept an invite to a client you're not assigned to."""
        invite = RuleGroupShareInvite.objects.create(
            rule_group=share_setup['group'],
            from_user=share_setup['owner'],
            to_client=share_setup['target_client'],
            status='pending'
        )
        
        # Try to accept as user NOT assigned to target client
        api_client.force_authenticate(user=regular_user)
        url = reverse('rulegroupshareinvite-accept', kwargs={'pk': invite.id})
        response = api_client.post(url)
        # 403 or 404 depending on visibility
        assert response.status_code in [status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND]
    
    def test_list_pending_invites(self, api_client, share_setup):
        """Test listing pending invites for user's clients."""
        RuleGroupShareInvite.objects.create(
            rule_group=share_setup['group'],
            from_user=share_setup['owner'],
            to_client=share_setup['target_client'],
            status='pending'
        )
        
        api_client.force_authenticate(user=share_setup['recipient'])
        url = reverse('rulegroupshareinvite-pending')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1


# ============================================================================
# GLOBAL RULE REQUEST TESTS
# ============================================================================

class TestGlobalRuleRequestWorkflow:
    """Tests for the global rule request workflow."""
    
    @pytest.fixture
    def request_setup(self, db, regular_user, staff_user, corporate_client_with_user):
        """Setup for global request tests."""
        group = RuleGroup.objects.create(
            client=corporate_client_with_user,
            name='Requestable Group',
            is_global=False,
            created_by=regular_user
        )
        return {
            'group': group,
            'requester': regular_user,
            'admin': staff_user,
            'client': corporate_client_with_user
        }
    
    def test_create_global_request(self, authenticated_client, request_setup):
        """Test user can request their rule group become global."""
        url = reverse('globalrulerequest-list')
        data = {
            'rule_group': request_setup['group'].id,
            'request_notes': 'Please make this global for all users.'
        }
        response = authenticated_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['status'] == 'pending'
    
    def test_admin_can_list_pending_requests(self, staff_client, request_setup):
        """Test admin can see pending global requests."""
        GlobalRuleRequest.objects.create(
            rule_group=request_setup['group'],
            requested_by=request_setup['requester'],
            status='pending'
        )
        
        url = reverse('globalrulerequest-pending')
        response = staff_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 1
    
    def test_admin_approve_global_request(self, staff_client, request_setup):
        """Test admin can approve a global request."""
        req = GlobalRuleRequest.objects.create(
            rule_group=request_setup['group'],
            requested_by=request_setup['requester'],
            status='pending'
        )
        
        url = reverse('globalrulerequest-approve', kwargs={'pk': req.id})
        response = staff_client.post(url, {'notes': 'Approved!'})
        assert response.status_code == status.HTTP_200_OK
        
        # Verify group is now global
        request_setup['group'].refresh_from_db()
        assert request_setup['group'].is_global is True
        
        req.refresh_from_db()
        assert req.status == 'approved'
    
    def test_admin_reject_global_request(self, staff_client, request_setup):
        """Test admin can reject a global request."""
        req = GlobalRuleRequest.objects.create(
            rule_group=request_setup['group'],
            requested_by=request_setup['requester'],
            status='pending'
        )
        
        url = reverse('globalrulerequest-reject', kwargs={'pk': req.id})
        response = staff_client.post(url, {'notes': 'Not appropriate for global use.'})
        assert response.status_code == status.HTTP_200_OK
        
        # Verify group is NOT global
        request_setup['group'].refresh_from_db()
        assert request_setup['group'].is_global is False
        
        req.refresh_from_db()
        assert req.status == 'rejected'
    
    def test_regular_user_cannot_approve(self, authenticated_client, request_setup):
        """Test that non-admin users cannot approve global requests."""
        req = GlobalRuleRequest.objects.create(
            rule_group=request_setup['group'],
            requested_by=request_setup['requester'],
            status='pending'
        )
        
        url = reverse('globalrulerequest-approve', kwargs={'pk': req.id})
        response = authenticated_client.post(url)
        assert response.status_code == status.HTTP_403_FORBIDDEN


# ============================================================================
# VISIBILITY TESTS
# ============================================================================

class TestRuleGroupVisibility:
    """Tests for rule group visibility based on permissions."""
    
    def test_user_sees_own_client_groups(self, authenticated_client, corporate_client_with_user, regular_user):
        """Test user can see rule groups for their clients."""
        group = RuleGroup.objects.create(
            client=corporate_client_with_user,
            name='My Client Group',
            created_by=regular_user
        )
        
        url = reverse('rulegroup-list')
        response = authenticated_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        group_ids = [g['id'] for g in response.data]
        assert group.id in group_ids
    
    def test_user_sees_all_client_groups(self, api_client, corporate_client_with_user, staff_user, another_user):
        """Test user can see all rule groups for a client they're assigned to, even if created by others."""
        # Create group in user's client but by a different user
        group = RuleGroup.objects.create(
            client=corporate_client_with_user,
            name='Other User Group',
            created_by=staff_user
        )
        
        # Authenticate as the regular user who is also assigned to this client
        another_user_assigned = another_user
        corporate_client_with_user.users.add(another_user_assigned)
        
        api_client.force_authenticate(user=another_user_assigned)
        url = reverse('rulegroup-list')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        group_ids = [g['id'] for g in response.data]
        assert group.id in group_ids
    
    def test_user_sees_global_groups(self, authenticated_client, corporate_client, staff_user):
        """Test user can see global groups."""
        group = RuleGroup.objects.create(
            client=corporate_client,
            name='Global Group',
            is_global=True,
            created_by=staff_user
        )
        
        url = reverse('rulegroup-list')
        response = authenticated_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        group_ids = [g['id'] for g in response.data]
        assert group.id in group_ids
    
    def test_user_cannot_see_others_private_groups(self, api_client, corporate_client, staff_user, another_user):
        """Test user cannot see other clients' non-shared, non-global groups."""
        group = RuleGroup.objects.create(
            client=corporate_client,
            name='Private Group',
            is_global=False,
            created_by=staff_user
        )
        
        # another_user is not associated with corporate_client and not shared
        api_client.force_authenticate(user=another_user)
        url = reverse('rulegroup-list')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        group_ids = [g['id'] for g in response.data]
        assert group.id not in group_ids


# ============================================================================
# CREATED_BY FIELD TESTS
# ============================================================================

class TestCreatedByField:
    """Tests for the created_by field auto-population."""
    
    def test_created_by_auto_populated(self, authenticated_client, corporate_client_with_user, regular_user):
        """Test that created_by is automatically set to the creating user."""
        url = reverse('rulegroup-list')
        data = {
            'client': corporate_client_with_user.id,
            'name': 'Auto Creator Test',
            'description': 'Testing auto-populated created_by'
        }
        response = authenticated_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        
        group = RuleGroup.objects.get(id=response.data['id'])
        assert group.created_by == regular_user
    
    def test_created_by_read_only(self, authenticated_client, corporate_client_with_user, regular_user, staff_user):
        """Test that created_by cannot be overwritten by the client."""
        url = reverse('rulegroup-list')
        data = {
            'client': corporate_client_with_user.id,
            'name': 'Read Only Creator Test',
            'description': 'Testing read-only created_by field',
            'created_by': staff_user.id  # Try to set to someone else
        }
        response = authenticated_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        
        group = RuleGroup.objects.get(id=response.data['id'])
        # Should be the authenticated user, not the one in the request
        assert group.created_by == regular_user
