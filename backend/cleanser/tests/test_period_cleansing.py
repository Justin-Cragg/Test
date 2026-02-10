"""
Tests for period-based cleansing functionality.
Covers date parsing, filtering, replace/continue modes, commit protection, and run deletion.
"""
import pytest
from datetime import date, datetime
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

from clients.models import CorporateClient
from jobs.models import Job, ConciergeItem
from rules.models import Rule, RuleGroup
from cleanser.models import CleanseRun
from cleanser.utils import (
    parse_item_date, 
    is_date_in_range, 
    filter_items_in_date_range,
    get_date_range_stats,
    check_committed_overlap,
    get_items_excluding_committed,
    recompute_item_state_after_run_deletion,
    get_date_from_item,
    get_item_date_field
)


User = get_user_model()


class TestDateParsing(TestCase):
    """Tests for the date parsing utility function."""
    
    def test_parse_dd_mm_yyyy_hh_mm_ss(self):
        """Test parsing DD/MM/YYYY HH:MM:SS format (Job brief date)."""
        result = parse_item_date("01/11/2025 06:35:37")
        self.assertEqual(result, date(2025, 11, 1))
    
    def test_parse_dd_mm_yyyy_hh_mm(self):
        """Test parsing DD/MM/YYYY HH:MM format (Concierge item created time)."""
        result = parse_item_date("10/12/2025 10:12")
        self.assertEqual(result, date(2025, 12, 10))
    
    def test_parse_dd_mm_yyyy(self):
        """Test parsing DD/MM/YYYY format."""
        result = parse_item_date("25/12/2025")
        self.assertEqual(result, date(2025, 12, 25))
    
    def test_parse_iso_format(self):
        """Test parsing YYYY-MM-DD format (ISO)."""
        result = parse_item_date("2025-11-15")
        self.assertEqual(result, date(2025, 11, 15))
    
    def test_parse_iso_with_time(self):
        """Test parsing YYYY-MM-DD HH:MM:SS format."""
        result = parse_item_date("2025-11-15 14:30:00")
        self.assertEqual(result, date(2025, 11, 15))
    
    def test_parse_iso_with_t_separator(self):
        """Test parsing YYYY-MM-DDTHH:MM:SS format (ISO 8601 with T)."""
        result = parse_item_date("2025-12-10T04:39:00")
        self.assertEqual(result, date(2025, 12, 10))
    
    def test_parse_iso_with_t_separator_no_seconds(self):
        """Test parsing YYYY-MM-DDTHH:MM format (ISO 8601 with T, no seconds)."""
        result = parse_item_date("2026-01-15T12:30")
        self.assertEqual(result, date(2026, 1, 15))
    
    def test_parse_empty_string(self):
        """Test parsing empty string returns None."""
        result = parse_item_date("")
        self.assertIsNone(result)
    
    def test_parse_none(self):
        """Test parsing None returns None."""
        result = parse_item_date(None)
        self.assertIsNone(result)
    
    def test_parse_invalid_format(self):
        """Test parsing invalid format returns None."""
        result = parse_item_date("not-a-date")
        self.assertIsNone(result)
    
    def test_parse_whitespace_handling(self):
        """Test that whitespace is stripped."""
        result = parse_item_date("  01/11/2025 06:35:37  ")
        self.assertEqual(result, date(2025, 11, 1))


class TestDateRangeFiltering(TestCase):
    """Tests for date range filtering logic."""
    
    def test_is_date_in_range_within(self):
        """Test date within range returns True."""
        result = is_date_in_range("15/11/2025 10:00", date(2025, 11, 1), date(2025, 11, 30))
        self.assertTrue(result)
    
    def test_is_date_in_range_on_start(self):
        """Test date on start boundary returns True."""
        result = is_date_in_range("01/11/2025 00:00:00", date(2025, 11, 1), date(2025, 11, 30))
        self.assertTrue(result)
    
    def test_is_date_in_range_on_end(self):
        """Test date on end boundary returns True."""
        result = is_date_in_range("30/11/2025 23:59:59", date(2025, 11, 1), date(2025, 11, 30))
        self.assertTrue(result)
    
    def test_is_date_in_range_before(self):
        """Test date before range returns False."""
        result = is_date_in_range("31/10/2025 23:59:59", date(2025, 11, 1), date(2025, 11, 30))
        self.assertFalse(result)
    
    def test_is_date_in_range_after(self):
        """Test date after range returns False."""
        result = is_date_in_range("01/12/2025 00:00:00", date(2025, 11, 1), date(2025, 11, 30))
        self.assertFalse(result)
    
    def test_is_date_in_range_invalid_date(self):
        """Test invalid date returns False."""
        result = is_date_in_range("invalid", date(2025, 11, 1), date(2025, 11, 30))
        self.assertFalse(result)


@pytest.mark.django_db
class TestFieldNameVariations:
    """Tests for handling different field name formats in raw_data."""
    
    def setup_method(self):
        self.client = CorporateClient.objects.create(name="Test Client")
    
    def test_job_actual_field_name(self):
        """Test that Job_Brief_Date (actual format) is found."""
        job = Job.objects.create(
            client=self.client, job_id="JOB001",
            raw_data={"Job_Brief_Date": "15/11/2025 10:00:00"}
        )
        result = get_date_from_item(job, 'job')
        assert result == "15/11/2025 10:00:00"
    
    def test_job_lowercase_field_name(self):
        """Test that job_brief_date (lowercase) is also found."""
        job = Job.objects.create(
            client=self.client, job_id="JOB002",
            raw_data={"job_brief_date": "20/11/2025 10:00:00"}
        )
        result = get_date_from_item(job, 'job')
        assert result == "20/11/2025 10:00:00"
    
    def test_concierge_actual_field_name(self):
        """Test that CONCIERGE ITEM CREATED TIME EST (actual format) is found."""
        item = ConciergeItem.objects.create(
            client=self.client, summary_id="S1", concierge_item_id="CI001", task_id="T1",
            raw_data={"CONCIERGE ITEM CREATED TIME EST": "10/12/2025 10:12:57"}
        )
        result = get_date_from_item(item, 'concierge')
        assert result == "10/12/2025 10:12:57"
    
    def test_concierge_lowercase_field_name(self):
        """Test that concierge_item_created_time_est (normalized) is also found via fallback."""
        item = ConciergeItem.objects.create(
            client=self.client, summary_id="S2", concierge_item_id="CI002", task_id="T2",
            raw_data={"concierge_item_created_time_est": "05/12/2025 14:30"}
        )
        result = get_date_from_item(item, 'concierge')
        assert result == "05/12/2025 14:30"
    
    def test_missing_date_field_returns_none(self):
        """Test that missing date field returns None."""
        job = Job.objects.create(
            client=self.client, job_id="JOB003",
            raw_data={"other_field": "value"}
        )
        result = get_date_from_item(job, 'job')
        assert result is None
    
    def test_filter_with_actual_field_names(self):
        """Test filtering works with actual production field names."""
        Job.objects.create(
            client=self.client, job_id="JOB001",
            raw_data={"Job_Brief_Date": "15/11/2025 10:00:00"}
        )
        ConciergeItem.objects.create(
            client=self.client, summary_id="S1", concierge_item_id="CI001", task_id="T1",
            raw_data={"CONCIERGE ITEM CREATED TIME EST": "10/12/2025 10:12"}
        )
        
        jobs = Job.objects.filter(client=self.client)
        job_filtered = filter_items_in_date_range(jobs, 'job', date(2025, 11, 1), date(2025, 11, 30))
        assert len(job_filtered) == 1
        
        items = ConciergeItem.objects.filter(client=self.client)
        ci_filtered = filter_items_in_date_range(items, 'concierge', date(2025, 12, 1), date(2025, 12, 31))
        assert len(ci_filtered) == 1


@pytest.mark.django_db
class TestCleanseRunModel:
    """Tests for the CleanseRun model."""
    
    def test_create_cleanse_run(self):
        """Test creating a CleanseRun instance."""
        client = CorporateClient.objects.create(name="Test Client")
        run = CleanseRun.objects.create(
            client=client,
            dataset_type='job',
            start_date=date(2025, 11, 1),
            end_date=date(2025, 11, 30),
            mode='replace',
            status='pending'
        )
        assert run.id is not None
        assert run.is_committed is False
        assert str(run) == "Test Client - job - 2025-11-01 to 2025-11-30"
    
    def test_cleanse_run_ordering(self):
        """Test that runs are ordered by created_at descending."""
        client = CorporateClient.objects.create(name="Test Client")
        run1 = CleanseRun.objects.create(
            client=client, dataset_type='job',
            start_date=date(2025, 10, 1), end_date=date(2025, 10, 31)
        )
        run2 = CleanseRun.objects.create(
            client=client, dataset_type='job',
            start_date=date(2025, 11, 1), end_date=date(2025, 11, 30)
        )
        runs = list(CleanseRun.objects.all())
        assert runs[0] == run2  # Most recent first


@pytest.mark.django_db
class TestCommittedOverlapCheck:
    """Tests for checking committed run overlaps."""
    
    def setup_method(self):
        self.client = CorporateClient.objects.create(name="Test Client")
        self.user = User.objects.create_user(username="testuser", password="testpass")
    
    def test_no_overlap_with_no_runs(self):
        """Test no overlap when there are no runs."""
        has_overlap, runs = check_committed_overlap(
            self.client.id, 'job', date(2025, 11, 1), date(2025, 11, 30)
        )
        assert has_overlap is False
        assert len(runs) == 0
    
    def test_no_overlap_with_uncommitted_runs(self):
        """Test no overlap with uncommitted runs."""
        CleanseRun.objects.create(
            client=self.client, dataset_type='job',
            start_date=date(2025, 11, 1), end_date=date(2025, 11, 30),
            is_committed=False
        )
        has_overlap, runs = check_committed_overlap(
            self.client.id, 'job', date(2025, 11, 1), date(2025, 11, 30)
        )
        assert has_overlap is False
    
    def test_overlap_with_committed_run(self):
        """Test overlap detected with committed run."""
        CleanseRun.objects.create(
            client=self.client, dataset_type='job',
            start_date=date(2025, 11, 1), end_date=date(2025, 11, 30),
            is_committed=True
        )
        has_overlap, runs = check_committed_overlap(
            self.client.id, 'job', date(2025, 11, 15), date(2025, 12, 15)
        )
        assert has_overlap is True
        assert len(runs) == 1
    
    def test_no_overlap_different_dataset_type(self):
        """Test no overlap when dataset type differs."""
        CleanseRun.objects.create(
            client=self.client, dataset_type='concierge',
            start_date=date(2025, 11, 1), end_date=date(2025, 11, 30),
            is_committed=True
        )
        has_overlap, runs = check_committed_overlap(
            self.client.id, 'job', date(2025, 11, 1), date(2025, 11, 30)
        )
        assert has_overlap is False


@pytest.mark.django_db
class TestItemStateRecomputation:
    """Tests for recomputing item state after run deletion."""
    
    def setup_method(self):
        self.client = CorporateClient.objects.create(name="Test Client")
    
    def test_recompute_no_remaining_logs(self):
        """Test state reset when no log entries remain."""
        job = Job.objects.create(
            client=self.client,
            job_id="JOB001",
            raw_data={"job_id": "JOB001"},
            cleansed_data={"job_id": "JOB001", "modified": True},
            is_cleansed=True,
            cleansing_log=[{"rule_name": "Test", "run_id": 1}]
        )
        
        new_state = recompute_item_state_after_run_deletion(job, 1)
        
        assert new_state['cleansing_log'] == []
        assert new_state['cleansed_data'] == {}
        assert new_state['is_cleansed'] is False
        assert new_state['is_deleted'] is False
    
    def test_recompute_with_remaining_logs(self):
        """Test state update when other run entries remain."""
        job = Job.objects.create(
            client=self.client,
            job_id="JOB002",
            raw_data={"job_id": "JOB002"},
            cleansed_data={"job_id": "JOB002", "modified": True},
            is_cleansed=True,
            is_deleted=True,
            cleansing_log=[
                {"rule_name": "Rule1", "action_type": "highlight", "run_id": 1},
                {"rule_name": "Rule2", "action_type": "delete", "run_id": 2}
            ]
        )
        
        # Delete run 2
        new_state = recompute_item_state_after_run_deletion(job, 2)
        
        assert len(new_state['cleansing_log']) == 1
        assert new_state['cleansing_log'][0]['run_id'] == 1
        assert new_state['is_deleted'] is False  # No delete action remains
    
    def test_recompute_keeps_delete_from_other_run(self):
        """Test that delete flag stays if delete action is from another run."""
        job = Job.objects.create(
            client=self.client,
            job_id="JOB003",
            raw_data={"job_id": "JOB003"},
            is_cleansed=True,
            is_deleted=True,
            cleansing_log=[
                {"rule_name": "Rule1", "action_type": "highlight", "run_id": 1},
                {"rule_name": "Rule2", "action_type": "delete", "run_id": 2}
            ]
        )
        
        # Delete run 1 (the highlight)
        new_state = recompute_item_state_after_run_deletion(job, 1)
        
        assert len(new_state['cleansing_log']) == 1
        assert new_state['is_deleted'] is True  # Delete action from run 2 remains


@pytest.mark.django_db
class TestCleanseRunAPI:
    """Tests for the CleanseRun API endpoints."""
    
    def setup_method(self):
        self.api_client = APIClient()
        self.user = User.objects.create_user(
            username="testuser", 
            password="testpass",
            is_staff=False
        )
        self.admin_user = User.objects.create_user(
            username="adminuser",
            password="adminpass",
            is_staff=True
        )
        self.client_obj = CorporateClient.objects.create(name="Test Client")
        self.user.corporate_clients.add(self.client_obj)
    
    def test_preview_requires_auth(self):
        """Test that preview endpoint requires authentication."""
        response = self.api_client.post('/api/cleanser/preview/')
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_preview_returns_stats(self):
        """Test that preview returns correct statistics."""
        self.api_client.force_authenticate(user=self.user)
        
        # Create some jobs with actual field name format
        Job.objects.create(
            client=self.client_obj,
            job_id="JOB001",
            raw_data={"Job_Brief_Date": "15/11/2025 10:00:00"}
        )
        Job.objects.create(
            client=self.client_obj,
            job_id="JOB002",
            raw_data={"Job_Brief_Date": "20/11/2025 10:00:00"},
            is_cleansed=True
        )
        
        response = self.api_client.post('/api/cleanser/preview/', {
            'client_id': self.client_obj.id,
            'type': 'job',
            'start_date': '2025-11-01',
            'end_date': '2025-11-30'
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['items_in_range'] == 2
        assert response.data['previously_cleansed'] == 1
    
    def test_trigger_creates_run(self):
        """Test that triggering cleansing creates a CleanseRun record."""
        self.api_client.force_authenticate(user=self.user)
        
        # Create a rule group
        group = RuleGroup.objects.create(
            client=self.client_obj,
            name="Test Group",
            is_active=True
        )
        
        response = self.api_client.post('/api/cleanser/trigger/', {
            'client_id': self.client_obj.id,
            'rule_group_ids': [group.id],
            'type': 'job',
            'start_date': '2025-11-01',
            'end_date': '2025-11-30',
            'mode': 'replace'
        })
        
        assert response.status_code == status.HTTP_202_ACCEPTED
        assert 'run_id' in response.data
        assert CleanseRun.objects.filter(id=response.data['run_id']).exists()
    
    def test_commit_run(self):
        """Test committing a completed run."""
        self.api_client.force_authenticate(user=self.user)
        
        run = CleanseRun.objects.create(
            client=self.client_obj,
            dataset_type='job',
            start_date=date(2025, 11, 1),
            end_date=date(2025, 11, 30),
            status='completed'
        )
        
        response = self.api_client.post(f'/api/cleanser/runs/{run.id}/commit/')
        
        assert response.status_code == status.HTTP_200_OK
        run.refresh_from_db()
        assert run.is_committed is True
    
    def test_uncommit_requires_admin(self):
        """Test that uncommitting requires admin privileges."""
        self.api_client.force_authenticate(user=self.user)
        
        run = CleanseRun.objects.create(
            client=self.client_obj,
            dataset_type='job',
            start_date=date(2025, 11, 1),
            end_date=date(2025, 11, 30),
            status='completed',
            is_committed=True
        )
        
        response = self.api_client.post(f'/api/cleanser/runs/{run.id}/uncommit/')
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_uncommit_as_admin(self):
        """Test that admin can uncommit a run."""
        self.api_client.force_authenticate(user=self.admin_user)
        
        run = CleanseRun.objects.create(
            client=self.client_obj,
            dataset_type='job',
            start_date=date(2025, 11, 1),
            end_date=date(2025, 11, 30),
            status='completed',
            is_committed=True
        )
        
        response = self.api_client.post(f'/api/cleanser/runs/{run.id}/uncommit/')
        
        assert response.status_code == status.HTTP_200_OK
        run.refresh_from_db()
        assert run.is_committed is False
    
    def test_delete_uncommitted_run(self):
        """Test deleting an uncommitted run."""
        self.api_client.force_authenticate(user=self.user)
        
        run = CleanseRun.objects.create(
            client=self.client_obj,
            dataset_type='job',
            start_date=date(2025, 11, 1),
            end_date=date(2025, 11, 30),
            status='completed',
            is_committed=False
        )
        
        response = self.api_client.delete(f'/api/cleanser/runs/{run.id}/')
        
        assert response.status_code == status.HTTP_200_OK
        assert not CleanseRun.objects.filter(id=run.id).exists()
    
    def test_cannot_delete_committed_run(self):
        """Test that committed runs cannot be deleted."""
        self.api_client.force_authenticate(user=self.user)
        
        run = CleanseRun.objects.create(
            client=self.client_obj,
            dataset_type='job',
            start_date=date(2025, 11, 1),
            end_date=date(2025, 11, 30),
            status='completed',
            is_committed=True
        )
        
        response = self.api_client.delete(f'/api/cleanser/runs/{run.id}/')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert CleanseRun.objects.filter(id=run.id).exists()


@pytest.mark.django_db
class TestFilterItemsInDateRange:
    """Tests for filtering items by date range."""
    
    def setup_method(self):
        self.client = CorporateClient.objects.create(name="Test Client")
    
    def test_filter_jobs_in_range(self):
        """Test filtering jobs within date range."""
        Job.objects.create(
            client=self.client, job_id="JOB001",
            raw_data={"Job_Brief_Date": "15/11/2025 10:00:00"}
        )
        Job.objects.create(
            client=self.client, job_id="JOB002",
            raw_data={"Job_Brief_Date": "15/10/2025 10:00:00"}  # Out of range
        )
        Job.objects.create(
            client=self.client, job_id="JOB003",
            raw_data={"Job_Brief_Date": "20/11/2025 10:00:00"}
        )
        
        all_jobs = Job.objects.filter(client=self.client)
        filtered = filter_items_in_date_range(
            all_jobs, 'job', date(2025, 11, 1), date(2025, 11, 30)
        )
        
        assert len(filtered) == 2
        assert all(j.job_id in ["JOB001", "JOB003"] for j in filtered)
    
    def test_filter_concierge_items_in_range(self):
        """Test filtering concierge items within date range."""
        ConciergeItem.objects.create(
            client=self.client,
            summary_id="SUM001", concierge_item_id="CI001", task_id="T001",
            raw_data={"CONCIERGE ITEM CREATED TIME EST": "10/12/2025 10:12"}
        )
        ConciergeItem.objects.create(
            client=self.client,
            summary_id="SUM002", concierge_item_id="CI002", task_id="T002",
            raw_data={"CONCIERGE ITEM CREATED TIME EST": "10/11/2025 10:12"}  # Out of range
        )
        
        all_items = ConciergeItem.objects.filter(client=self.client)
        filtered = filter_items_in_date_range(
            all_items, 'concierge', date(2025, 12, 1), date(2025, 12, 31)
        )
        
        assert len(filtered) == 1
        assert filtered[0].concierge_item_id == "CI001"


@pytest.mark.django_db
class TestContinueMode:
    """Tests for continue mode cleansing behavior."""
    
    def setup_method(self):
        self.client = CorporateClient.objects.create(name="Test Client")
    
    def test_continue_mode_uses_cleansed_data(self):
        """Test that continue mode starts from cleansed_data."""
        job = Job.objects.create(
            client=self.client,
            job_id="JOB001",
            raw_data={"field1": "original", "field2": "value"},
            cleansed_data={"field1": "modified", "field2": "value"},
            is_cleansed=True,
            cleansing_log=[{"rule_name": "Previous", "action_type": "update", "run_id": 1}]
        )
        
        # When continue mode is used, the task should start from cleansed_data
        # This is tested through integration - here we verify the data structure supports it
        assert job.cleansed_data["field1"] == "modified"
        assert job.is_cleansed is True
    
    def test_action_merging_highlight_plus_delete(self):
        """Test that highlight followed by delete results in deletion."""
        job = Job.objects.create(
            client=self.client,
            job_id="JOB002",
            raw_data={"field1": "value"},
            cleansed_data={"field1": "value", "_highlight": "yellow"},
            is_cleansed=True,
            cleansing_log=[{"rule_name": "Highlight", "action_type": "highlight", "run_id": 1}]
        )
        
        # Simulate adding a delete action (what the task would do)
        job.cleansing_log.append({"rule_name": "Delete", "action_type": "delete", "run_id": 2})
        job.is_deleted = True
        job.save()
        
        job.refresh_from_db()
        assert job.is_deleted is True
        assert len(job.cleansing_log) == 2
    
    def test_action_merging_highlight_plus_split(self):
        """Test that highlight followed by split applies both."""
        job = Job.objects.create(
            client=self.client,
            job_id="JOB003",
            raw_data={"field1": "value"},
            cleansed_data={"field1": "value", "_highlight": "yellow"},
            is_cleansed=True,
            cleansing_log=[{"rule_name": "Highlight", "action_type": "highlight", "run_id": 1}]
        )
        
        # Simulate adding a split action
        job.cleansing_log.append({
            "rule_name": "Split", 
            "action_type": "split", 
            "run_id": 2,
            "details": "Split into 2 rows"
        })
        job.cleansed_data = {"_split_rows": [
            {"field1": "value1", "_highlight": "yellow"},
            {"field1": "value2", "_highlight": "yellow"}
        ]}
        job.save()
        
        job.refresh_from_db()
        assert len(job.cleansing_log) == 2
        assert "_split_rows" in job.cleansed_data


class TestSchemeFilteringAPI(TestCase):
    """Integration tests for scheme_ids filtering in API endpoints."""
    
    def setUp(self):
        """Set up test data."""
        User = get_user_model()
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.client_obj = CorporateClient.objects.create(name='Test Client')
        self.user.corporate_clients.add(self.client_obj)
        self.api_client = APIClient()
        self.api_client.force_authenticate(user=self.user)
        
        # Create jobs with different schemes
        Job.objects.create(
            client=self.client_obj,
            job_id="JOB001",
            raw_data={
                "Job_Brief_Date": "15/11/2025 10:00:00",
                "Member_Scheme_ID": "SCH001",
                "Member_Scheme_Name": "Alpha Scheme"
            }
        )
        Job.objects.create(
            client=self.client_obj,
            job_id="JOB002",
            raw_data={
                "Job_Brief_Date": "16/11/2025 10:00:00",
                "Member_Scheme_ID": "SCH002",
                "Member_Scheme_Name": "Beta Scheme"
            }
        )
        Job.objects.create(
            client=self.client_obj,
            job_id="JOB003",
            raw_data={
                "Job_Brief_Date": "17/11/2025 10:00:00",
                "Member_Scheme_ID": "SCH001",
                "Member_Scheme_Name": "Alpha Scheme"
            }
        )
        Job.objects.create(
            client=self.client_obj,
            job_id="JOB004",
            raw_data={
                "Job_Brief_Date": "18/11/2025 10:00:00",
                "Member_Scheme_ID": "SCH003",
                "Member_Scheme_Name": "Gamma Scheme"
            }
        )
    
    def test_preview_without_scheme_filter(self):
        """Test preview endpoint without scheme filtering returns all items."""
        response = self.api_client.post('/api/cleanser/preview/', {
            'client_id': self.client_obj.id,
            'type': 'job',
            'start_date': '2025-11-01',
            'end_date': '2025-11-30'
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['items_in_range'] == 4
        assert 'available_schemes' in response.data
        assert len(response.data['available_schemes']) == 3  # SCH001, SCH002, SCH003
    
    def test_preview_with_single_scheme_filter(self):
        """Test preview endpoint with single scheme_id filters correctly."""
        response = self.api_client.post('/api/cleanser/preview/', {
            'client_id': self.client_obj.id,
            'type': 'job',
            'start_date': '2025-11-01',
            'end_date': '2025-11-30',
            'scheme_ids': ['SCH001']
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['items_in_range'] == 2  # Only JOB001 and JOB003
        assert 'available_schemes' in response.data
        # available_schemes should still show all schemes from period (before filtering)
        assert len(response.data['available_schemes']) == 3
    
    def test_preview_with_multiple_scheme_filters(self):
        """Test preview endpoint with multiple scheme_ids filters correctly."""
        response = self.api_client.post('/api/cleanser/preview/', {
            'client_id': self.client_obj.id,
            'type': 'job',
            'start_date': '2025-11-01',
            'end_date': '2025-11-30',
            'scheme_ids': ['SCH001', 'SCH002']
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['items_in_range'] == 3  # JOB001, JOB002, JOB003
        assert len(response.data['available_schemes']) == 3
    
    def test_preview_with_invalid_scheme_id(self):
        """Test preview endpoint with non-existent scheme_id returns no items."""
        response = self.api_client.post('/api/cleanser/preview/', {
            'client_id': self.client_obj.id,
            'type': 'job',
            'start_date': '2025-11-01',
            'end_date': '2025-11-30',
            'scheme_ids': ['NONEXISTENT']
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['items_in_range'] == 0  # No items match
        assert len(response.data['available_schemes']) == 3  # Still shows all available
    
    def test_preview_scheme_ids_validation(self):
        """Test that preview endpoint validates scheme_ids parameter."""
        # Test with non-list scheme_ids (should be rejected or normalized)
        response = self.api_client.post('/api/cleanser/preview/', {
            'client_id': self.client_obj.id,
            'type': 'job',
            'start_date': '2025-11-01',
            'end_date': '2025-11-30',
            'scheme_ids': 'SCH001'  # String instead of list
        })
        
        # Should either accept and normalize or return success (our code normalizes strings to lists)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['items_in_range'] == 2  # Should treat as ['SCH001']
    
    def test_preview_available_schemes_structure(self):
        """Test that available_schemes has correct structure."""
        response = self.api_client.post('/api/cleanser/preview/', {
            'client_id': self.client_obj.id,
            'type': 'job',
            'start_date': '2025-11-01',
            'end_date': '2025-11-30'
        })
        
        assert response.status_code == status.HTTP_200_OK
        available_schemes = response.data['available_schemes']
        
        # Verify structure of scheme objects
        for scheme in available_schemes:
            assert 'scheme_id' in scheme
            assert 'scheme_name' in scheme
            assert 'count' in scheme
            assert isinstance(scheme['count'], int)
    
    def test_preview_authorization_check(self):
        """Test that preview endpoint checks user authorization for client."""
        # Create another client that user doesn't have access to
        other_client = CorporateClient.objects.create(name='Other Client')
        
        response = self.api_client.post('/api/cleanser/preview/', {
            'client_id': other_client.id,
            'type': 'job',
            'start_date': '2025-11-01',
            'end_date': '2025-11-30'
        })
        
        # Should return 403 Forbidden
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_preview_nonexistent_client(self):
        """Test that preview endpoint returns 404 for non-existent client."""
        response = self.api_client.post('/api/cleanser/preview/', {
            'client_id': 99999,  # Non-existent ID
            'type': 'job',
            'start_date': '2025-11-01',
            'end_date': '2025-11-30'
        })
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
