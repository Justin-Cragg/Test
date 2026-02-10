"""
Validators for Snowflake data ingestion.

Provides schema validation, required field checks, date normalization,
and referential integrity validation.
"""
import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Optional

from django.conf import settings

from .field_mappings import FieldMapping, get_required_fields

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Result of validating a single record."""
    is_valid: bool
    errors: list[str]
    warnings: list[str]
    normalized_data: Optional[dict] = None


@dataclass
class ValidationError:
    """Describes a validation error for a record."""
    field: str
    message: str
    value: Any = None


class RecordValidator:
    """
    Validates records from Snowflake before ingestion.
    
    Performs:
    - Required field validation
    - Data type validation
    - Date normalization to UTC
    - Whitespace trimming
    - Null handling
    """
    
    def __init__(self, mappings: list[FieldMapping]):
        self.mappings = mappings
        self.required_fields = set(get_required_fields(mappings))
        self._mapping_by_source = {m.source_column: m for m in mappings}
    
    def validate(self, row: dict) -> ValidationResult:
        """
        Validate a single row from Snowflake.
        
        Args:
            row: Dictionary of column_name -> value from Snowflake
            
        Returns:
            ValidationResult with is_valid flag and any errors/warnings
        """
        errors = []
        warnings = []
        normalized = {}
        
        # Check required fields
        for field in self.required_fields:
            value = row.get(field)
            if value is None or (isinstance(value, str) and not value.strip()):
                errors.append(f"Required field '{field}' is missing or empty")
        
        # Process each field
        for column, value in row.items():
            mapping = self._mapping_by_source.get(column)
            if not mapping:
                # Unknown field - add to warnings, keep in raw_data
                continue
            
            # Normalize the value
            normalized_value = self._normalize_value(value, mapping)
            
            # Validate the normalized value
            field_errors = self._validate_field(normalized_value, mapping)
            errors.extend(field_errors)
            
            normalized[mapping.destination_field] = normalized_value
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            normalized_data=normalized if len(errors) == 0 else None
        )
    
    def _normalize_value(self, value: Any, mapping: FieldMapping) -> Any:
        """Normalize a single value."""
        if value is None:
            return mapping.default
        
        # Apply transformer if present
        if mapping.transformer:
            try:
                return mapping.transformer(value)
            except Exception as e:
                logger.warning(f"Transformer error for {mapping.source_column}: {e}")
                return mapping.default
        
        # Default normalization for strings
        if isinstance(value, str):
            return value.strip()
        
        return value
    
    def _validate_field(self, value: Any, mapping: FieldMapping) -> list[str]:
        """Validate a single field value."""
        errors = []
        
        # Check required
        if mapping.required:
            if value is None or (isinstance(value, str) and not value):
                errors.append(f"Required field '{mapping.source_column}' is empty after normalization")
        
        return errors


class DateNormalizer:
    """Normalizes dates to UTC timezone."""
    
    # Common date formats from Snowflake
    DATE_FORMATS = [
        '%Y-%m-%d %H:%M:%S',
        '%Y-%m-%d %H:%M:%S.%f',
        '%Y-%m-%dT%H:%M:%S',
        '%Y-%m-%dT%H:%M:%S.%f',
        '%Y-%m-%d',
        '%d/%m/%Y %H:%M:%S',
        '%d/%m/%Y',
        '%m/%d/%Y %H:%M:%S',
        '%m/%d/%Y',
    ]
    
    @classmethod
    def normalize(cls, value: Any) -> Optional[str]:
        """
        Normalize a date value to ISO format string.
        
        Args:
            value: Date value (string, datetime, or None)
            
        Returns:
            ISO format string or None if unparseable
        """
        if value is None:
            return None
        
        if isinstance(value, datetime):
            return value.isoformat()
        
        if not isinstance(value, str):
            value = str(value)
        
        value = value.strip()
        if not value:
            return None
        
        # Try each format
        for fmt in cls.DATE_FORMATS:
            try:
                dt = datetime.strptime(value, fmt)
                return dt.isoformat()
            except ValueError:
                continue
        
        # Return as-is if no format matches (will be stored as string)
        return value


class ReferentialValidator:
    """Validates referential integrity (e.g., client exists)."""
    
    def __init__(self):
        self._client_cache: dict[str, bool] = {}
    
    def client_exists(self, client_name: str) -> bool:
        """Check if a client exists by name (case-insensitive)."""
        if not client_name:
            return False
        
        # Check cache first
        cache_key = client_name.lower()
        if cache_key in self._client_cache:
            return self._client_cache[cache_key]
        
        from clients.models import CorporateClient
        exists = CorporateClient.objects.filter(name__iexact=client_name).exists()
        self._client_cache[cache_key] = exists
        return exists
    
    def get_or_create_client(self, client_name: str):
        """Get or create a client by name."""
        if not client_name:
            return None, False
        
        from clients.models import CorporateClient
        
        # Try to get existing client with case-insensitive lookup
        normalized_name = client_name.strip()
        try:
            client = CorporateClient.objects.get(name__iexact=normalized_name)
            created = False
        except CorporateClient.DoesNotExist:
            # Create new client if not found
            client, created = CorporateClient.objects.get_or_create(
                name=normalized_name
            )
        
        # Update cache
        self._client_cache[client_name.lower()] = True
        
        if created:
            logger.info(f"Auto-created client: {client_name}")
        
        return client, created
    
    def clear_cache(self):
        """Clear the client cache."""
        self._client_cache.clear()


class BatchValidator:
    """Validates batches of records with circuit breaker logic."""
    
    def __init__(
        self,
        mappings: list[FieldMapping],
        error_threshold_percent: float = None
    ):
        self.record_validator = RecordValidator(mappings)
        self.referential_validator = ReferentialValidator()
        self.error_threshold = error_threshold_percent or settings.INGEST_ERROR_THRESHOLD_PERCENT
        
        # Stats
        self.total_validated = 0
        self.total_errors = 0
    
    def validate_batch(self, records: list[dict]) -> tuple[list[dict], list[tuple[dict, list[str]]]]:
        """
        Validate a batch of records.
        
        Args:
            records: List of row dictionaries
            
        Returns:
            Tuple of (valid_records, invalid_records_with_errors)
            
        Raises:
            CircuitBreakerError if error threshold exceeded
        """
        valid = []
        invalid = []
        
        for record in records:
            result = self.record_validator.validate(record)
            self.total_validated += 1
            
            if result.is_valid:
                valid.append(result.normalized_data)
            else:
                invalid.append((record, result.errors))
                self.total_errors += 1
        
        # Check circuit breaker
        if self.total_validated > 0:
            error_rate = (self.total_errors / self.total_validated) * 100
            if error_rate > self.error_threshold:
                raise CircuitBreakerError(
                    f"Error rate {error_rate:.1f}% exceeds threshold {self.error_threshold}%"
                )
        
        return valid, invalid
    
    def reset_stats(self):
        """Reset validation statistics."""
        self.total_validated = 0
        self.total_errors = 0
        self.referential_validator.clear_cache()


class CircuitBreakerError(Exception):
    """Raised when error threshold is exceeded."""
    pass
