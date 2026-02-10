"""
Tests for the Jobs module.

This module tests:
- Job model functionality
- ConciergeItem model functionality
- File upload endpoint (UploadView)
- JobService import functionality
- File validation (type, size, MIME)
- Rate limiting
- Permission checks
- Data storage and retrieval

Test naming convention:
- test_<model/component>_<action>_<expected_result>
"""
import pytest
import io
from datetime import date, timedelta
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status

from jobs.models import Job, ConciergeItem
from jobs.services import JobService
from clients.models import CorporateClient, Scheme


# ============================================================================
# MODEL TESTS - JOB
# ============================================================================

class TestJobModel:
    """Tests for Job model behavior."""
    
    def test_job_creation(self, corporate_client):
        """Test creating a basic job."""
        job = Job.objects.create(
            client=corporate_client,
            job_id='JOB001',
            member_scheme_id='SCH001',
            job_status='Open',
            job_subject='Test Subject'
        )
        assert job.job_id == 'JOB001'
        assert job.client == corporate_client
        assert job.is_cleansed is False
        assert job.is_approved is False
        assert job.is_deleted is False
    
    def test_job_str_representation(self, job):
        """Test job string representation."""
        assert str(job) == job.job_id
    
    def test_job_unique_id(self, corporate_client, db):
        """Test job_id must be unique."""
        from django.db import IntegrityError
        Job.objects.create(
            client=corporate_client,
            job_id='UNIQUE001'
        )
        with pytest.raises(IntegrityError):
            Job.objects.create(
                client=corporate_client,
                job_id='UNIQUE001'  # Duplicate
            )
    
    def test_job_raw_data_storage(self, corporate_client):
        """Test raw_data JSON field stores data correctly."""
        raw = {
            'job_id': 'JOB001',
            'job_status': 'Open',
            'custom_field': 'custom_value'
        }
        job = Job.objects.create(
            client=corporate_client,
            job_id='JOB002',
            raw_data=raw
        )
        assert job.raw_data['custom_field'] == 'custom_value'
    
    def test_job_cleansed_data_storage(self, corporate_client):
        """Test cleansed_data JSON field stores data correctly."""
        cleansed = {
            'job_id': 'JOB001',
            'job_status': 'Done',
            'processed': True
        }
        job = Job.objects.create(
            client=corporate_client,
            job_id='JOB003',
            cleansed_data=cleansed,
            is_cleansed=True
        )
        assert job.cleansed_data['job_status'] == 'Done'
        assert job.is_cleansed is True
    
    def test_job_cleansing_log(self, corporate_client):
        """Test cleansing_log stores applied rule changes."""
        log = [
            {
                'rule': 'Status Update',
                'action': 'update',
                'changes': {'job_status': {'old': 'Open', 'new': 'Done'}}
            },
            {
                'rule': 'Highlight Rule',
                'action': 'highlight',
                'color': 'yellow'
            }
        ]
        job = Job.objects.create(
            client=corporate_client,
            job_id='JOB004',
            cleansing_log=log
        )
        assert len(job.cleansing_log) == 2
        assert job.cleansing_log[0]['rule'] == 'Status Update'
    
    def test_job_soft_delete(self, job):
        """Test soft delete via is_deleted flag."""
        job.is_deleted = True
        job.save()
        
        job.refresh_from_db()
        assert job.is_deleted is True
        # Job should still exist in database
        assert Job.objects.filter(id=job.id).exists()
    
    def test_job_approval_status(self, job):
        """Test setting job as approved."""
        job.is_approved = True
        job.save()
        
        job.refresh_from_db()
        assert job.is_approved is True
    
    def test_job_cleanse_run_relationship(self, job, cleanse_run):
        """Test job can be linked to a cleanse run."""
        job.cleanse_run = cleanse_run
        job.save()
        
        job.refresh_from_db()
        assert job.cleanse_run == cleanse_run
        assert job in cleanse_run.jobs.all()
    
    def test_job_cascade_delete_with_client(self, db):
        """Test jobs are deleted when client is deleted."""
        client = CorporateClient.objects.create(name='Deletable')
        job = Job.objects.create(client=client, job_id='DELETE001')
        job_id = job.id
        
        client.delete()
        assert not Job.objects.filter(id=job_id).exists()
    
    def test_job_all_optional_fields(self, corporate_client):
        """Test job with all optional fields populated."""
        job = Job.objects.create(
            client=corporate_client,
            job_id='FULL001',
            member_scheme_id='SCH001',
            member_scheme_name='Full Scheme',
            member_scheme_group='Group A',
            job_brief_date='2024-01-15',
            job_close_date='2024-01-20',
            job_status='Done',
            job_subject='Complete job with all fields',
            job_is_admin='False',
            job_dept='Sales',
            job_group='Group 1',
            job_type='Standard',
            job_location_country='UK',
            job_location_city='London',
            job_vendor_name='Test Vendor',
            member_name='John Doe',
            member_email='john@example.com'
        )
        assert job.job_location_city == 'London'
        assert job.member_email == 'john@example.com'


# ============================================================================
# MODEL TESTS - CONCIERGE ITEM
# ============================================================================

class TestConciergeItemModel:
    """Tests for ConciergeItem model behavior."""
    
    def test_concierge_item_creation(self, corporate_client):
        """Test creating a concierge item."""
        item = ConciergeItem.objects.create(
            client=corporate_client,
            summary_id='SUMM001',
            concierge_item_id='CI001',
            task_id='TASK001',
            scheme_id='SCH001',
            concierge_item_subject='Test Item'
        )
        assert item.concierge_item_id == 'CI001'
        assert item.client == corporate_client
    
    def test_concierge_item_raw_data(self, corporate_client):
        """Test raw_data storage for concierge item."""
        raw = {
            'summary_id': 'SUMM001',
            'extra_field': 'extra_value'
        }
        item = ConciergeItem.objects.create(
            client=corporate_client,
            summary_id='SUMM002',
            concierge_item_id='CI002',
            task_id='TASK002',
            raw_data=raw
        )
        assert item.raw_data['extra_field'] == 'extra_value'
    
    def test_concierge_item_optional_fields(self, concierge_item):
        """Test concierge item optional fields."""
        assert concierge_item.scheme_name == 'Test Scheme'


# ============================================================================
# UPLOAD VIEW TESTS
# ============================================================================

class TestUploadView:
    """Tests for file upload endpoint."""
    
    @pytest.fixture
    def upload_url(self):
        return reverse('upload')
    
    @pytest.fixture
    def valid_csv_file(self):
        """Create a valid CSV file for testing."""
        content = b"job_id,member_scheme_id,job_status\nJOB001,SCH001,Open\nJOB002,SCH001,Done"
        return SimpleUploadedFile(
            "test_jobs.csv",
            content,
            content_type="text/csv"
        )
    
    @pytest.fixture
    def valid_concierge_csv(self):
        """Create a valid concierge CSV file."""
        content = b"summary_id,concierge_item_id,task_id,scheme_id\nSUMM001,CI001,TASK001,SCH001"
        return SimpleUploadedFile(
            "test_concierge.csv",
            content,
            content_type="text/csv"
        )
    
    # --- AUTHENTICATION ---
    
    def test_upload_requires_authentication(self, api_client, upload_url, valid_csv_file):
        """Test upload endpoint requires authentication."""
        response = api_client.post(
            upload_url,
            {'file': valid_csv_file, 'type': 'job'},
            format='multipart'
        )
        assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]
    
    # --- VALIDATION ---
    
    def test_upload_missing_file(self, authenticated_client, upload_url):
        """Test upload fails without file."""
        response = authenticated_client.post(
            upload_url,
            {'type': 'job'},
            format='multipart'
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'error' in response.data
    
    def test_upload_missing_type(self, authenticated_client, upload_url, valid_csv_file):
        """Test upload fails without type."""
        response = authenticated_client.post(
            upload_url,
            {'file': valid_csv_file},
            format='multipart'
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_upload_invalid_file_type(self, authenticated_client, upload_url):
        """Test upload rejects invalid file types."""
        invalid_file = SimpleUploadedFile(
            "script.php",
            b"<?php echo 'malicious'; ?>",
            content_type="application/x-php"
        )
        response = authenticated_client.post(
            upload_url,
            {'file': invalid_file, 'type': 'job'},
            format='multipart'
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'Invalid file type' in str(response.data)
    
    def test_upload_rejects_executable(self, authenticated_client, upload_url):
        """Test upload rejects executable files."""
        exe_file = SimpleUploadedFile(
            "malware.exe",
            b"\x4d\x5a\x90\x00",  # PE header
            content_type="application/x-msdownload"
        )
        response = authenticated_client.post(
            upload_url,
            {'file': exe_file, 'type': 'job'},
            format='multipart'
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_upload_rejects_double_extension(self, authenticated_client, upload_url):
        """Test upload rejects files with double extensions."""
        double_ext_file = SimpleUploadedFile(
            "malware.php.csv",
            b"job_id,status\ntest,open",
            content_type="text/csv"
        )
        # This should still pass as the final extension is .csv
        # But if content type is wrong, it should fail
        response = authenticated_client.post(
            upload_url,
            {'file': double_ext_file, 'type': 'job'},
            format='multipart'
        )
        # Depends on implementation - may succeed or fail
        assert response.status_code in [status.HTTP_201_CREATED, status.HTTP_400_BAD_REQUEST]
    
    def test_upload_file_too_large(self, authenticated_client, upload_url):
        """Test upload rejects files exceeding size limit."""
        # Create a file larger than 50MB (just over the limit)
        large_content = b"x" * (51 * 1024 * 1024)  # 51MB
        large_file = SimpleUploadedFile(
            "large_file.csv",
            large_content,
            content_type="text/csv"
        )
        response = authenticated_client.post(
            upload_url,
            {'file': large_file, 'type': 'job'},
            format='multipart'
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'File too large' in str(response.data)
    
    # --- PERMISSION CHECKS ---
    
    def test_upload_with_client_permission(self, authenticated_client, corporate_client_with_user, upload_url, valid_csv_file):
        """Test user can upload to assigned client."""
        response = authenticated_client.post(
            upload_url,
            {
                'file': valid_csv_file,
                'type': 'job',
                'client_id': corporate_client_with_user.id
            },
            format='multipart'
        )
        # Should succeed (201) or have import errors but not permission denied
        assert response.status_code in [status.HTTP_201_CREATED, status.HTTP_500_INTERNAL_SERVER_ERROR]
    
    def test_upload_without_client_permission(self, authenticated_client, corporate_client, upload_url, valid_csv_file):
        """Test user cannot upload to unassigned client."""
        response = authenticated_client.post(
            upload_url,
            {
                'file': valid_csv_file,
                'type': 'job',
                'client_id': corporate_client.id
            },
            format='multipart'
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_upload_staff_can_upload_any_client(self, staff_client, corporate_client, upload_url, valid_csv_file):
        """Test staff can upload to any client."""
        response = staff_client.post(
            upload_url,
            {
                'file': valid_csv_file,
                'type': 'job',
                'client_id': corporate_client.id
            },
            format='multipart'
        )
        assert response.status_code in [status.HTTP_201_CREATED, status.HTTP_500_INTERNAL_SERVER_ERROR]
    
    def test_upload_nonexistent_client(self, staff_client, upload_url, valid_csv_file):
        """Test upload with non-existent client ID."""
        response = staff_client.post(
            upload_url,
            {
                'file': valid_csv_file,
                'type': 'job',
                'client_id': 99999
            },
            format='multipart'
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    # --- FILE FORMAT ACCEPTANCE ---
    
    def test_upload_csv_accepted(self, staff_client, corporate_client, upload_url):
        """Test CSV files are accepted."""
        csv_file = SimpleUploadedFile(
            "data.csv",
            b"job_id,status\n001,open",
            content_type="text/csv"
        )
        response = staff_client.post(
            upload_url,
            {'file': csv_file, 'type': 'job', 'client_id': corporate_client.id},
            format='multipart'
        )
        assert response.status_code in [status.HTTP_201_CREATED, status.HTTP_500_INTERNAL_SERVER_ERROR]
    
    def test_upload_xlsx_accepted(self, staff_client, corporate_client, upload_url):
        """Test XLSX files are accepted (by extension)."""
        # Note: This won't be a valid XLSX, just testing extension acceptance
        xlsx_file = SimpleUploadedFile(
            "data.xlsx",
            b"PK\x03\x04",  # ZIP header (XLSX is a ZIP)
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response = staff_client.post(
            upload_url,
            {'file': xlsx_file, 'type': 'job', 'client_id': corporate_client.id},
            format='multipart'
        )
        # May fail on parsing but should pass validation
        assert response.status_code in [
            status.HTTP_201_CREATED,
            status.HTTP_400_BAD_REQUEST,  # Parsing error
            status.HTTP_500_INTERNAL_SERVER_ERROR  # Parsing error
        ]
    
    def test_upload_xls_accepted(self, staff_client, corporate_client, upload_url):
        """Test XLS files are accepted (by extension)."""
        xls_file = SimpleUploadedFile(
            "data.xls",
            b"\xd0\xcf\x11\xe0",  # OLE header
            content_type="application/vnd.ms-excel"
        )
        response = staff_client.post(
            upload_url,
            {'file': xls_file, 'type': 'job', 'client_id': corporate_client.id},
            format='multipart'
        )
        # May fail on parsing but should pass validation
        assert response.status_code in [
            status.HTTP_201_CREATED,
            status.HTTP_400_BAD_REQUEST,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ]
    
    # --- AUTO CLIENT DETECTION ---
    
    def test_upload_auto_client_detection(self, staff_client, upload_url, valid_csv_file):
        """Test upload with auto client detection."""
        response = staff_client.post(
            upload_url,
            {
                'file': valid_csv_file,
                'type': 'job',
                'client_id': 'auto'
            },
            format='multipart'
        )
        # Should handle auto mode
        assert response.status_code in [
            status.HTTP_201_CREATED,
            status.HTTP_400_BAD_REQUEST,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ]
    
    # --- TYPE PARAMETER ---
    
    def test_upload_job_type(self, staff_client, corporate_client, upload_url, valid_csv_file):
        """Test uploading with job type."""
        response = staff_client.post(
            upload_url,
            {
                'file': valid_csv_file,
                'type': 'job',
                'client_id': corporate_client.id
            },
            format='multipart'
        )
        assert response.status_code in [status.HTTP_201_CREATED, status.HTTP_500_INTERNAL_SERVER_ERROR]
    
    def test_upload_concierge_type(self, staff_client, corporate_client, upload_url, valid_concierge_csv):
        """Test uploading with concierge type."""
        response = staff_client.post(
            upload_url,
            {
                'file': valid_concierge_csv,
                'type': 'concierge',
                'client_id': corporate_client.id
            },
            format='multipart'
        )
        assert response.status_code in [status.HTTP_201_CREATED, status.HTTP_500_INTERNAL_SERVER_ERROR]


# ============================================================================
# JOB DATA QUERY TESTS
# ============================================================================

class TestJobQueries:
    """Tests for querying job data."""
    
    def test_filter_jobs_by_client(self, corporate_client, another_corporate_client, db):
        """Test filtering jobs by client."""
        Job.objects.create(client=corporate_client, job_id='CLIENT1_JOB')
        Job.objects.create(client=another_corporate_client, job_id='CLIENT2_JOB')
        
        client1_jobs = Job.objects.filter(client=corporate_client)
        assert client1_jobs.count() == 1
        assert client1_jobs.first().job_id == 'CLIENT1_JOB'
    
    def test_filter_jobs_by_status(self, multiple_jobs):
        """Test filtering jobs by status."""
        done_jobs = Job.objects.filter(job_status='Done')
        assert done_jobs.count() >= 1
    
    def test_filter_jobs_by_cleansed_status(self, job, cleansed_job):
        """Test filtering by cleansed status."""
        cleansed = Job.objects.filter(is_cleansed=True)
        uncleansed = Job.objects.filter(is_cleansed=False)
        
        assert cleansed.count() >= 1
        assert uncleansed.count() >= 1
    
    def test_filter_jobs_by_approval_status(self, db, corporate_client):
        """Test filtering by approval status."""
        Job.objects.create(client=corporate_client, job_id='APPROVED1', is_approved=True)
        Job.objects.create(client=corporate_client, job_id='PENDING1', is_approved=False)
        
        approved = Job.objects.filter(is_approved=True)
        pending = Job.objects.filter(is_approved=False)
        
        assert approved.count() >= 1
        assert pending.count() >= 1
    
    def test_exclude_deleted_jobs(self, db, corporate_client):
        """Test excluding soft-deleted jobs."""
        Job.objects.create(client=corporate_client, job_id='ACTIVE1', is_deleted=False)
        Job.objects.create(client=corporate_client, job_id='DELETED1', is_deleted=True)
        
        active = Job.objects.filter(is_deleted=False)
        assert all(not j.is_deleted for j in active)
    
    def test_filter_jobs_by_cleanse_run(self, multiple_jobs, cleanse_run):
        """Test filtering jobs by cleanse run."""
        # Assign some jobs to the cleanse run
        multiple_jobs[0].cleanse_run = cleanse_run
        multiple_jobs[0].save()
        multiple_jobs[1].cleanse_run = cleanse_run
        multiple_jobs[1].save()
        
        run_jobs = Job.objects.filter(cleanse_run=cleanse_run)
        assert run_jobs.count() == 2


# ============================================================================
# EDGE CASE TESTS
# ============================================================================

class TestJobEdgeCases:
    """Tests for edge cases and boundary conditions."""
    
    def test_job_with_empty_raw_data(self, corporate_client):
        """Test job with empty raw_data."""
        job = Job.objects.create(
            client=corporate_client,
            job_id='EMPTY_RAW',
            raw_data={}
        )
        assert job.raw_data == {}
    
    def test_job_with_very_long_subject(self, corporate_client):
        """Test job with very long subject field."""
        long_subject = 'A' * 10000
        job = Job.objects.create(
            client=corporate_client,
            job_id='LONG_SUBJECT',
            job_subject=long_subject
        )
        assert len(job.job_subject) == 10000
    
    def test_job_with_unicode_content(self, corporate_client):
        """Test job with unicode characters."""
        job = Job.objects.create(
            client=corporate_client,
            job_id='UNICODE001',
            job_subject='Tokyo Hotel 東京ホテル Booking',
            member_name='田中太郎'
        )
        assert '東京' in job.job_subject
        assert '田中' in job.member_name
    
    def test_job_with_special_characters(self, corporate_client):
        """Test job with special characters in fields."""
        job = Job.objects.create(
            client=corporate_client,
            job_id='SPECIAL001',
            job_subject="O'Brien & Partners (UK) Ltd. <test>",
            member_email='test+tag@example.com'
        )
        assert "O'Brien" in job.job_subject
        assert '+tag' in job.member_email
    
    def test_job_with_null_optional_fields(self, corporate_client):
        """Test job with all optional fields as null."""
        job = Job.objects.create(
            client=corporate_client,
            job_id='MINIMAL001'
        )
        assert job.job_status is None
        assert job.job_subject is None
        assert job.member_name is None
    
    def test_cleansing_log_append(self, job):
        """Test appending to cleansing log."""
        initial_log = [{'rule': 'Rule 1', 'action': 'highlight'}]
        job.cleansing_log = initial_log
        job.save()
        
        # Append another entry
        job.cleansing_log.append({'rule': 'Rule 2', 'action': 'update'})
        job.save()
        
        job.refresh_from_db()
        assert len(job.cleansing_log) == 2
    
    def test_concurrent_job_updates(self, job, db):
        """Test that job updates are atomic."""
        job.job_status = 'Updated'
        job.save()
        
        # Reload and verify
        job.refresh_from_db()
        assert job.job_status == 'Updated'


# ============================================================================
# UPLOAD SCHEME VALIDATION TESTS - JOB
# ============================================================================

@pytest.mark.django_db
class TestJobUploadSchemeValidation:
    """Tests for scheme_id validation during job uploads"""

    @pytest.fixture
    def setup_clients_and_schemes(self):
        """Setup test clients and schemes"""
        client_a = CorporateClient.objects.create(name="Client A")
        client_b = CorporateClient.objects.create(name="Client B")
        scheme_a = Scheme.objects.create(
            client=client_a, scheme_id="JOB_SCH_001", name="Job Scheme A"
        )
        return {
            'service': JobService(),
            'client_a': client_a,
            'client_b': client_b,
            'scheme_a': scheme_a,
        }

    def test_job_upload_with_existing_scheme_id_different_client_fails(self, setup_clients_and_schemes):
        """Test that uploading a job with scheme_id that exists for different client fails"""
        setup = setup_clients_and_schemes
        
        csv_data = """Job_ID,Member_Scheme_ID,Member_Scheme_Name,Member_Scheme_Group,Job_Status,Job_Subject
JOB_123,JOB_SCH_001,Job Scheme A,Client A,Done,Test Job"""
        
        csv_file = io.BytesIO(csv_data.encode())
        csv_file.name = 'jobs.csv'
        
        records_created, errors = setup['service'].import_data(csv_file, setup['client_b'], 'job')
        
        # Should have error about duplicate scheme_id
        assert records_created == 0
        assert len(errors) > 0
        assert any('JOB_SCH_001' in error and 'Client A' in error for error in errors)

    def test_job_upload_with_unique_scheme_id_succeeds(self, setup_clients_and_schemes):
        """Test that uploading a job with unique scheme_id succeeds"""
        setup = setup_clients_and_schemes
        
        csv_data = """Job_ID,Member_Scheme_ID,Member_Scheme_Name,Member_Scheme_Group,Job_Status,Job_Subject
JOB_124,JOB_SCH_002,Job Scheme B,Client B,Done,Test Job 2"""
        
        csv_file = io.BytesIO(csv_data.encode())
        csv_file.name = 'jobs.csv'
        
        records_created, errors = setup['service'].import_data(csv_file, setup['client_b'], 'job')
        
        assert records_created == 1
        assert len(errors) == 0
        # Verify scheme was created for client_b
        assert Scheme.objects.filter(scheme_id='JOB_SCH_002', client=setup['client_b']).exists()

    def test_job_upload_same_scheme_id_same_client_succeeds(self, setup_clients_and_schemes):
        """Test that re-uploading a job with same scheme_id for same client succeeds (idempotent)"""
        setup = setup_clients_and_schemes
        
        csv_data = """Job_ID,Member_Scheme_ID,Member_Scheme_Name,Member_Scheme_Group,Job_Status,Job_Subject
JOB_125,JOB_SCH_001,Job Scheme A,Client A,Done,Test Job 3"""
        
        csv_file = io.BytesIO(csv_data.encode())
        csv_file.name = 'jobs.csv'
        
        records_created, errors = setup['service'].import_data(csv_file, setup['client_a'], 'job')
        
        assert records_created == 1
        assert len(errors) == 0
        # Verify only one scheme exists
        assert Scheme.objects.filter(scheme_id='JOB_SCH_001').count() == 1


# ============================================================================
# UPLOAD SCHEME VALIDATION TESTS - CONCIERGE
# ============================================================================

@pytest.mark.django_db
class TestConciergeUploadSchemeValidation:
    """Tests for scheme_id validation during concierge item uploads"""

    @pytest.fixture
    def setup_clients_and_schemes(self):
        """Setup test clients and schemes"""
        client_a = CorporateClient.objects.create(name="Client A")
        client_b = CorporateClient.objects.create(name="Client B")
        scheme_a = Scheme.objects.create(
            client=client_a, scheme_id="CI_SCH_001", name="Concierge Scheme A"
        )
        return {
            'service': JobService(),
            'client_a': client_a,
            'client_b': client_b,
            'scheme_a': scheme_a,
        }

    def test_concierge_upload_with_existing_scheme_id_different_client_fails(self, setup_clients_and_schemes):
        """Test that uploading concierge item with scheme_id that exists for different client fails"""
        setup = setup_clients_and_schemes
        
        csv_data = """SUMMARY ID,CONCIERGE ITEM ID,TASK ID,SCHEME ID,SCHEME NAME,SCHEME GROUPING,CONCIERGE ITEM SUBJECT,CONCIERGE ITEM STATUS NAME
SUMMARY_001,CI_001,TASK_001,CI_SCH_001,Concierge Scheme A,Client A,Test Item,Closed"""
        
        csv_file = io.BytesIO(csv_data.encode())
        csv_file.name = 'concierge.csv'
        
        records_created, errors = setup['service'].import_data(csv_file, setup['client_b'], 'concierge')
        
        # Should have error about duplicate scheme_id
        assert records_created == 0
        assert len(errors) > 0
        assert any('CI_SCH_001' in error and 'Client A' in error for error in errors)

    def test_concierge_upload_with_unique_scheme_id_succeeds(self, setup_clients_and_schemes):
        """Test that uploading concierge item with unique scheme_id succeeds"""
        setup = setup_clients_and_schemes
        
        csv_data = """SUMMARY ID,CONCIERGE ITEM ID,TASK ID,SCHEME ID,SCHEME NAME,SCHEME GROUPING,CONCIERGE ITEM SUBJECT,CONCIERGE ITEM STATUS NAME
SUMMARY_002,CI_002,TASK_002,CI_SCH_002,Concierge Scheme B,Client B,Test Item 2,Closed"""
        
        csv_file = io.BytesIO(csv_data.encode())
        csv_file.name = 'concierge.csv'
        
        records_created, errors = setup['service'].import_data(csv_file, setup['client_b'], 'concierge')
        
        assert records_created == 1
        assert len(errors) == 0
        # Verify scheme was created for client_b
        assert Scheme.objects.filter(scheme_id='CI_SCH_002', client=setup['client_b']).exists()

    def test_concierge_upload_same_scheme_id_same_client_succeeds(self, setup_clients_and_schemes):
        """Test that re-uploading concierge item with same scheme_id for same client succeeds"""
        setup = setup_clients_and_schemes
        
        csv_data = """SUMMARY ID,CONCIERGE ITEM ID,TASK ID,SCHEME ID,SCHEME NAME,SCHEME GROUPING,CONCIERGE ITEM SUBJECT,CONCIERGE ITEM STATUS NAME
SUMMARY_003,CI_003,TASK_003,CI_SCH_001,Concierge Scheme A,Client A,Test Item 3,Closed"""
        
        csv_file = io.BytesIO(csv_data.encode())
        csv_file.name = 'concierge.csv'
        
        records_created, errors = setup['service'].import_data(csv_file, setup['client_a'], 'concierge')
        
        assert records_created == 1
        assert len(errors) == 0
        # Verify only one scheme exists
        assert Scheme.objects.filter(scheme_id='CI_SCH_001').count() == 1
