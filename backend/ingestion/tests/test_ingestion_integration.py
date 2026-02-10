"""
Integration tests for ingestion service with mocked Snowflake.
"""
import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock

from django.utils import timezone

from ingestion.models import IngestionRun, IngestionRunLog, IngestionWatermark
from ingestion.services import IngestionService
from clients.models import CorporateClient, Scheme
from jobs.models import Job, ConciergeItem


class MockSnowflakeClient:
    """Mock Snowflake client for testing."""
    
    def __init__(self, data: list[list[dict]] = None):
        """
        Initialize with data to return.
        
        Args:
            data: List of batches, each batch is a list of record dicts
        """
        self.data = data or []
        self.queries_executed = []
    
    def fetch_paginated(self, query, params=None, batch_size=None):
        """Yield mock batches."""
        self.queries_executed.append({'query': query, 'params': params})
        for batch in self.data:
            yield batch
    
    def build_incremental_query(self, table, watermark_field, 
                                 watermark_start, watermark_end,
                                 client_filter_field=None, client_filter_value=None):
        """Return mock query."""
        query = f"SELECT * FROM {table}"
        params = {
            'watermark_start': watermark_start,
            'watermark_end': watermark_end,
        }
        return query, params


@pytest.fixture
def mock_snowflake_client():
    """Create a mock Snowflake client."""
    return MockSnowflakeClient()


@pytest.fixture
def ingestion_service(mock_snowflake_client):
    """Create ingestion service with mock client."""
    return IngestionService(snowflake_client=mock_snowflake_client)


@pytest.fixture
def sample_job_batch():
    """Sample batch of job records from Snowflake."""
    return [
        {
            'JOB_ID': 'JOB001',
            'MEMBER_SCHEME_ID': 'SCH001',
            'MEMBER_SCHEME_NAME': 'Test Scheme',
            'MEMBER_SCHEME_GROUP': 'Test Client',
            'JOB_BRIEF_DATE': '2024-01-15',
            'JOB_STATUS': 'Open',
            'JOB_SUBJECT': 'Test Job 1',
        },
        {
            'JOB_ID': 'JOB002',
            'MEMBER_SCHEME_ID': 'SCH001',
            'MEMBER_SCHEME_NAME': 'Test Scheme',
            'MEMBER_SCHEME_GROUP': 'Test Client',
            'JOB_BRIEF_DATE': '2024-01-16',
            'JOB_STATUS': 'Done',
            'JOB_SUBJECT': 'Test Job 2',
        },
    ]


@pytest.fixture
def sample_concierge_batch():
    """Sample batch of concierge records from Snowflake."""
    return [
        {
            'SUMMARY_ID': 'SUMM001',
            'CONCIERGE_ITEM_ID': 'CI001',
            'TASK_ID': 'TASK001',
            'SCHEME_ID': 'SCH001',
            'SCHEME_NAME': 'Test Scheme',
            'SCHEME_GROUPING': 'Test Client',
            'CONCIERGE_ITEM_SUBJECT': 'Test Item 1',
            'CONCIERGE_ITEM_STATUS_NAME': 'Open',
            'CONCIERGE_ITEM_CREATED_TIME_EST': '2024-01-15 10:00:00',
        },
    ]


@pytest.mark.django_db
class TestIngestionServiceIntegration:
    """Integration tests for IngestionService."""
    
    def test_ingest_jobs_creates_records(self, sample_job_batch):
        """Jobs ingestion creates new Job records."""
        # Setup mock client
        mock_client = MockSnowflakeClient(data=[sample_job_batch])
        service = IngestionService(snowflake_client=mock_client)
        
        # Create run
        run = IngestionRun.objects.create(
            source='jobs',
            trigger='manual',
            status='running'
        )
        
        # Run ingestion
        stats = service.ingest_jobs(
            run=run,
            watermark_start=datetime(2024, 1, 1),
            watermark_end=datetime(2024, 1, 31)
        )
        
        # Verify results
        assert stats['total'] == 2
        assert stats['inserted'] == 2
        assert stats['skipped'] == 0
        assert stats['errors'] == 0
        
        # Verify jobs created
        assert Job.objects.filter(job_id='JOB001').exists()
        assert Job.objects.filter(job_id='JOB002').exists()
        
        # Verify client auto-created
        assert CorporateClient.objects.filter(name='Test Client').exists()
        
        # Verify scheme auto-created
        assert Scheme.objects.filter(scheme_id='SCH001').exists()
    
    def test_ingest_jobs_skips_existing(self, sample_job_batch):
        """Jobs ingestion skips records that already exist."""
        # Create existing client and job
        client = CorporateClient.objects.create(name='Test Client')
        Job.objects.create(
            client=client,
            job_id='JOB001',
            raw_data={}
        )
        
        mock_client = MockSnowflakeClient(data=[sample_job_batch])
        service = IngestionService(snowflake_client=mock_client)
        
        run = IngestionRun.objects.create(
            source='jobs',
            trigger='manual',
            status='running'
        )
        
        stats = service.ingest_jobs(run=run)
        
        # JOB001 should be skipped, JOB002 inserted
        assert stats['inserted'] == 1
        assert stats['skipped'] == 1
        
        # Verify only one job with JOB001
        assert Job.objects.filter(job_id='JOB001').count() == 1
    
    def test_ingest_jobs_logs_actions(self, sample_job_batch):
        """Jobs ingestion creates log entries for each record."""
        mock_client = MockSnowflakeClient(data=[sample_job_batch])
        service = IngestionService(snowflake_client=mock_client)
        
        run = IngestionRun.objects.create(
            source='jobs',
            trigger='manual',
            status='running'
        )
        
        service.ingest_jobs(run=run)
        
        # Verify logs created
        logs = IngestionRunLog.objects.filter(run=run)
        assert logs.count() == 2
        assert logs.filter(action='insert').count() == 2
    
    def test_ingest_concierge_creates_records(self, sample_concierge_batch):
        """Concierge ingestion creates new ConciergeItem records."""
        mock_client = MockSnowflakeClient(data=[sample_concierge_batch])
        service = IngestionService(snowflake_client=mock_client)
        
        run = IngestionRun.objects.create(
            source='concierge',
            trigger='manual',
            status='running'
        )
        
        stats = service.ingest_concierge(run=run)
        
        assert stats['inserted'] == 1
        assert ConciergeItem.objects.filter(
            summary_id='SUMM001',
            concierge_item_id='CI001',
            task_id='TASK001'
        ).exists()
    
    def test_watermark_updates_on_success(self, sample_job_batch):
        """Watermark is updated after successful ingestion."""
        mock_client = MockSnowflakeClient(data=[sample_job_batch])
        service = IngestionService(snowflake_client=mock_client)
        
        run = IngestionRun.objects.create(
            source='jobs',
            trigger='manual',
            status='running'
        )
        
        watermark_end = timezone.now()
        service.ingest_jobs(run=run, watermark_end=watermark_end)
        
        # Verify watermark stored
        watermark = IngestionWatermark.objects.get(source='jobs')
        assert watermark.last_watermark == watermark_end
        assert watermark.last_run == run
    
    def test_auto_create_client(self, sample_job_batch):
        """Client is auto-created when it doesn't exist."""
        mock_client = MockSnowflakeClient(data=[sample_job_batch])
        service = IngestionService(snowflake_client=mock_client)
        
        # Ensure no client exists
        assert not CorporateClient.objects.filter(name='Test Client').exists()
        
        run = IngestionRun.objects.create(
            source='jobs',
            trigger='manual',
            status='running'
        )
        
        stats = service.ingest_jobs(run=run)
        
        # Client should be auto-created
        assert CorporateClient.objects.filter(name='Test Client').exists()
        assert stats['clients_created'] == 1
    
    def test_auto_create_scheme(self, sample_job_batch):
        """Scheme is auto-created when it doesn't exist."""
        mock_client = MockSnowflakeClient(data=[sample_job_batch])
        service = IngestionService(snowflake_client=mock_client)
        
        run = IngestionRun.objects.create(
            source='jobs',
            trigger='manual',
            status='running'
        )
        
        stats = service.ingest_jobs(run=run)
        
        # Scheme should be auto-created
        assert Scheme.objects.filter(scheme_id='SCH001').exists()
        assert stats['schemes_created'] == 1
    
    def test_batch_processing(self):
        """Large datasets are processed in batches."""
        # Create 3 batches of 2 records each
        batches = [
            [{'JOB_ID': f'JOB00{i}', 'MEMBER_SCHEME_GROUP': 'Test Client'} 
             for i in range(1, 3)],
            [{'JOB_ID': f'JOB00{i}', 'MEMBER_SCHEME_GROUP': 'Test Client'} 
             for i in range(3, 5)],
            [{'JOB_ID': f'JOB00{i}', 'MEMBER_SCHEME_GROUP': 'Test Client'} 
             for i in range(5, 7)],
        ]
        
        mock_client = MockSnowflakeClient(data=batches)
        service = IngestionService(snowflake_client=mock_client)
        
        run = IngestionRun.objects.create(
            source='jobs',
            trigger='manual',
            status='running'
        )
        
        stats = service.ingest_jobs(run=run)
        
        # All 6 records should be processed
        assert stats['total'] == 6
        assert stats['inserted'] == 6


@pytest.mark.django_db
class TestDistributedLocking:
    """Test distributed locking behavior."""
    
    def test_lock_prevents_concurrent_runs(self):
        """Second task should be skipped when lock is held."""
        from ingestion.tasks import acquire_lock, release_lock
        
        lock_name = 'test_lock'
        
        # First acquire should succeed
        assert acquire_lock(lock_name, timeout=10) is True
        
        # Second acquire should fail
        assert acquire_lock(lock_name, timeout=10) is False
        
        # Release and verify
        release_lock(lock_name)
        
        # Now should succeed again
        assert acquire_lock(lock_name, timeout=10) is True
        release_lock(lock_name)
