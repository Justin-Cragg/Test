"""
Tests for cleansing with specific item IDs.
This tests the flow where scheduled cleanses target specific uploaded items
rather than filtering by date range.
"""
import pytest
from datetime import date
from django.contrib.auth import get_user_model
from clients.models import CorporateClient
from jobs.models import Job
from rules.models import Rule, RuleGroup
from cleanser.models import CleanseRun
from cleanser.tasks import cleanse_dataset_task

User = get_user_model()


@pytest.fixture
def user(db):
    return User.objects.create_user(
        username='testuser',
        email='test@example.com',
        password='testpass123'
    )


@pytest.fixture
def client_obj(db, user):
    client = CorporateClient.objects.create(name='Test Client')
    client.users.add(user)
    return client


@pytest.fixture
def rule_group(db, client_obj, user):
    return RuleGroup.objects.create(
        client=client_obj,
        name='Test Rule Group',
        description='A test rule group',
        is_active=True,
        created_by=user
    )


@pytest.fixture
def delete_rule(db, client_obj, rule_group):
    """A rule that deletes items with Job_Status='Cancelled'."""
    return Rule.objects.create(
        client=client_obj,
        group=rule_group,
        name='Delete Cancelled',
        description='Delete cancelled jobs',
        rule_type='STANDARD',
        conditions={
            'operator': 'AND',
            'conditions': [
                {'field': 'Job_Status', 'operator': 'equals', 'value': 'Cancelled'}
            ]
        },
        action={'type': 'delete'},
        is_active=True
    )


@pytest.fixture
def sample_jobs(db, client_obj):
    """Create sample jobs for testing."""
    jobs = []
    for i in range(5):
        job = Job.objects.create(
            client=client_obj,
            job_id=f'JOB{i:03d}',
            raw_data={
                'Job_ID': f'JOB{i:03d}',
                'Job_Status': 'Cancelled' if i % 2 == 0 else 'Complete',
                'Job_Brief_Date': '01/02/2026 10:00:00',
                'Member_Scheme_Group': 'Test Client'
            },
            is_deleted=False,
            is_cleansed=False
        )
        jobs.append(job)
    return jobs


@pytest.mark.django_db
class TestCleanseWithItemIds:
    """Tests for cleansing with specific item IDs."""
    
    def test_cleanse_specific_job_ids_only(self, client_obj, rule_group, delete_rule, sample_jobs):
        """Test that only specified job_ids are cleansed."""
        # Create a cleanse run
        cleanse_run = CleanseRun.objects.create(
            client=client_obj,
            dataset_type='job',
            status='pending',
            start_date=date.today(),
            end_date=date.today(),
            mode='continue'
        )
        
        # Only cleanse the first 2 jobs (JOB000, JOB001)
        job_ids_to_cleanse = ['JOB000', 'JOB001']
        
        result = cleanse_dataset_task(
            client_id=client_obj.id,
            rule_group_ids=[rule_group.id],
            dataset_type='job',
            start_date=date.today().isoformat(),
            end_date=date.today().isoformat(),
            mode='continue',
            cleanse_run_id=cleanse_run.id,
            job_ids=job_ids_to_cleanse
        )
        
        # Verify result
        assert result['status'] == 'completed'
        # Should process exactly 2 items
        assert result['total'] == 2
        
        # Reload jobs from database
        jobs = {j.job_id: Job.objects.get(id=j.id) for j in sample_jobs}
        
        # JOB000 (Cancelled) should be marked for deletion
        assert jobs['JOB000'].is_deleted == True
        # JOB001 (Complete) should be cleansed but not deleted
        assert jobs['JOB001'].is_deleted == False
        assert jobs['JOB001'].is_cleansed == True
        # JOB002 (Cancelled) should NOT be touched - wasn't in job_ids
        assert jobs['JOB002'].is_deleted == False
        assert jobs['JOB002'].is_cleansed == False
        # JOB003 and JOB004 should also be untouched
        assert jobs['JOB003'].is_cleansed == False
        assert jobs['JOB004'].is_cleansed == False
    
    def test_cleanse_with_empty_job_ids_uses_date_filtering(self, client_obj, rule_group, delete_rule, sample_jobs):
        """Test that empty job_ids list falls back to date filtering."""
        cleanse_run = CleanseRun.objects.create(
            client=client_obj,
            dataset_type='job',
            status='pending',
            start_date=date.today(),
            end_date=date.today(),
            mode='continue'
        )
        
        # Empty list should use date filtering
        result = cleanse_dataset_task(
            client_id=client_obj.id,
            rule_group_ids=[rule_group.id],
            dataset_type='job',
            start_date=date.today().isoformat(),
            end_date=date.today().isoformat(),
            mode='continue',
            cleanse_run_id=cleanse_run.id,
            job_ids=[]  # Empty list
        )
        
        # With empty job_ids, should filter by date
        # The sample jobs have date '01/02/2026' which should match today (Feb 1, 2026)
        assert result['status'] == 'completed'
    
    def test_cleanse_with_none_job_ids_uses_date_filtering(self, client_obj, rule_group, delete_rule, sample_jobs):
        """Test that None job_ids uses date filtering."""
        cleanse_run = CleanseRun.objects.create(
            client=client_obj,
            dataset_type='job',
            status='pending',
            start_date=date.today(),
            end_date=date.today(),
            mode='continue'
        )
        
        # None should use date filtering
        result = cleanse_dataset_task(
            client_id=client_obj.id,
            rule_group_ids=[rule_group.id],
            dataset_type='job',
            start_date=date.today().isoformat(),
            end_date=date.today().isoformat(),
            mode='continue',
            cleanse_run_id=cleanse_run.id,
            job_ids=None
        )
        
        assert result['status'] == 'completed'
    
    def test_cleanse_nonexistent_job_ids_returns_zero_items(self, client_obj, rule_group, delete_rule):
        """Test that nonexistent job_ids result in 0 items processed."""
        cleanse_run = CleanseRun.objects.create(
            client=client_obj,
            dataset_type='job',
            status='pending',
            start_date=date.today(),
            end_date=date.today(),
            mode='continue'
        )
        
        # Job IDs that don't exist
        result = cleanse_dataset_task(
            client_id=client_obj.id,
            rule_group_ids=[rule_group.id],
            dataset_type='job',
            start_date=date.today().isoformat(),
            end_date=date.today().isoformat(),
            mode='continue',
            cleanse_run_id=cleanse_run.id,
            job_ids=['NONEXISTENT001', 'NONEXISTENT002']
        )
        
        assert result['status'] == 'completed'
        assert result['total'] == 0
