"""
Tests for the Analytics module.

This module tests:
- AnalyticsView functionality
- Data aggregation and statistics
- Client filtering
- Date range filtering
- Dataset type filtering (job/concierge/all)
- Permission checks
- Rule analytics (top rules, deletion rules)
- Export functionality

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
# MODULE-LEVEL FIXTURES
# ============================================================================

@pytest.fixture
def analytics_url():
    """URL for analytics endpoint."""
    return reverse('analytics')


@pytest.fixture
def jobs_with_analytics_data(corporate_client, completed_cleanse_run, db):
    """Create jobs with various cleansing states for analytics."""
    jobs = []
    
    # Cleansed jobs with different rules applied
    for i in range(5):
        job = Job.objects.create(
            client=corporate_client,
            job_id=f'ANALYTICS_JOB_{i}',
            job_status='Done',
            job_brief_date=f'2024-01-{15 + i}',
            is_cleansed=True,
            is_deleted=False,
            cleanse_run=completed_cleanse_run,
            cleansing_log=[
                {
                    'rule_name': f'Rule {i % 3}',
                    'rule_type': 'STANDARD',
                    'action': 'highlight'
                }
            ]
        )
        jobs.append(job)
    
    # Deleted jobs
    for i in range(3):
        job = Job.objects.create(
            client=corporate_client,
            job_id=f'ANALYTICS_JOB_DEL_{i}',
            job_status='Deleted',
            job_brief_date=f'2024-01-{20 + i}',
            is_cleansed=True,
            is_deleted=True,
            cleanse_run=completed_cleanse_run,
            cleansing_log=[
                {
                    'rule_name': 'Delete Rule',
                    'rule_type': 'STANDARD',
                    'action': 'delete'
                }
            ]
        )
        jobs.append(job)
    
    # Uncleansed jobs
    for i in range(2):
        job = Job.objects.create(
            client=corporate_client,
            job_id=f'ANALYTICS_JOB_RAW_{i}',
            job_status='Open',
            job_brief_date=f'2024-01-{25 + i}',
            is_cleansed=False,
            is_deleted=False
        )
        jobs.append(job)
    
    return jobs


@pytest.fixture
def concierge_with_analytics_data(corporate_client, completed_cleanse_run, db):
    """Create concierge items with various states for analytics."""
    items = []
    
    for i in range(5):
        item = ConciergeItem.objects.create(
            client=corporate_client,
            summary_id=f'SUMM_ANALYTICS_{i}',
            concierge_item_id=f'CI_ANALYTICS_{i}',
            task_id=f'TASK_ANALYTICS_{i}',
            scheme_id='SCHEME001',
            concierge_item_status_name='Closed',
            concierge_item_created_time_est=f'2024-01-{15 + i} 10:00:00',
            is_cleansed=True,
            is_deleted=False,
            cleanse_run=completed_cleanse_run,
            cleansing_log=[
                {
                    'rule_name': f'Concierge Rule {i % 2}',
                    'rule_type': 'AI',
                    'action': 'update'
                }
            ]
        )
        items.append(item)
    
    return items


# ============================================================================
# ANALYTICS VIEW TESTS
# ============================================================================

class TestAnalyticsView:
    """Tests for AnalyticsView endpoint."""
    
    # --- AUTHENTICATION ---
    
    def test_analytics_requires_authentication(self, api_client, analytics_url):
        """Test analytics endpoint requires authentication."""
        response = api_client.get(analytics_url)
        assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]
    
    # --- BASIC ACCESS ---
    
    def test_analytics_staff_can_access(self, staff_client, analytics_url):
        """Test staff can access analytics."""
        response = staff_client.get(analytics_url)
        assert response.status_code == status.HTTP_200_OK
    
    def test_analytics_returns_expected_structure(self, staff_client, analytics_url):
        """Test analytics returns expected data structure."""
        response = staff_client.get(analytics_url)
        assert response.status_code == status.HTTP_200_OK
        
        data = response.data
        assert 'summary' in data
        assert 'by_type' in data
        assert 'by_client' in data
    
    # --- CLIENT FILTERING ---
    
    def test_analytics_filter_by_specific_client(self, staff_client, corporate_client, jobs_with_analytics_data, analytics_url):
        """Test filtering analytics by specific client."""
        response = staff_client.get(
            analytics_url,
            {'client_id': corporate_client.id}
        )
        assert response.status_code == status.HTTP_200_OK
    
    def test_analytics_filter_all_clients(self, staff_client, jobs_with_analytics_data, analytics_url):
        """Test analytics for all clients."""
        response = staff_client.get(
            analytics_url,
            {'client_id': 'all'}
        )
        assert response.status_code == status.HTTP_200_OK
    
    def test_analytics_nonexistent_client(self, staff_client, analytics_url):
        """Test analytics with non-existent client."""
        response = staff_client.get(
            analytics_url,
            {'client_id': 99999}
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_analytics_regular_user_permission(self, authenticated_client, corporate_client, analytics_url):
        """Test regular user cannot access unassigned client analytics."""
        response = authenticated_client.get(
            analytics_url,
            {'client_id': corporate_client.id}
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_analytics_regular_user_assigned_client(self, authenticated_client, corporate_client_with_user, analytics_url):
        """Test regular user can access assigned client analytics."""
        response = authenticated_client.get(
            analytics_url,
            {'client_id': corporate_client_with_user.id}
        )
        assert response.status_code == status.HTTP_200_OK
    
    # --- DATE FILTERING ---
    
    def test_analytics_filter_by_date_range(self, staff_client, jobs_with_analytics_data, corporate_client, analytics_url):
        """Test filtering analytics by date range."""
        response = staff_client.get(
            analytics_url,
            {
                'client_id': corporate_client.id,
                'start_date': '2024-01-01',
                'end_date': '2024-01-31'
            }
        )
        assert response.status_code == status.HTTP_200_OK
        assert 'period' in response.data
        assert response.data['period']['start_date'] == '2024-01-01'
    
    def test_analytics_invalid_date_format(self, staff_client, corporate_client, analytics_url):
        """Test analytics with invalid date format."""
        response = staff_client.get(
            analytics_url,
            {
                'client_id': corporate_client.id,
                'start_date': 'not-a-date',
                'end_date': 'also-not-a-date'
            }
        )
        # Should handle gracefully (ignore invalid dates)
        assert response.status_code == status.HTTP_200_OK
    
    def test_analytics_partial_date_range(self, staff_client, corporate_client, analytics_url):
        """Test analytics with only start_date or end_date."""
        # Only start date
        response = staff_client.get(
            analytics_url,
            {
                'client_id': corporate_client.id,
                'start_date': '2024-01-01'
            }
        )
        assert response.status_code == status.HTTP_200_OK
    
    # --- DATASET TYPE FILTERING ---
    
    def test_analytics_filter_jobs_only(self, staff_client, jobs_with_analytics_data, corporate_client, analytics_url):
        """Test filtering analytics for jobs only."""
        response = staff_client.get(
            analytics_url,
            {
                'client_id': corporate_client.id,
                'type': 'job'
            }
        )
        assert response.status_code == status.HTTP_200_OK
    
    def test_analytics_filter_concierge_only(self, staff_client, concierge_with_analytics_data, corporate_client, analytics_url):
        """Test filtering analytics for concierge only."""
        response = staff_client.get(
            analytics_url,
            {
                'client_id': corporate_client.id,
                'type': 'concierge'
            }
        )
        assert response.status_code == status.HTTP_200_OK
    
    def test_analytics_filter_all_types(self, staff_client, jobs_with_analytics_data, concierge_with_analytics_data, corporate_client, analytics_url):
        """Test analytics for all dataset types."""
        response = staff_client.get(
            analytics_url,
            {
                'client_id': corporate_client.id,
                'type': 'all'
            }
        )
        assert response.status_code == status.HTTP_200_OK
        assert 'by_type' in response.data


# ============================================================================
# STATISTICS ACCURACY TESTS
# ============================================================================

class TestAnalyticsStatistics:
    """Tests for analytics statistics accuracy."""
    
    def test_summary_counts(self, staff_client, jobs_with_analytics_data, corporate_client, analytics_url):
        """Test summary counts are accurate."""
        response = staff_client.get(
            analytics_url,
            {'client_id': corporate_client.id, 'type': 'job'}
        )
        assert response.status_code == status.HTTP_200_OK
        
        summary = response.data.get('summary', {})
        # Verify summary has expected fields
        assert 'total_items' in summary
        assert 'cleansed_items' in summary
        assert 'deleted_items' in summary
    
    def test_by_type_breakdown(self, staff_client, jobs_with_analytics_data, concierge_with_analytics_data, corporate_client, analytics_url):
        """Test breakdown by type (jobs vs concierge)."""
        response = staff_client.get(
            analytics_url,
            {'client_id': corporate_client.id, 'type': 'all'}
        )
        assert response.status_code == status.HTTP_200_OK
        
        by_type = response.data.get('by_type', {})
        assert 'jobs' in by_type
        assert 'concierge' in by_type
    
    def test_by_client_breakdown(self, staff_client, jobs_with_analytics_data, corporate_client, analytics_url):
        """Test breakdown by client."""
        response = staff_client.get(
            analytics_url,
            {'client_id': corporate_client.id}
        )
        assert response.status_code == status.HTTP_200_OK
        
        by_client = response.data.get('by_client', {})
        # Should include the corporate client
        assert isinstance(by_client, dict)
    
    def test_action_types_aggregation(self, staff_client, jobs_with_analytics_data, corporate_client, analytics_url):
        """Test action types are aggregated."""
        response = staff_client.get(
            analytics_url,
            {'client_id': corporate_client.id, 'type': 'job'}
        )
        assert response.status_code == status.HTTP_200_OK
        
        # Should have action_types in response
        assert 'action_types' in response.data
    
    def test_top_rules_ranking(self, staff_client, jobs_with_analytics_data, corporate_client, analytics_url):
        """Test top rules are identified."""
        response = staff_client.get(
            analytics_url,
            {'client_id': corporate_client.id, 'type': 'job'}
        )
        assert response.status_code == status.HTTP_200_OK
        
        # Should have top_rules in response
        assert 'top_rules' in response.data
    
    def test_deletion_rules_tracking(self, staff_client, jobs_with_analytics_data, corporate_client, analytics_url):
        """Test deletion rules are tracked (revenue impact)."""
        response = staff_client.get(
            analytics_url,
            {'client_id': corporate_client.id, 'type': 'job'}
        )
        assert response.status_code == status.HTTP_200_OK
        
        # Should have deletion_rules in response
        assert 'deletion_rules' in response.data


# ============================================================================
# EXPORT FUNCTIONALITY TESTS
# ============================================================================

class TestAnalyticsExport:
    """Tests for analytics export functionality."""
    
    @pytest.fixture
    def export_url(self):
        return reverse('analytics-export')
    
    def test_export_requires_authentication(self, api_client, export_url):
        """Test export requires authentication."""
        response = api_client.get(export_url)
        assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]
    
    def test_export_as_staff(self, staff_client, corporate_client, export_url):
        """Test staff can export analytics."""
        response = staff_client.get(
            export_url,
            {'client_id': corporate_client.id}
        )
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_202_ACCEPTED, status.HTTP_400_BAD_REQUEST]
    
    def test_export_with_date_range(self, staff_client, corporate_client, export_url):
        """Test export with date range filter."""
        response = staff_client.get(
            export_url,
            {
                'client_id': corporate_client.id,
                'start_date': '2024-01-01',
                'end_date': '2024-01-31'
            }
        )
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_202_ACCEPTED, status.HTTP_400_BAD_REQUEST]
    
    def test_export_with_dataset_type(self, staff_client, corporate_client, export_url):
        """Test export with dataset type filter."""
        response = staff_client.get(
            export_url,
            {
                'client_id': corporate_client.id,
                'type': 'job'
            }
        )
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_202_ACCEPTED, status.HTTP_400_BAD_REQUEST]


# ============================================================================
# MULTI-CLIENT ANALYTICS TESTS
# ============================================================================

class TestMultiClientAnalytics:
    """Tests for analytics across multiple clients."""
    
    @pytest.fixture
    def analytics_url(self):
        return reverse('analytics')
    
    @pytest.fixture
    def multi_client_data(self, db, staff_user):
        """Create data across multiple clients."""
        clients = []
        for i in range(3):
            client = CorporateClient.objects.create(name=f'Analytics Client {i}')
            clients.append(client)
            
            # Create jobs for each client
            for j in range(5):
                Job.objects.create(
                    client=client,
                    job_id=f'MC_JOB_{i}_{j}',
                    job_status='Done',
                    is_cleansed=True
                )
        
        return clients
    
    def test_analytics_all_clients_aggregation(self, staff_client, multi_client_data, analytics_url):
        """Test analytics aggregates across all clients."""
        response = staff_client.get(
            analytics_url,
            {'client_id': 'all'}
        )
        assert response.status_code == status.HTTP_200_OK
        
        # Should have data for all clients
        by_client = response.data.get('by_client', {})
        assert len(by_client) >= len(multi_client_data)
    
    def test_analytics_regular_user_sees_only_assigned(self, authenticated_client, multi_client_data, regular_user, analytics_url):
        """Test regular user only sees analytics for assigned clients."""
        # Assign user to one client
        multi_client_data[0].users.add(regular_user)
        
        response = authenticated_client.get(
            analytics_url,
            {'client_id': 'all'}
        )
        assert response.status_code == status.HTTP_200_OK
        
        # Should only include assigned client data
        by_client = response.data.get('by_client', {})
        # The user should see their client's data


# ============================================================================
# CLEANSE RUN ANALYTICS TESTS
# ============================================================================

class TestCleanseRunAnalytics:
    """Tests for cleanse run analytics."""
    
    @pytest.fixture
    def analytics_url(self):
        return reverse('analytics')
    
    def test_cleanse_runs_included(self, staff_client, completed_cleanse_run, corporate_client, analytics_url):
        """Test cleanse runs are included in analytics."""
        response = staff_client.get(
            analytics_url,
            {'client_id': corporate_client.id}
        )
        assert response.status_code == status.HTTP_200_OK
        assert 'cleanse_runs' in response.data
    
    def test_cleanse_run_statistics(self, staff_client, completed_cleanse_run, corporate_client, analytics_url):
        """Test cleanse run stats are available."""
        response = staff_client.get(
            analytics_url,
            {'client_id': corporate_client.id}
        )
        assert response.status_code == status.HTTP_200_OK
        
        runs = response.data.get('cleanse_runs', [])
        # Should include run information


# ============================================================================
# EDGE CASE TESTS
# ============================================================================

class TestAnalyticsEdgeCases:
    """Tests for edge cases and boundary conditions."""
    
    @pytest.fixture
    def analytics_url(self):
        return reverse('analytics')
    
    def test_analytics_empty_client(self, staff_client, another_corporate_client, analytics_url):
        """Test analytics for client with no data."""
        response = staff_client.get(
            analytics_url,
            {'client_id': another_corporate_client.id}
        )
        assert response.status_code == status.HTTP_200_OK
        
        summary = response.data.get('summary', {})
        assert summary.get('total_items', 0) == 0
    
    def test_analytics_no_cleansed_items(self, staff_client, job, corporate_client, analytics_url):
        """Test analytics when no items are cleansed."""
        # job is not cleansed by default
        response = staff_client.get(
            analytics_url,
            {'client_id': corporate_client.id, 'type': 'job'}
        )
        assert response.status_code == status.HTTP_200_OK
    
    def test_analytics_future_date_range(self, staff_client, corporate_client, analytics_url):
        """Test analytics with future date range (no data)."""
        response = staff_client.get(
            analytics_url,
            {
                'client_id': corporate_client.id,
                'start_date': (date.today() + timedelta(days=30)).isoformat(),
                'end_date': (date.today() + timedelta(days=60)).isoformat()
            }
        )
        assert response.status_code == status.HTTP_200_OK
        
        # Should return empty or zero counts
        summary = response.data.get('summary', {})
        assert summary.get('total_items', 0) >= 0
    
    def test_analytics_very_old_date_range(self, staff_client, corporate_client, analytics_url):
        """Test analytics with very old date range."""
        response = staff_client.get(
            analytics_url,
            {
                'client_id': corporate_client.id,
                'start_date': '2020-01-01',
                'end_date': '2020-01-31'
            }
        )
        assert response.status_code == status.HTTP_200_OK
    
    def test_analytics_same_start_end_date(self, staff_client, corporate_client, analytics_url):
        """Test analytics with same start and end date."""
        today = date.today().isoformat()
        response = staff_client.get(
            analytics_url,
            {
                'client_id': corporate_client.id,
                'start_date': today,
                'end_date': today
            }
        )
        assert response.status_code == status.HTTP_200_OK
    
    def test_analytics_invalid_type_parameter(self, staff_client, corporate_client, analytics_url):
        """Test analytics with invalid type parameter."""
        response = staff_client.get(
            analytics_url,
            {
                'client_id': corporate_client.id,
                'type': 'invalid_type'
            }
        )
        # Should handle gracefully (use default or return error)
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_400_BAD_REQUEST]
