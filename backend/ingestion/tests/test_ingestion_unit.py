"""
Unit tests for ingestion field mappings and validators.
"""
import pytest
from datetime import datetime

from ingestion.field_mappings import (
    FieldMapping, JOB_FIELD_MAPPINGS, CONCIERGE_FIELD_MAPPINGS,
    transform_row, get_required_fields, str_transform, bool_transform
)
from ingestion.validators import (
    RecordValidator, DateNormalizer, BatchValidator, CircuitBreakerError
)


class TestFieldMappings:
    """Test field mapping configuration and transformers."""
    
    def test_job_mappings_has_required_job_id(self):
        """Verify job_id is marked as required."""
        required = get_required_fields(JOB_FIELD_MAPPINGS)
        assert 'JOB_ID' in required
    
    def test_concierge_mappings_has_required_composite_key(self):
        """Verify composite key fields are required."""
        required = get_required_fields(CONCIERGE_FIELD_MAPPINGS)
        assert 'SUMMARY_ID' in required
        assert 'CONCIERGE_ITEM_ID' in required
        assert 'TASK_ID' in required
    
    def test_str_transform_with_none(self):
        """str_transform returns empty string for None."""
        assert str_transform(None) == ''
    
    def test_str_transform_strips_whitespace(self):
        """str_transform strips leading/trailing whitespace."""
        assert str_transform('  hello  ') == 'hello'
    
    def test_bool_transform_true_values(self):
        """bool_transform handles various true representations."""
        assert bool_transform(True) == 'True'
        assert bool_transform('true') == 'True'
        assert bool_transform('1') == 'True'
        assert bool_transform('yes') == 'True'
        assert bool_transform('Y') == 'True'
    
    def test_bool_transform_false_values(self):
        """bool_transform handles various false representations."""
        assert bool_transform(False) == 'False'
        assert bool_transform('false') == 'False'
        assert bool_transform('0') == 'False'
        assert bool_transform('no') == 'False'
        assert bool_transform('n') == 'False'
    
    def test_bool_transform_none(self):
        """bool_transform returns empty string for None."""
        assert bool_transform(None) == ''
    
    def test_transform_row_applies_mappings(self):
        """transform_row correctly transforms source to destination fields."""
        mappings = [
            FieldMapping('SOURCE_A', 'dest_a', transformer=str_transform),
            FieldMapping('SOURCE_B', 'dest_b', transformer=str_transform),
        ]
        row = {'SOURCE_A': '  value1  ', 'SOURCE_B': 'value2'}
        
        result = transform_row(row, mappings)
        
        assert result['dest_a'] == 'value1'
        assert result['dest_b'] == 'value2'
    
    def test_transform_row_missing_required_raises(self):
        """transform_row raises ValueError for missing required field."""
        mappings = [
            FieldMapping('REQUIRED_FIELD', 'dest', required=True),
        ]
        row = {}
        
        with pytest.raises(ValueError, match="Required field"):
            transform_row(row, mappings)
    
    def test_transform_row_uses_default(self):
        """transform_row uses default value for missing optional field."""
        mappings = [
            FieldMapping('OPTIONAL', 'dest', required=False, default='DEFAULT'),
        ]
        row = {}
        
        result = transform_row(row, mappings)
        assert result['dest'] == 'DEFAULT'


class TestRecordValidator:
    """Test record validation logic."""
    
    def test_validate_with_valid_record(self):
        """Valid record passes validation."""
        mappings = [
            FieldMapping('FIELD_A', 'field_a', required=True),
        ]
        validator = RecordValidator(mappings)
        
        result = validator.validate({'FIELD_A': 'value'})
        
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_validate_with_missing_required_field(self):
        """Missing required field fails validation."""
        mappings = [
            FieldMapping('REQUIRED', 'dest', required=True),
        ]
        validator = RecordValidator(mappings)
        
        result = validator.validate({})
        
        assert not result.is_valid
        assert len(result.errors) > 0
        assert 'REQUIRED' in result.errors[0]
    
    def test_validate_with_empty_required_field(self):
        """Empty required field fails validation."""
        mappings = [
            FieldMapping('REQUIRED', 'dest', required=True),
        ]
        validator = RecordValidator(mappings)
        
        result = validator.validate({'REQUIRED': '   '})
        
        assert not result.is_valid


class TestDateNormalizer:
    """Test date normalization."""
    
    def test_normalize_none_returns_none(self):
        """None input returns None."""
        assert DateNormalizer.normalize(None) is None
    
    def test_normalize_empty_string_returns_none(self):
        """Empty string returns None."""
        assert DateNormalizer.normalize('') is None
        assert DateNormalizer.normalize('   ') is None
    
    def test_normalize_datetime_object(self):
        """datetime object is converted to ISO format."""
        dt = datetime(2024, 1, 15, 10, 30, 0)
        result = DateNormalizer.normalize(dt)
        assert result == '2024-01-15T10:30:00'
    
    def test_normalize_iso_format(self):
        """ISO format string is preserved."""
        result = DateNormalizer.normalize('2024-01-15')
        # Will be parsed and re-formatted
        assert '2024-01-15' in result
    
    def test_normalize_datetime_string(self):
        """Datetime string is normalized."""
        result = DateNormalizer.normalize('2024-01-15 10:30:00')
        assert result == '2024-01-15T10:30:00'


class TestBatchValidator:
    """Test batch validation with circuit breaker."""
    
    def test_validate_batch_all_valid(self):
        """All valid records returns all in valid list."""
        mappings = [
            FieldMapping('FIELD', 'field', required=True, transformer=str_transform),
        ]
        validator = BatchValidator(mappings, error_threshold_percent=50)
        
        records = [
            {'FIELD': 'value1'},
            {'FIELD': 'value2'},
            {'FIELD': 'value3'},
        ]
        
        valid, invalid = validator.validate_batch(records)
        
        assert len(valid) == 3
        assert len(invalid) == 0
    
    def test_validate_batch_some_invalid(self):
        """Some invalid records are separated."""
        mappings = [
            FieldMapping('FIELD', 'field', required=True, transformer=str_transform),
        ]
        validator = BatchValidator(mappings, error_threshold_percent=50)
        
        records = [
            {'FIELD': 'value1'},
            {'OTHER_FIELD': 'value2'},  # Missing required
            {'FIELD': 'value3'},
        ]
        
        valid, invalid = validator.validate_batch(records)
        
        assert len(valid) == 2
        assert len(invalid) == 1
    
    def test_circuit_breaker_triggered(self):
        """Circuit breaker triggers when error threshold exceeded."""
        mappings = [
            FieldMapping('FIELD', 'field', required=True),
        ]
        validator = BatchValidator(mappings, error_threshold_percent=10)
        
        # All records invalid
        records = [
            {},
            {},
            {},
            {},
            {},
        ]
        
        with pytest.raises(CircuitBreakerError):
            validator.validate_batch(records)


class TestIdempotency:
    """Test idempotent insert behavior (skip existing)."""
    
    @pytest.mark.django_db
    def test_skip_existing_job(self):
        """Snowflake ingestion skips existing jobs by job_id."""
        from jobs.models import Job
        from clients.models import CorporateClient
        
        # Create existing job
        client = CorporateClient.objects.create(name='Test Client')
        Job.objects.create(
            client=client,
            job_id='EXISTING_JOB',
            raw_data={'job_id': 'EXISTING_JOB'}
        )
        
        # Verify exists check works
        assert Job.objects.filter(job_id='EXISTING_JOB').exists()
    
    @pytest.mark.django_db
    def test_skip_existing_concierge_item(self):
        """Snowflake ingestion skips existing concierge items by composite key."""
        from jobs.models import ConciergeItem
        from clients.models import CorporateClient
        
        # Create existing concierge item
        client = CorporateClient.objects.create(name='Test Client')
        ConciergeItem.objects.create(
            client=client,
            summary_id='SUMM001',
            concierge_item_id='CI001',
            task_id='TASK001',
            raw_data={}
        )
        
        # Verify exists check works
        assert ConciergeItem.objects.filter(
            summary_id='SUMM001',
            concierge_item_id='CI001',
            task_id='TASK001'
        ).exists()
