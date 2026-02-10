"""
Tests for the ingestion validators module.
"""
import pytest
from django.test import TestCase

from clients.models import CorporateClient
from ingestion.validators import ReferentialValidator


@pytest.mark.django_db
class TestReferentialValidator:
    """Test the ReferentialValidator class."""
    
    def test_get_or_create_client_creates_new(self):
        """Test that get_or_create_client creates a new client."""
        validator = ReferentialValidator()
        
        # Ensure no client exists
        assert CorporateClient.objects.filter(name__iexact="Test Client").count() == 0
        
        # Create client
        client, created = validator.get_or_create_client("Test Client")
        
        assert created is True
        assert client is not None
        assert client.name == "Test Client"
    
    def test_get_or_create_client_gets_existing(self):
        """Test that get_or_create_client gets an existing client."""
        validator = ReferentialValidator()
        
        # Create a client first
        existing_client = CorporateClient.objects.create(name="Test Client")
        
        # Try to get or create with same name
        client, created = validator.get_or_create_client("Test Client")
        
        assert created is False
        assert client is not None
        assert client.id == existing_client.id
        assert client.name == "Test Client"
    
    def test_get_or_create_client_case_insensitive(self):
        """Test that get_or_create_client is case-insensitive."""
        validator = ReferentialValidator()
        
        # Create a client with specific casing
        existing_client = CorporateClient.objects.create(name="Test Client")
        
        # Try to get or create with different casing
        client, created = validator.get_or_create_client("test client")
        
        assert created is False
        assert client is not None
        assert client.id == existing_client.id
        # Name should be the existing one
        assert client.name == "Test Client"
    
    def test_get_or_create_client_strips_whitespace(self):
        """Test that get_or_create_client strips whitespace."""
        validator = ReferentialValidator()
        
        # Create client with whitespace
        client, created = validator.get_or_create_client("  Test Client  ")
        
        assert created is True
        assert client is not None
        assert client.name == "Test Client"
    
    def test_get_or_create_client_empty_name(self):
        """Test that get_or_create_client handles empty names."""
        validator = ReferentialValidator()
        
        # Try with empty string
        client, created = validator.get_or_create_client("")
        
        assert client is None
        assert created is False
        
        # Try with None
        client, created = validator.get_or_create_client(None)
        
        assert client is None
        assert created is False
