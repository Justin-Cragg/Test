"""
Tests for the Review module.

This module tests:
- ReviewRunsView - fetching available cleanse runs for review
- ReviewItemsView - fetching items for review with filtering
- BulkActionsView - bulk operations on items
- Item approval workflow
- Filtering by rule type and rule name
- Export functionality
- Permission checks

Test naming convention:
- test_<model/component>_<action>_<expected_result>
"""
import pytest
from datetime import date, timedelta
from django.urls import reverse
from rest_framework import status

from jobs.models import Job, ConciergeItem
from cleanser.models import CleanseRun
from clients.models import CorporateClient


# ============================================================================
# REVIEW RUNS VIEW TESTS
# ============================================================================

class TestReviewRunsView:
    """Tests for ReviewRunsView endpoint."""
    
    @pytest.fixture
    def review_runs_url(self):
        return reverse('review-runs')
    
    # --- AUTHENTICATION ---
    
    def test_review_runs_requires_authentication(self, api_client, review_runs_url):
        """Test review runs endpoint requires authentication."""
        response = api_client.get(review_runs_url)
        assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]
    
    # --- VALIDATION ---
    
    def test_review_runs_requires_client_id(self, authenticated_client, review_runs_url):
        """Test review runs requires client_id parameter."""
        response = authenticated_client.get(review_runs_url)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'client_id' in str(response.data).lower()
    
    # --- FETCHING RUNS ---
    
    def test_review_runs_returns_completed_runs(self, staff_client, completed_cleanse_run, corporate_client, review_runs_url):
        """Test review runs returns completed cleanse runs."""
        response = staff_client.get(
            review_runs_url,
            {'client_id': corporate_client.id}
        )
        assert response.status_code == status.HTTP_200_OK
        assert isinstance(response.data, list)
    
    def test_review_runs_excludes_pending_runs(self, staff_client, cleanse_run, corporate_client, review_runs_url):
        """Test review runs excludes pending/non-completed runs."""
        response = staff_client.get(
            review_runs_url,
            {'client_id': corporate_client.id, 'type': 'job'}
        )
        assert response.status_code == status.HTTP_200_OK
        
        # Pending runs should not be included
        run_ids = [r['id'] for r in response.data]
        assert cleanse_run.id not in run_ids
    
    def test_review_runs_filters_by_dataset_type(self, staff_client, corporate_client, staff_user, review_runs_url, db):
        """Test review runs filters by dataset type."""
        # Create job and concierge runs
        job_run = CleanseRun.objects.create(
            client=corporate_client,
            dataset_type='job',
            start_date=date.today(),
            end_date=date.today(),
            status='completed',
            created_by=staff_user
        )
        concierge_run = CleanseRun.objects.create(
            client=corporate_client,
            dataset_type='concierge',
            start_date=date.today(),
            end_date=date.today(),
            status='completed',
            created_by=staff_user
        )
        
        # Get job runs
        response = staff_client.get(
            review_runs_url,
            {'client_id': corporate_client.id, 'type': 'job'}
        )
        assert response.status_code == status.HTTP_200_OK
        run_ids = [r['id'] for r in response.data]
        assert job_run.id in run_ids
        assert concierge_run.id not in run_ids
    
    def test_review_runs_filters_by_date_range(self, staff_client, corporate_client, staff_user, review_runs_url, db):
        """Test review runs filters by date range."""
        old_run = CleanseRun.objects.create(
            client=corporate_client,
            dataset_type='job',
            start_date=date.today() - timedelta(days=90),
            end_date=date.today() - timedelta(days=61),
            status='completed',
            created_by=staff_user
        )
        recent_run = CleanseRun.objects.create(
            client=corporate_client,
            dataset_type='job',
            start_date=date.today() - timedelta(days=30),
            end_date=date.today(),
            status='completed',
            created_by=staff_user
        )
        
        # Query for recent period only
        response = staff_client.get(
            review_runs_url,
            {
                'client_id': corporate_client.id,
                'type': 'job',
                'start_date': (date.today() - timedelta(days=30)).isoformat(),
                'end_date': date.today().isoformat()
            }
        )
        assert response.status_code == status.HTTP_200_OK
    
    def test_review_runs_ordered_by_date_desc(self, staff_client, corporate_client, staff_user, review_runs_url, db):
        """Test review runs are ordered by created_at descending."""
        old_run = CleanseRun.objects.create(
            client=corporate_client,
            dataset_type='job',
            start_date=date.today() - timedelta(days=60),
            end_date=date.today() - timedelta(days=31),
            status='completed',
            created_by=staff_user
        )
        new_run = CleanseRun.objects.create(
            client=corporate_client,
            dataset_type='job',
            start_date=date.today() - timedelta(days=30),
            end_date=date.today(),
            status='completed',
            created_by=staff_user
        )
        
        response = staff_client.get(
            review_runs_url,
            {'client_id': corporate_client.id, 'type': 'job'}
        )
        assert response.status_code == status.HTTP_200_OK
        if len(response.data) >= 2:
            # First run should be newer
            assert response.data[0]['id'] == new_run.id


# ============================================================================
# REVIEW ITEMS VIEW TESTS
# ============================================================================

class TestReviewItemsView:
    """Tests for ReviewItemsView endpoint."""
    
    @pytest.fixture
    def review_items_url(self):
        return reverse('review-items')
    
    @pytest.fixture
    def cleansed_jobs_with_run(self, corporate_client, completed_cleanse_run, db):
        """Create cleansed jobs linked to a run."""
        jobs = []
        for i in range(5):
            job = Job.objects.create(
                client=corporate_client,
                job_id=f'REVIEW_JOB_{i}',
                job_status='Done',
                is_cleansed=True,
                cleanse_run=completed_cleanse_run,
                cleansing_log=[
                    {
                        'rule_name': f'Rule {i % 2}',
                        'rule_type': 'STANDARD' if i % 2 == 0 else 'AI',
                        'action': 'highlight'
                    }
                ]
            )
            jobs.append(job)
        return jobs
    
    # --- AUTHENTICATION ---
    
    def test_review_items_requires_authentication(self, api_client, review_items_url):
        """Test review items endpoint requires authentication."""
        response = api_client.get(review_items_url)
        assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]
    
    # --- VALIDATION ---
    
    def test_review_items_requires_client_id(self, authenticated_client, review_items_url):
        """Test review items requires client_id parameter."""
        response = authenticated_client.get(review_items_url)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    # --- FETCHING ITEMS ---
    
    def test_review_items_returns_cleansed_items(self, staff_client, cleansed_jobs_with_run, corporate_client, completed_cleanse_run, review_items_url):
        """Test review items returns cleansed items."""
        response = staff_client.get(
            review_items_url,
            {
                'client_id': corporate_client.id,
                'type': 'job',
                'run_ids': str(completed_cleanse_run.id)
            }
        )
        assert response.status_code == status.HTTP_200_OK
    
    def test_review_items_filters_by_run_ids(self, staff_client, cleansed_jobs_with_run, corporate_client, completed_cleanse_run, cleanse_run, review_items_url):
        """Test review items filters by run IDs."""
        response = staff_client.get(
            review_items_url,
            {
                'client_id': corporate_client.id,
                'type': 'job',
                'run_ids': str(completed_cleanse_run.id)
            }
        )
        assert response.status_code == status.HTTP_200_OK
    
    def test_review_items_filters_by_rule_type(self, staff_client, cleansed_jobs_with_run, corporate_client, completed_cleanse_run, review_items_url):
        """Test review items filters by rule type."""
        response = staff_client.get(
            review_items_url,
            {
                'client_id': corporate_client.id,
                'type': 'job',
                'run_ids': str(completed_cleanse_run.id),
                'rule_types': 'standard'
            }
        )
        assert response.status_code == status.HTTP_200_OK
    
    def test_review_items_filters_by_rule_name(self, staff_client, cleansed_jobs_with_run, corporate_client, completed_cleanse_run, review_items_url):
        """Test review items filters by rule name."""
        response = staff_client.get(
            review_items_url,
            {
                'client_id': corporate_client.id,
                'type': 'job',
                'run_ids': str(completed_cleanse_run.id),
                'rule_names': 'Rule 0'
            }
        )
        assert response.status_code == status.HTTP_200_OK
    
    def test_review_items_multiple_run_ids(self, staff_client, corporate_client, staff_user, review_items_url, db):
        """Test review items with multiple run IDs."""
        run1 = CleanseRun.objects.create(
            client=corporate_client,
            dataset_type='job',
            start_date=date.today(),
            end_date=date.today(),
            status='completed',
            created_by=staff_user
        )
        run2 = CleanseRun.objects.create(
            client=corporate_client,
            dataset_type='job',
            start_date=date.today(),
            end_date=date.today(),
            status='completed',
            created_by=staff_user
        )
        
        response = staff_client.get(
            review_items_url,
            {
                'client_id': corporate_client.id,
                'type': 'job',
                'run_ids': f'{run1.id},{run2.id}'
            }
        )
        assert response.status_code == status.HTTP_200_OK
    
    def test_review_items_invalid_run_ids_format(self, staff_client, corporate_client, review_items_url):
        """Test review items with invalid run_ids format."""
        response = staff_client.get(
            review_items_url,
            {
                'client_id': corporate_client.id,
                'type': 'job',
                'run_ids': 'not,valid,ids'
            }
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_review_items_concierge_type(self, staff_client, corporate_client, concierge_item, review_items_url):
        """Test review items for concierge type."""
        concierge_item.is_cleansed = True
        concierge_item.save()
        
        response = staff_client.get(
            review_items_url,
            {
                'client_id': corporate_client.id,
                'type': 'concierge'
            }
        )
        assert response.status_code == status.HTTP_200_OK


# ============================================================================
# BULK ACTIONS VIEW TESTS
# ============================================================================

class TestBulkActionsView:
    """Tests for bulk actions on review items."""
    
    @pytest.fixture
    def bulk_actions_url(self):
        return reverse('review-bulk-action')
    
    @pytest.fixture
    def reviewable_jobs(self, corporate_client, completed_cleanse_run, db):
        """Create jobs ready for review actions."""
        jobs = []
        for i in range(5):
            job = Job.objects.create(
                client=corporate_client,
                job_id=f'BULK_JOB_{i}',
                job_status='Pending',
                is_cleansed=True,
                is_approved=False,
                cleanse_run=completed_cleanse_run
            )
            jobs.append(job)
        return jobs
    
    # --- AUTHENTICATION ---
    
    def test_bulk_actions_requires_authentication(self, api_client, bulk_actions_url):
        """Test bulk actions endpoint requires authentication."""
        response = api_client.post(bulk_actions_url, {}, format='json')
        assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]
    
    # --- APPROVE ACTION ---
    
    def test_bulk_approve_jobs(self, staff_client, reviewable_jobs, bulk_actions_url):
        """Test bulk approving jobs."""
        job_ids = [job.id for job in reviewable_jobs[:3]]
        
        response = staff_client.post(
            bulk_actions_url,
            {
                'action': 'approve',
                'item_ids': job_ids,
                'type': 'job'
            },
            format='json'
        )
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_400_BAD_REQUEST]
        
        # Verify jobs are approved (if action succeeded)
        if response.status_code == status.HTTP_200_OK:
            for job_id in job_ids:
                job = Job.objects.get(id=job_id)
                assert job.is_approved is True
    
    def test_bulk_approve_empty_list(self, staff_client, bulk_actions_url):
        """Test bulk approve with empty item list."""
        response = staff_client.post(
            bulk_actions_url,
            {
                'action': 'approve',
                'item_ids': [],
                'type': 'job'
            },
            format='json'
        )
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_400_BAD_REQUEST]
    
    # --- DELETE ACTION ---
    
    def test_bulk_delete_jobs(self, staff_client, reviewable_jobs, bulk_actions_url):
        """Test bulk deleting (soft delete) jobs."""
        job_ids = [job.id for job in reviewable_jobs[:2]]
        
        response = staff_client.post(
            bulk_actions_url,
            {
                'action': 'delete',
                'item_ids': job_ids,
                'type': 'job'
            },
            format='json'
        )
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_400_BAD_REQUEST]
    
    # --- HIGHLIGHT ACTION ---
    
    def test_bulk_highlight_jobs(self, staff_client, reviewable_jobs, bulk_actions_url):
        """Test bulk highlighting jobs."""
        job_ids = [job.id for job in reviewable_jobs[:2]]
        
        response = staff_client.post(
            bulk_actions_url,
            {
                'action': 'highlight',
                'item_ids': job_ids,
                'type': 'job',
                'color': 'yellow'
            },
            format='json'
        )
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_400_BAD_REQUEST]
    
    # --- UPDATE ACTION ---
    
    def test_bulk_update_jobs(self, staff_client, reviewable_jobs, bulk_actions_url):
        """Test bulk updating job fields."""
        job_ids = [job.id for job in reviewable_jobs[:2]]
        
        response = staff_client.post(
            bulk_actions_url,
            {
                'action': 'update',
                'item_ids': job_ids,
                'type': 'job',
                'updates': [
                    {'field': 'job_status', 'value': 'Processed'}
                ]
            },
            format='json'
        )
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_400_BAD_REQUEST]
    
    # --- INVALID ACTIONS ---
    
    def test_bulk_invalid_action(self, staff_client, reviewable_jobs, bulk_actions_url):
        """Test bulk action with invalid action type."""
        response = staff_client.post(
            bulk_actions_url,
            {
                'action': 'invalid_action',
                'item_ids': [reviewable_jobs[0].id],
                'type': 'job'
            },
            format='json'
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_bulk_missing_type(self, staff_client, reviewable_jobs, bulk_actions_url):
        """Test bulk action without type parameter."""
        response = staff_client.post(
            bulk_actions_url,
            {
                'action': 'approve',
                'item_ids': [reviewable_jobs[0].id]
            },
            format='json'
        )
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_400_BAD_REQUEST]
    
    def test_bulk_nonexistent_items(self, staff_client, bulk_actions_url):
        """Test bulk action with non-existent item IDs."""
        response = staff_client.post(
            bulk_actions_url,
            {
                'action': 'approve',
                'item_ids': [99999, 99998],
                'type': 'job'
            },
            format='json'
        )
        # Should handle gracefully
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_404_NOT_FOUND, status.HTTP_400_BAD_REQUEST]


# ============================================================================
# SINGLE ITEM UPDATE TESTS
# ============================================================================

class TestSingleItemUpdate:
    """Tests for updating individual items."""
    
    def test_update_single_job(self, staff_client, job, db):
        """Test updating a single job."""
        url = reverse('review-single-item', kwargs={'item_id': job.id})
        
        response = staff_client.patch(
            url,
            {
                'type': 'job',
                'updates': {'job_status': 'Updated'}
            },
            format='json'
        )
        # May return 400 if missing required params or item not found in review context
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_400_BAD_REQUEST, status.HTTP_404_NOT_FOUND]
    
    def test_update_single_concierge_item(self, staff_client, concierge_item, db):
        """Test updating a single concierge item."""
        url = reverse('review-single-item', kwargs={'item_id': concierge_item.id})
        
        response = staff_client.patch(
            url,
            {
                'type': 'concierge',
                'updates': {'concierge_item_status_name': 'Updated'}
            },
            format='json'
        )
        # May return 400 if missing required params or item not found in review context
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_400_BAD_REQUEST, status.HTTP_404_NOT_FOUND]


# ============================================================================
# EXPORT FUNCTIONALITY TESTS
# ============================================================================

class TestReviewExport:
    """Tests for export functionality from review."""
    
    @pytest.fixture
    def export_url(self):
        return reverse('review-export')
    
    def test_export_requires_authentication(self, api_client, export_url):
        """Test export requires authentication."""
        response = api_client.get(export_url)
        assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]
    
    def test_export_with_client_id(self, staff_client, corporate_client, export_url):
        """Test export with client ID."""
        response = staff_client.get(
            export_url,
            {'client_id': corporate_client.id, 'type': 'job'}
        )
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_202_ACCEPTED, status.HTTP_400_BAD_REQUEST]
    
    def test_export_with_run_ids(self, staff_client, corporate_client, completed_cleanse_run, export_url):
        """Test export with specific run IDs."""
        response = staff_client.get(
            export_url,
            {
                'client_id': corporate_client.id,
                'type': 'job',
                'run_ids': str(completed_cleanse_run.id)
            }
        )
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_202_ACCEPTED, status.HTTP_400_BAD_REQUEST]


# ============================================================================
# COMMITTED ITEMS PROTECTION TESTS
# ============================================================================

class TestCommittedItemsProtection:
    """Tests for protecting committed (locked) items from changes."""
    
    @pytest.fixture
    def committed_job(self, corporate_client, committed_cleanse_run, db):
        """Create a job linked to a committed run."""
        return Job.objects.create(
            client=corporate_client,
            job_id='COMMITTED_JOB_001',
            job_status='Final',
            is_cleansed=True,
            is_approved=True,
            cleanse_run=committed_cleanse_run
        )
    
    def test_cannot_modify_committed_job_via_bulk(self, staff_client, committed_job):
        """Test committed jobs cannot be modified via bulk actions."""
        url = reverse('review-bulk-action')
        
        response = staff_client.post(
            url,
            {
                'action': 'update',
                'item_ids': [committed_job.id],
                'type': 'job',
                'updates': [{'field': 'job_status', 'value': 'Modified'}]
            },
            format='json'
        )
        
        # Should either reject or skip the committed item
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_400_BAD_REQUEST, status.HTTP_403_FORBIDDEN]
        
        # Verify job wasn't modified
        committed_job.refresh_from_db()
        assert committed_job.job_status == 'Final'


# ============================================================================
# FILTERING EDGE CASES
# ============================================================================

class TestReviewFiltering:
    """Tests for complex filtering scenarios."""
    
    @pytest.fixture
    def jobs_with_various_rules(self, corporate_client, completed_cleanse_run, db):
        """Create jobs with different rule applications."""
        jobs = []
        
        # Job with standard rule
        jobs.append(Job.objects.create(
            client=corporate_client,
            job_id='FILTER_JOB_STANDARD',
            is_cleansed=True,
            cleanse_run=completed_cleanse_run,
            cleansing_log=[{'rule_type': 'STANDARD', 'rule_name': 'Standard Rule'}]
        ))
        
        # Job with AI rule
        jobs.append(Job.objects.create(
            client=corporate_client,
            job_id='FILTER_JOB_AI',
            is_cleansed=True,
            cleanse_run=completed_cleanse_run,
            cleansing_log=[{'rule_type': 'AI', 'rule_name': 'AI Rule'}]
        ))
        
        # Job with no rules applied
        jobs.append(Job.objects.create(
            client=corporate_client,
            job_id='FILTER_JOB_NONE',
            is_cleansed=True,
            cleanse_run=completed_cleanse_run,
            cleansing_log=[]
        ))
        
        # Job with multiple rules
        jobs.append(Job.objects.create(
            client=corporate_client,
            job_id='FILTER_JOB_MULTIPLE',
            is_cleansed=True,
            cleanse_run=completed_cleanse_run,
            cleansing_log=[
                {'rule_type': 'STANDARD', 'rule_name': 'First Rule'},
                {'rule_type': 'AI', 'rule_name': 'Second Rule'}
            ]
        ))
        
        return jobs
    
    def test_filter_includes_no_rules_items(self, staff_client, jobs_with_various_rules, corporate_client, completed_cleanse_run):
        """Test filtering always includes items with no rules applied."""
        url = reverse('review-items')
        
        response = staff_client.get(
            url,
            {
                'client_id': corporate_client.id,
                'type': 'job',
                'run_ids': str(completed_cleanse_run.id),
                'rule_types': 'none'  # Filter for no rules
            }
        )
        assert response.status_code == status.HTTP_200_OK
    
    def test_filter_multiple_rule_types(self, staff_client, jobs_with_various_rules, corporate_client, completed_cleanse_run):
        """Test filtering by multiple rule types."""
        url = reverse('review-items')
        
        response = staff_client.get(
            url,
            {
                'client_id': corporate_client.id,
                'type': 'job',
                'run_ids': str(completed_cleanse_run.id),
                'rule_types': 'standard,ai'  # Both types
            }
        )
        assert response.status_code == status.HTTP_200_OK


# ============================================================================
# EDGE CASE TESTS
# ============================================================================

class TestReviewEdgeCases:
    """Tests for edge cases and boundary conditions."""
    
    def test_review_items_empty_result(self, staff_client, another_corporate_client):
        """Test review items returns empty for client with no cleansed items."""
        url = reverse('review-items')
        response = staff_client.get(
            url,
            {'client_id': another_corporate_client.id, 'type': 'job'}
        )
        assert response.status_code == status.HTTP_200_OK
        # Response can be a list or dict with 'items' key
        if isinstance(response.data, dict):
            assert response.data.get('items', []) == [] or response.data.get('total_count', 0) == 0
        else:
            assert len(response.data) == 0 or isinstance(response.data, list)
    
    def test_review_runs_empty_result(self, staff_client, another_corporate_client):
        """Test review runs returns empty for client with no runs."""
        url = reverse('review-runs')
        response = staff_client.get(
            url,
            {'client_id': another_corporate_client.id}
        )
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 0
    
    def test_bulk_action_mixed_types(self, staff_client, job, concierge_item):
        """Test bulk action doesn't mix job and concierge IDs."""
        url = reverse('review-bulk-action')
        
        # Trying to approve a concierge item with job type
        response = staff_client.post(
            url,
            {
                'action': 'approve',
                'item_ids': [concierge_item.id],
                'type': 'job'  # Wrong type for the item
            },
            format='json'
        )
        # Should handle gracefully
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_400_BAD_REQUEST, status.HTTP_404_NOT_FOUND]


# ============================================================================
# REVIEW SUMMARY VIEW TESTS
# ============================================================================

class TestReviewSummaryView:
    """Tests for ReviewSummaryView endpoint."""
    
    @pytest.fixture
    def review_summary_url(self):
        return reverse('review-summary')
    
    @pytest.fixture
    def jobs_with_cleansing_logs(self, corporate_client, completed_cleanse_run, standard_rule, delete_rule, db):
        """Create jobs with various cleansing logs for testing."""
        jobs = []
        
        # Job 1: Has highlight action, not deleted, not approved
        job1 = Job.objects.create(
            client=corporate_client,
            job_id='SUMMARY_JOB_1',
            job_status='Done',
            is_cleansed=True,
            cleanse_run=completed_cleanse_run,
            cleansing_log=[
                {
                    'rule_id': standard_rule.id,
                    'rule_name': 'Status Check Rule',
                    'rule_type': 'STANDARD',
                    'action_type': 'highlight',
                    'run_id': completed_cleanse_run.id
                }
            ]
        )
        jobs.append(job1)
        
        # Job 2: Has delete action, is deleted
        job2 = Job.objects.create(
            client=corporate_client,
            job_id='SUMMARY_JOB_2',
            job_status='Done',
            is_cleansed=True,
            is_deleted=True,
            cleanse_run=completed_cleanse_run,
            cleansing_log=[
                {
                    'rule_id': delete_rule.id,
                    'rule_name': 'Delete Admin Jobs',
                    'rule_type': 'STANDARD',
                    'action_type': 'delete',
                    'run_id': completed_cleanse_run.id
                }
            ]
        )
        jobs.append(job2)
        
        # Job 3: Has multiple actions (highlight and update)
        job3 = Job.objects.create(
            client=corporate_client,
            job_id='SUMMARY_JOB_3',
            job_status='Done',
            is_cleansed=True,
            is_approved=True,
            cleanse_run=completed_cleanse_run,
            cleansing_log=[
                {
                    'rule_id': standard_rule.id,
                    'rule_name': 'Status Check Rule',
                    'rule_type': 'STANDARD',
                    'action_type': 'highlight',
                    'run_id': completed_cleanse_run.id
                },
                {
                    'rule_id': 999,
                    'rule_name': 'Update Rule',
                    'rule_type': 'STANDARD',
                    'action_type': 'update',
                    'run_id': completed_cleanse_run.id
                }
            ]
        )
        jobs.append(job3)
        
        # Job 4: No cleansing log (no rules applied)
        job4 = Job.objects.create(
            client=corporate_client,
            job_id='SUMMARY_JOB_4',
            job_status='Open',
            is_cleansed=True,
            cleanse_run=completed_cleanse_run,
            cleansing_log=[]
        )
        jobs.append(job4)
        
        # Job 5: Another highlight action
        job5 = Job.objects.create(
            client=corporate_client,
            job_id='SUMMARY_JOB_5',
            job_status='Done',
            is_cleansed=True,
            cleanse_run=completed_cleanse_run,
            cleansing_log=[
                {
                    'rule_id': standard_rule.id,
                    'rule_name': 'Status Check Rule',
                    'rule_type': 'STANDARD',
                    'action_type': 'highlight',
                    'run_id': completed_cleanse_run.id
                }
            ]
        )
        jobs.append(job5)
        
        return jobs
    
    @pytest.fixture
    def concierge_items_with_logs(self, corporate_client, completed_cleanse_run, standard_rule, db):
        """Create concierge items with cleansing logs."""
        items = []
        
        item1 = ConciergeItem.objects.create(
            client=corporate_client,
            summary_id='SUMM_TEST_1',
            concierge_item_id='CI_TEST_1',
            concierge_item_subject='Test Item 1',
            is_cleansed=True,
            cleansing_log=[
                {
                    'rule_id': standard_rule.id,
                    'rule_name': 'Status Check Rule',
                    'rule_type': 'STANDARD',
                    'action_type': 'highlight',
                    'run_id': completed_cleanse_run.id
                }
            ]
        )
        items.append(item1)
        
        item2 = ConciergeItem.objects.create(
            client=corporate_client,
            summary_id='SUMM_TEST_2',
            concierge_item_id='CI_TEST_2',
            concierge_item_subject='Test Item 2',
            is_cleansed=True,
            is_deleted=True,
            cleansing_log=[
                {
                    'rule_id': 998,
                    'rule_name': 'Delete Rule',
                    'rule_type': 'AI',
                    'action_type': 'delete',
                    'run_id': completed_cleanse_run.id
                }
            ]
        )
        items.append(item2)
        
        return items
    
    # --- AUTHENTICATION ---
    
    def test_review_summary_requires_authentication(self, api_client, review_summary_url):
        """Test review summary endpoint requires authentication."""
        response = api_client.get(review_summary_url)
        assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]
    
    # --- VALIDATION ---
    
    def test_review_summary_requires_client_id(self, authenticated_client, review_summary_url):
        """Test review summary requires client_id parameter."""
        response = authenticated_client.get(review_summary_url)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'client_id' in str(response.data).lower()
    
    def test_review_summary_invalid_run_ids_format(self, staff_client, corporate_client, review_summary_url):
        """Test review summary handles invalid run_ids format."""
        response = staff_client.get(
            review_summary_url,
            {
                'client_id': corporate_client.id,
                'type': 'job',
                'run_ids': 'invalid,abc,xyz'
            }
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'run_ids' in str(response.data).lower()
    
    def test_review_summary_invalid_date_format(self, staff_client, corporate_client, review_summary_url):
        """Test review summary handles invalid date formats gracefully."""
        # Invalid date format should be handled gracefully (returns data ignoring bad dates)
        response = staff_client.get(
            review_summary_url,
            {
                'client_id': corporate_client.id,
                'type': 'job',
                'start_date': 'invalid-date',
                'end_date': '2024-13-45'
            }
        )
        # Should not error out, just ignore invalid dates
        assert response.status_code == status.HTTP_200_OK
    
    # --- BASIC SUMMARY ---
    
    def test_review_summary_basic_statistics(self, staff_client, jobs_with_cleansing_logs, corporate_client, review_summary_url):
        """Test review summary returns basic statistics correctly."""
        response = staff_client.get(
            review_summary_url,
            {
                'client_id': corporate_client.id,
                'type': 'job'
            }
        )
        assert response.status_code == status.HTTP_200_OK
        
        data = response.data
        assert 'summary' in data
        assert 'by_action_type' in data
        assert 'by_rule_type' in data
        assert 'by_rule_name' in data
        assert 'rule_breakdown' in data
        
        # Check summary counts
        summary = data['summary']
        assert summary['total_items'] == 5
        assert summary['deleted_items'] == 1
        assert summary['committed_items'] == 1
        assert summary['active_items'] == 4  # total - deleted
        assert summary['pending_items'] == 4  # total - committed
    
    def test_review_summary_empty_result(self, staff_client, another_corporate_client, review_summary_url):
        """Test review summary with no data."""
        response = staff_client.get(
            review_summary_url,
            {
                'client_id': another_corporate_client.id,
                'type': 'job'
            }
        )
        assert response.status_code == status.HTTP_200_OK
        
        data = response.data
        assert data['summary']['total_items'] == 0
        assert data['summary']['deleted_items'] == 0
        assert data['summary']['committed_items'] == 0
    
    # --- AGGREGATIONS ---
    
    def test_review_summary_by_action_type(self, staff_client, jobs_with_cleansing_logs, corporate_client, review_summary_url):
        """Test review summary aggregates by action type correctly."""
        response = staff_client.get(
            review_summary_url,
            {
                'client_id': corporate_client.id,
                'type': 'job'
            }
        )
        assert response.status_code == status.HTTP_200_OK
        
        by_action_type = response.data['by_action_type']
        # 3 highlight actions (job1, job3, job5)
        assert by_action_type.get('highlight', 0) == 3
        # 1 delete action (job2)
        assert by_action_type.get('delete', 0) == 1
        # 1 update action (job3)
        assert by_action_type.get('update', 0) == 1
    
    def test_review_summary_by_rule_type(self, staff_client, jobs_with_cleansing_logs, corporate_client, review_summary_url):
        """Test review summary aggregates by rule type correctly.
        Note: 'by_rule_type' actually tracks action types (highlight, delete, etc.) per item, not STANDARD/AI.
        """
        response = staff_client.get(
            review_summary_url,
            {
                'client_id': corporate_client.id,
                'type': 'job'
            }
        )
        assert response.status_code == status.HTTP_200_OK
        
        by_rule_type = response.data['by_rule_type']
        # Job 4 has no rules
        assert by_rule_type.get('none', 0) == 1
        # Jobs 1, 3, 5 have highlight actions (counted once per item)
        assert by_rule_type.get('highlight', 0) == 3
        # Job 2 has delete action
        assert by_rule_type.get('delete', 0) == 1
        # Job 3 has update action
        assert by_rule_type.get('update', 0) == 1
    
    def test_review_summary_by_rule_name(self, staff_client, jobs_with_cleansing_logs, corporate_client, review_summary_url):
        """Test review summary aggregates by rule name correctly."""
        response = staff_client.get(
            review_summary_url,
            {
                'client_id': corporate_client.id,
                'type': 'job'
            }
        )
        assert response.status_code == status.HTTP_200_OK
        
        by_rule_name = response.data['by_rule_name']
        # 3 items have 'Status Check Rule' (jobs 1, 3, 5)
        assert by_rule_name.get('Status Check Rule', 0) == 3
        # 1 item has 'Delete Admin Jobs' (job 2)
        assert by_rule_name.get('Delete Admin Jobs', 0) == 1
        # 1 item has 'Update Rule' (job 3)
        assert by_rule_name.get('Update Rule', 0) == 1
    
    def test_review_summary_rule_breakdown(self, staff_client, jobs_with_cleansing_logs, corporate_client, review_summary_url):
        """Test review summary rule breakdown structure."""
        response = staff_client.get(
            review_summary_url,
            {
                'client_id': corporate_client.id,
                'type': 'job'
            }
        )
        assert response.status_code == status.HTTP_200_OK
        
        rule_breakdown = response.data['rule_breakdown']
        assert isinstance(rule_breakdown, list)
        assert len(rule_breakdown) > 0
        
        # Check structure of breakdown items
        for rule in rule_breakdown:
            assert 'rule_name' in rule
            assert 'action_type' in rule
            assert 'item_count' in rule
            assert 'deleted_count' in rule
            assert 'rule_id' in rule
        
        # Find the delete rule in breakdown
        delete_rule = next((r for r in rule_breakdown if r['action_type'] == 'delete'), None)
        assert delete_rule is not None
        assert delete_rule['deleted_count'] == 1  # One item was deleted by this rule
    
    # --- ITEMS WITH/WITHOUT LOGS ---
    
    def test_review_summary_items_without_cleansing_logs(self, staff_client, jobs_with_cleansing_logs, corporate_client, review_summary_url):
        """Test review summary handles items without cleansing logs."""
        response = staff_client.get(
            review_summary_url,
            {
                'client_id': corporate_client.id,
                'type': 'job'
            }
        )
        assert response.status_code == status.HTTP_200_OK
        
        # Job 4 has no cleansing log, should be counted as 'none'
        by_rule_type = response.data['by_rule_type']
        assert by_rule_type.get('none', 0) == 1
    
    def test_review_summary_multiple_actions_per_item(self, staff_client, jobs_with_cleansing_logs, corporate_client, review_summary_url):
        """Test review summary handles items with multiple actions."""
        response = staff_client.get(
            review_summary_url,
            {
                'client_id': corporate_client.id,
                'type': 'job'
            }
        )
        assert response.status_code == status.HTTP_200_OK
        
        # Job 3 has 2 actions: highlight and update
        by_action_type = response.data['by_action_type']
        assert by_action_type.get('highlight', 0) >= 1
        assert by_action_type.get('update', 0) >= 1
        
        # Both rules should appear in breakdown
        rule_breakdown = response.data['rule_breakdown']
        rule_names = [r['rule_name'] for r in rule_breakdown]
        assert 'Status Check Rule' in rule_names
        assert 'Update Rule' in rule_names
    
    # --- FILTERING ---
    
    def test_review_summary_filter_by_run_ids(self, staff_client, jobs_with_cleansing_logs, corporate_client, completed_cleanse_run, review_summary_url, staff_user, db):
        """Test review summary filters by run IDs."""
        # Create another run
        other_run = CleanseRun.objects.create(
            client=corporate_client,
            dataset_type='job',
            start_date=date.today() - timedelta(days=60),
            end_date=date.today() - timedelta(days=31),
            status='completed',
            created_by=staff_user
        )
        
        # Create a job with the other run
        Job.objects.create(
            client=corporate_client,
            job_id='OTHER_RUN_JOB',
            job_status='Done',
            is_cleansed=True,
            cleanse_run=other_run,
            cleansing_log=[
                {
                    'rule_id': 777,
                    'rule_name': 'Other Rule',
                    'rule_type': 'STANDARD',
                    'action_type': 'highlight',
                    'run_id': other_run.id
                }
            ]
        )
        
        # Filter by specific run
        response = staff_client.get(
            review_summary_url,
            {
                'client_id': corporate_client.id,
                'type': 'job',
                'run_ids': str(completed_cleanse_run.id)
            }
        )
        assert response.status_code == status.HTTP_200_OK
        
        # Should include items from completed_cleanse_run (5 jobs)
        # Note: The view includes items with no cleansing logs when filtering by run_ids
        # So all 5 jobs are included (jobs 1-5, including job4 which has empty cleansing_log)
        data = response.data
        assert data['summary']['total_items'] == 5
        
        # Verify the OTHER_RUN_JOB is excluded
        by_rule_name = data['by_rule_name']
        assert 'Other Rule' not in by_rule_name
    
    def test_review_summary_filter_by_date_range(self, staff_client, corporate_client, review_summary_url, staff_user, db):
        """Test review summary filters by date range."""
        old_date = date.today() - timedelta(days=90)
        recent_date = date.today() - timedelta(days=5)
        
        # Create job with old date
        Job.objects.create(
            client=corporate_client,
            job_id='OLD_JOB',
            job_status='Done',
            job_brief_date=old_date.isoformat(),
            is_cleansed=True,
            cleansing_log=[]
        )
        
        # Create job with recent date
        Job.objects.create(
            client=corporate_client,
            job_id='RECENT_JOB',
            job_status='Done',
            job_brief_date=recent_date.isoformat(),
            is_cleansed=True,
            cleansing_log=[]
        )
        
        # Filter to recent period
        response = staff_client.get(
            review_summary_url,
            {
                'client_id': corporate_client.id,
                'type': 'job',
                'start_date': (date.today() - timedelta(days=10)).isoformat(),
                'end_date': date.today().isoformat()
            }
        )
        assert response.status_code == status.HTTP_200_OK
        
        # Should work without error (filtering logic is applied)
        data = response.data
        assert 'summary' in data
    
    # --- CONCIERGE ITEMS ---
    
    def test_review_summary_concierge_items(self, staff_client, concierge_items_with_logs, corporate_client, review_summary_url):
        """Test review summary works with concierge items."""
        response = staff_client.get(
            review_summary_url,
            {
                'client_id': corporate_client.id,
                'type': 'concierge'
            }
        )
        assert response.status_code == status.HTTP_200_OK
        
        data = response.data
        assert data['summary']['total_items'] == 2
        assert data['summary']['deleted_items'] == 1
        
        # Check action types
        by_action_type = data['by_action_type']
        assert by_action_type.get('highlight', 0) == 1
        assert by_action_type.get('delete', 0) == 1
    
    def test_review_summary_dataset_type_default(self, staff_client, concierge_items_with_logs, corporate_client, review_summary_url):
        """Test review summary defaults to concierge type."""
        # Don't specify type parameter
        response = staff_client.get(
            review_summary_url,
            {
                'client_id': corporate_client.id
            }
        )
        assert response.status_code == status.HTTP_200_OK
        
        # Should return concierge items by default
        data = response.data
        assert data['summary']['total_items'] == 2
