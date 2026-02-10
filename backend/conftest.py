"""
Shared pytest fixtures for all backend tests.

This module provides reusable fixtures for:
- User creation and authentication
- Client and scheme setup
- Rule and rule group creation
- Job and concierge item data
- Cleansing run management
- Approval periods

Usage:
    All fixtures are automatically available to any test file in this directory.
    Import or use directly in test functions.
"""
import pytest
from datetime import date, timedelta
from django.contrib.auth import get_user_model
from django.conf import settings
from django.db import connections
from rest_framework.test import APIClient

from clients.models import CorporateClient, Scheme
from rules.models import Rule, RuleGroup
from jobs.models import Job, ConciergeItem
from cleanser.models import CleanseRun
from approvals.models import ApprovalPeriod

User = get_user_model()


# ============================================================================
# PYTEST CONFIGURATION
# ============================================================================

@pytest.fixture(autouse=True)
def disable_rate_limiting(settings):
    """Disable rate limiting for all tests."""
    settings.RATELIMIT_ENABLE = False
    return settings


@pytest.fixture(scope='session', autouse=True)
def django_db_setup(django_db_setup, django_db_blocker):
    """Override django_db_setup to ensure proper database cleanup."""
    yield
    # Close all database connections to prevent Windows SQLite locking issues
    with django_db_blocker.unblock():
        for connection in connections.all():
            connection.close()


@pytest.fixture(autouse=True)
def reset_db_connections(db):
    """Ensure database connections are properly closed after each test."""
    yield
    # Close database connections after each test
    for connection in connections.all():
        connection.close()


# ============================================================================
# USER FIXTURES
# ============================================================================

@pytest.fixture
def regular_user(db):
    """Create a regular (non-staff) user."""
    user = User.objects.create_user(
        username='regularuser',
        email='regular@example.com',
        password='testpass123'
    )
    return user


@pytest.fixture
def staff_user(db):
    """Create a staff (admin) user."""
    user = User.objects.create_user(
        username='staffuser',
        email='staff@example.com',
        password='testpass123',
        is_staff=True
    )
    return user


@pytest.fixture
def superuser(db):
    """Create a superuser."""
    user = User.objects.create_superuser(
        username='superuser',
        email='super@example.com',
        password='testpass123'
    )
    return user


@pytest.fixture
def another_user(db):
    """Create another regular user for permission testing."""
    user = User.objects.create_user(
        username='anotheruser',
        email='another@example.com',
        password='testpass123'
    )
    return user


# ============================================================================
# API CLIENT FIXTURES
# ============================================================================

@pytest.fixture
def api_client():
    """Return an unauthenticated API client."""
    return APIClient()


@pytest.fixture
def authenticated_client(api_client, regular_user):
    """Return an API client authenticated as a regular user."""
    api_client.force_authenticate(user=regular_user)
    return api_client


@pytest.fixture
def staff_client(api_client, staff_user):
    """Return an API client authenticated as a staff user."""
    api_client.force_authenticate(user=staff_user)
    return api_client


@pytest.fixture
def superuser_client(api_client, superuser):
    """Return an API client authenticated as a superuser."""
    api_client.force_authenticate(user=superuser)
    return api_client


# ============================================================================
# CLIENT AND SCHEME FIXTURES
# ============================================================================

@pytest.fixture
def corporate_client(db):
    """Create a basic corporate client."""
    client = CorporateClient.objects.create(name='Test Client')
    return client


@pytest.fixture
def corporate_client_with_user(db, regular_user):
    """Create a corporate client with a user assigned."""
    client = CorporateClient.objects.create(name='Client With User')
    client.users.add(regular_user)
    return client


@pytest.fixture
def another_corporate_client(db):
    """Create another corporate client for permission testing."""
    client = CorporateClient.objects.create(name='Another Client')
    return client


@pytest.fixture
def scheme(db, corporate_client):
    """Create a scheme for the corporate client."""
    scheme = Scheme.objects.create(
        client=corporate_client,
        scheme_id='SCHEME001',
        name='Test Scheme',
        grouping='Test Group'
    )
    return scheme


@pytest.fixture
def multiple_schemes(db, corporate_client):
    """Create multiple schemes for testing."""
    schemes = []
    for i in range(3):
        scheme = Scheme.objects.create(
            client=corporate_client,
            scheme_id=f'SCHEME{i:03d}',
            name=f'Test Scheme {i}',
            grouping=f'Group {i % 2}'
        )
        schemes.append(scheme)
    return schemes


# ============================================================================
# RULE AND RULE GROUP FIXTURES
# ============================================================================

@pytest.fixture
def rule_group(db, corporate_client):
    """Create a basic rule group."""
    group = RuleGroup.objects.create(
        client=corporate_client,
        name='Test Rule Group',
        description='A test rule group',
        is_active=True
    )
    return group


@pytest.fixture
def global_rule_group(db, corporate_client):
    """Create a global rule group."""
    group = RuleGroup.objects.create(
        client=corporate_client,
        name='Global Rule Group',
        description='A global rule group',
        is_active=True,
        is_global=True
    )
    return group


@pytest.fixture
def standard_rule(db, corporate_client, rule_group):
    """Create a standard rule with simple conditions."""
    rule = Rule.objects.create(
        client=corporate_client,
        group=rule_group,
        name='Status Check Rule',
        description='Check if job status is Done',
        rule_type='STANDARD',
        conditions={
            'field': 'job_status',
            'operator': 'equals',
            'value': 'Done'
        },
        action={'type': 'highlight', 'color': 'green'},
        order=1,
        is_active=True
    )
    return rule


@pytest.fixture
def delete_rule(db, corporate_client, rule_group):
    """Create a delete rule."""
    rule = Rule.objects.create(
        client=corporate_client,
        group=rule_group,
        name='Delete Admin Jobs',
        description='Delete jobs marked as admin',
        rule_type='STANDARD',
        conditions={
            'field': 'job_is_admin',
            'operator': 'equals',
            'value': 'True'
        },
        action={'type': 'delete'},
        order=2,
        is_active=True
    )
    return rule


@pytest.fixture
def complex_rule(db, corporate_client, rule_group):
    """Create a rule with complex nested conditions."""
    rule = Rule.objects.create(
        client=corporate_client,
        group=rule_group,
        name='Complex Rule',
        description='A rule with nested AND/OR conditions',
        rule_type='STANDARD',
        conditions={
            'operator': 'AND',
            'conditions': [
                {'field': 'job_status', 'operator': 'equals', 'value': 'Done'},
                {
                    'operator': 'OR',
                    'conditions': [
                        {'field': 'job_dept', 'operator': 'equals', 'value': 'Sales'},
                        {'field': 'job_dept', 'operator': 'equals', 'value': 'Marketing'}
                    ]
                }
            ]
        },
        action={'type': 'highlight', 'color': 'yellow'},
        order=3,
        is_active=True
    )
    return rule


@pytest.fixture
def ai_rule(db, corporate_client, rule_group):
    """Create an AI-based rule."""
    rule = Rule.objects.create(
        client=corporate_client,
        group=rule_group,
        name='AI Categorization Rule',
        description='Use AI to categorize job subject',
        rule_type='AI',
        ai_prompt='Analyze the job subject and determine if it relates to travel. Return "TRAVEL" or "OTHER".',
        action={'type': 'update', 'field': 'job_type', 'use_ai': True},
        order=4,
        is_active=True
    )
    return rule


@pytest.fixture
def update_rule(db, corporate_client, rule_group):
    """Create an update rule that modifies a field."""
    rule = Rule.objects.create(
        client=corporate_client,
        group=rule_group,
        name='Update Status Rule',
        description='Update status when conditions match',
        rule_type='STANDARD',
        conditions={
            'field': 'job_booking_status',
            'operator': 'equals',
            'value': 'Pending'
        },
        action={
            'type': 'update',
            'updates': [
                {'field': 'job_booking_status', 'value': 'Confirmed'}
            ]
        },
        order=5,
        is_active=True
    )
    return rule


@pytest.fixture
def split_rule(db, corporate_client, rule_group):
    """Create a split rule that creates multiple records."""
    rule = Rule.objects.create(
        client=corporate_client,
        group=rule_group,
        name='Split by Department',
        description='Split records by department',
        rule_type='STANDARD',
        conditions={
            'field': 'job_dept',
            'operator': 'contains',
            'value': ','
        },
        action={
            'type': 'split',
            'split_field': 'job_dept',
            'delimiter': ','
        },
        order=6,
        is_active=True
    )
    return rule


# ============================================================================
# JOB AND CONCIERGE ITEM FIXTURES
# ============================================================================

@pytest.fixture
def job(db, corporate_client):
    """Create a basic job."""
    job = Job.objects.create(
        client=corporate_client,
        job_id='JOB001',
        member_scheme_id='SCHEME001',
        member_scheme_name='Test Scheme',
        job_status='Open',
        job_subject='Test Job Subject',
        job_dept='Sales',
        job_type='Standard',
        job_brief_date='2024-01-15',
        job_close_date='2024-01-20',
        raw_data={
            'job_id': 'JOB001',
            'member_scheme_id': 'SCHEME001',
            'job_status': 'Open',
            'job_subject': 'Test Job Subject',
            'job_dept': 'Sales'
        }
    )
    return job


@pytest.fixture
def multiple_jobs(db, corporate_client):
    """Create multiple jobs for testing."""
    jobs = []
    statuses = ['Open', 'Done', 'Pending', 'Cancelled']
    depts = ['Sales', 'Marketing', 'Support', 'Operations']
    
    for i in range(10):
        job = Job.objects.create(
            client=corporate_client,
            job_id=f'JOB{i:03d}',
            member_scheme_id='SCHEME001',
            member_scheme_name='Test Scheme',
            job_status=statuses[i % len(statuses)],
            job_subject=f'Test Job Subject {i}',
            job_dept=depts[i % len(depts)],
            job_is_admin='True' if i % 5 == 0 else 'False',
            job_brief_date=f'2024-01-{15 + i}',
            raw_data={
                'job_id': f'JOB{i:03d}',
                'job_status': statuses[i % len(statuses)],
                'job_dept': depts[i % len(depts)],
                'job_is_admin': 'True' if i % 5 == 0 else 'False'
            }
        )
        jobs.append(job)
    return jobs


@pytest.fixture
def cleansed_job(db, corporate_client):
    """Create a job that has been cleansed."""
    job = Job.objects.create(
        client=corporate_client,
        job_id='JOB_CLEANSED',
        member_scheme_id='SCHEME001',
        job_status='Done',
        job_subject='Cleansed Job',
        is_cleansed=True,
        raw_data={'job_id': 'JOB_CLEANSED', 'job_status': 'Open'},
        cleansed_data={'job_id': 'JOB_CLEANSED', 'job_status': 'Done'},
        cleansing_log=[
            {
                'rule': 'Status Update',
                'action': 'update',
                'changes': {'job_status': {'old': 'Open', 'new': 'Done'}}
            }
        ]
    )
    return job


@pytest.fixture
def concierge_item(db, corporate_client):
    """Create a basic concierge item."""
    item = ConciergeItem.objects.create(
        client=corporate_client,
        summary_id='SUMM001',
        concierge_item_id='CI001',
        task_id='TASK001',
        scheme_id='SCHEME001',
        scheme_name='Test Scheme',
        concierge_item_subject='Test Concierge Item',
        concierge_item_status_name='Open',
        concierge_item_created_time_est='2024-01-15 10:00:00',
        raw_data={
            'summary_id': 'SUMM001',
            'concierge_item_id': 'CI001',
            'concierge_item_status_name': 'Open'
        }
    )
    return item


@pytest.fixture
def multiple_concierge_items(db, corporate_client):
    """Create multiple concierge items for testing."""
    items = []
    statuses = ['Open', 'Closed', 'Pending', 'In Progress']
    
    for i in range(10):
        item = ConciergeItem.objects.create(
            client=corporate_client,
            summary_id=f'SUMM{i:03d}',
            concierge_item_id=f'CI{i:03d}',
            task_id=f'TASK{i:03d}',
            scheme_id='SCHEME001',
            scheme_name='Test Scheme',
            concierge_item_subject=f'Concierge Item {i}',
            concierge_item_status_name=statuses[i % len(statuses)],
            concierge_item_created_time_est=f'2024-01-{15 + i} 10:00:00',
            raw_data={
                'summary_id': f'SUMM{i:03d}',
                'concierge_item_id': f'CI{i:03d}',
                'concierge_item_status_name': statuses[i % len(statuses)]
            }
        )
        items.append(item)
    return items


# ============================================================================
# CLEANSE RUN FIXTURES
# ============================================================================

@pytest.fixture
def cleanse_run(db, corporate_client, staff_user):
    """Create a basic cleanse run."""
    run = CleanseRun.objects.create(
        client=corporate_client,
        dataset_type='job',
        start_date=date.today() - timedelta(days=30),
        end_date=date.today(),
        mode='replace',
        status='pending',
        created_by=staff_user
    )
    return run


@pytest.fixture
def completed_cleanse_run(db, corporate_client, staff_user, rule_group):
    """Create a completed cleanse run with stats."""
    run = CleanseRun.objects.create(
        client=corporate_client,
        dataset_type='job',
        start_date=date.today() - timedelta(days=30),
        end_date=date.today(),
        mode='replace',
        status='completed',
        rule_groups_applied=[{'id': rule_group.id, 'name': rule_group.name}],
        stats={
            'processed': 100,
            'changes': 25,
            'deleted': 5,
            'split': 3,
            'skipped': 10
        },
        created_by=staff_user
    )
    return run


@pytest.fixture
def committed_cleanse_run(db, corporate_client, staff_user):
    """Create a committed (locked) cleanse run."""
    from django.utils import timezone
    run = CleanseRun.objects.create(
        client=corporate_client,
        dataset_type='job',
        start_date=date.today() - timedelta(days=60),
        end_date=date.today() - timedelta(days=31),
        mode='replace',
        status='completed',
        is_committed=True,
        committed_by=staff_user,
        committed_at=timezone.now(),
        created_by=staff_user
    )
    return run


# ============================================================================
# APPROVAL PERIOD FIXTURES
# ============================================================================

@pytest.fixture
def approval_period(db, corporate_client, staff_user):
    """Create a basic approval period."""
    period = ApprovalPeriod.objects.create(
        client=corporate_client,
        dataset_type='job',
        start_date=date.today() - timedelta(days=30),
        end_date=date.today(),
        status='open',
        created_by=staff_user
    )
    return period


@pytest.fixture
def locked_approval_period(db, corporate_client, staff_user):
    """Create a locked approval period."""
    from django.utils import timezone
    period = ApprovalPeriod.objects.create(
        client=corporate_client,
        dataset_type='job',
        start_date=date.today() - timedelta(days=60),
        end_date=date.today() - timedelta(days=31),
        status='locked',
        locked_by=staff_user,
        locked_at=timezone.now(),
        lock_reason='Monthly billing period locked',
        created_by=staff_user
    )
    return period


@pytest.fixture
def submitted_approval_period(db, corporate_client, staff_user):
    """Create a submitted approval period."""
    from django.utils import timezone
    period = ApprovalPeriod.objects.create(
        client=corporate_client,
        dataset_type='job',
        start_date=date.today() - timedelta(days=90),
        end_date=date.today() - timedelta(days=61),
        status='submitted',
        locked_by=staff_user,
        locked_at=timezone.now() - timedelta(days=7),
        submitted_by=staff_user,
        submitted_at=timezone.now(),
        submission_notes='Ready for client review',
        created_by=staff_user
    )
    return period


# ============================================================================
# UTILITY FIXTURES
# ============================================================================

@pytest.fixture
def sample_csv_data():
    """Return sample CSV data for upload testing."""
    return """job_id,member_scheme_id,member_scheme_name,job_status,job_subject,job_dept
JOB001,SCHEME001,Test Scheme,Open,Test Subject 1,Sales
JOB002,SCHEME001,Test Scheme,Done,Test Subject 2,Marketing
JOB003,SCHEME002,Another Scheme,Pending,Test Subject 3,Support
"""


@pytest.fixture
def sample_concierge_csv_data():
    """Return sample concierge CSV data for upload testing."""
    return """summary_id,concierge_item_id,task_id,scheme_id,scheme_name,concierge_item_subject,concierge_item_status_name
SUMM001,CI001,TASK001,SCHEME001,Test Scheme,Concierge Item 1,Open
SUMM002,CI002,TASK002,SCHEME001,Test Scheme,Concierge Item 2,Closed
SUMM003,CI003,TASK003,SCHEME002,Another Scheme,Concierge Item 3,In Progress
"""


@pytest.fixture
def date_range():
    """Return a common date range for testing."""
    return {
        'start_date': date.today() - timedelta(days=30),
        'end_date': date.today()
    }
