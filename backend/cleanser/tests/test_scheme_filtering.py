"""
Tests for scheme filtering functionality in cleansing.
"""
from unittest.mock import MagicMock
from cleanser.utils import (
    get_scheme_from_item, 
    filter_items_by_schemes, 
    get_available_schemes,
    get_scheme_field_names
)


class TestSchemeFieldNames:
    """Test scheme field name variations."""
    
    def test_job_scheme_field_names(self):
        """Test job scheme field names include expected variations."""
        fields = get_scheme_field_names('job')
        assert 'Member_Scheme_ID' in fields
        assert 'member_scheme_id' in fields
        assert 'MEMBER_SCHEME_ID' in fields
    
    def test_concierge_scheme_field_names(self):
        """Test concierge scheme field names include expected variations."""
        fields = get_scheme_field_names('concierge')
        assert 'SCHEME_ID' in fields
        assert 'scheme_id' in fields


class TestGetSchemeFromItem:
    """Test extracting scheme ID from items."""
    
    def test_job_with_member_scheme_id(self):
        """Test extracting scheme from job raw_data."""
        item = MagicMock()
        item.raw_data = {'Member_Scheme_ID': 'SCH001'}
        item.member_scheme_id = None
        
        result = get_scheme_from_item(item, 'job')
        assert result == 'SCH001'
    
    def test_concierge_with_scheme_id(self):
        """Test extracting scheme from concierge raw_data."""
        item = MagicMock()
        item.raw_data = {'SCHEME_ID': 'SCH002'}
        item.scheme_id = None
        
        result = get_scheme_from_item(item, 'concierge')
        assert result == 'SCH002'
    
    def test_job_from_model_attribute(self):
        """Test fallback to model attribute for job."""
        item = MagicMock()
        item.raw_data = {}
        item.member_scheme_id = 'SCH003'
        
        result = get_scheme_from_item(item, 'job')
        assert result == 'SCH003'
    
    def test_concierge_from_model_attribute(self):
        """Test fallback to model attribute for concierge."""
        item = MagicMock()
        item.raw_data = {}
        item.scheme_id = 'SCH004'
        
        result = get_scheme_from_item(item, 'concierge')
        assert result == 'SCH004'
    
    def test_no_scheme_returns_none(self):
        """Test that missing scheme returns None."""
        item = MagicMock()
        item.raw_data = {}
        item.member_scheme_id = None
        item.scheme_id = None
        
        result = get_scheme_from_item(item, 'job')
        assert result is None
    
    def test_strips_whitespace(self):
        """Test that scheme IDs are stripped of whitespace."""
        item = MagicMock()
        item.raw_data = {'Member_Scheme_ID': '  SCH001  '}
        
        result = get_scheme_from_item(item, 'job')
        assert result == 'SCH001'


class TestFilterItemsBySchemes:
    """Test filtering items by scheme IDs."""
    
    def test_filter_empty_scheme_list_returns_all(self):
        """Test empty scheme list returns all items."""
        items = [MagicMock(raw_data={'Member_Scheme_ID': 'SCH001'})]
        
        result = filter_items_by_schemes(items, 'job', [])
        assert len(result) == 1
    
    def test_filter_by_single_scheme(self):
        """Test filtering by a single scheme."""
        item1 = MagicMock(raw_data={'Member_Scheme_ID': 'SCH001'})
        item2 = MagicMock(raw_data={'Member_Scheme_ID': 'SCH002'})
        item3 = MagicMock(raw_data={'Member_Scheme_ID': 'SCH001'})
        items = [item1, item2, item3]
        
        result = filter_items_by_schemes(items, 'job', ['SCH001'])
        assert len(result) == 2
        assert item1 in result
        assert item3 in result
    
    def test_filter_by_multiple_schemes(self):
        """Test filtering by multiple schemes."""
        item1 = MagicMock(raw_data={'Member_Scheme_ID': 'SCH001'})
        item2 = MagicMock(raw_data={'Member_Scheme_ID': 'SCH002'})
        item3 = MagicMock(raw_data={'Member_Scheme_ID': 'SCH003'})
        items = [item1, item2, item3]
        
        result = filter_items_by_schemes(items, 'job', ['SCH001', 'SCH003'])
        assert len(result) == 2
        assert item1 in result
        assert item3 in result
    
    def test_filter_case_insensitive(self):
        """Test that scheme filtering is case-insensitive."""
        item = MagicMock(raw_data={'Member_Scheme_ID': 'SCH001'})
        
        result = filter_items_by_schemes([item], 'job', ['sch001'])
        assert len(result) == 1
    
    def test_filter_excludes_items_without_scheme(self):
        """Test items without scheme are excluded."""
        item1 = MagicMock(raw_data={'Member_Scheme_ID': 'SCH001'})
        item2 = MagicMock(raw_data={})
        item2.member_scheme_id = None
        items = [item1, item2]
        
        result = filter_items_by_schemes(items, 'job', ['SCH001'])
        assert len(result) == 1


class TestGetAvailableSchemes:
    """Test getting available schemes from items."""
    
    def test_empty_items_returns_empty(self):
        """Test empty item list returns empty schemes."""
        result = get_available_schemes([], 'job')
        assert result == []
    
    def test_aggregates_scheme_counts(self):
        """Test that schemes are aggregated with counts."""
        item1 = MagicMock(raw_data={'Member_Scheme_ID': 'SCH001', 'Member_Scheme_Name': 'Scheme A'})
        item2 = MagicMock(raw_data={'Member_Scheme_ID': 'SCH001', 'Member_Scheme_Name': 'Scheme A'})
        item3 = MagicMock(raw_data={'Member_Scheme_ID': 'SCH002', 'Member_Scheme_Name': 'Scheme B'})
        
        result = get_available_schemes([item1, item2, item3], 'job')
        
        assert len(result) == 2
        # Find scheme A
        scheme_a = next((s for s in result if s['scheme_id'] == 'SCH001'), None)
        assert scheme_a is not None
        assert scheme_a['count'] == 2
        assert scheme_a['scheme_name'] == 'Scheme A'
    
    def test_sorted_by_scheme_name(self):
        """Test schemes are sorted alphabetically by name."""
        item1 = MagicMock(raw_data={'Member_Scheme_ID': 'SCH002', 'Member_Scheme_Name': 'Zebra'})
        item2 = MagicMock(raw_data={'Member_Scheme_ID': 'SCH001', 'Member_Scheme_Name': 'Alpha'})
        
        result = get_available_schemes([item1, item2], 'job')
        
        assert result[0]['scheme_name'] == 'Alpha'
        assert result[1]['scheme_name'] == 'Zebra'
    
    def test_uses_scheme_id_if_no_name(self):
        """Test that scheme_id is used as name fallback."""
        item = MagicMock()
        item.raw_data = {'Member_Scheme_ID': 'SCH001'}
        item.member_scheme_name = None
        
        result = get_available_schemes([item], 'job')
        
        assert result[0]['scheme_id'] == 'SCH001'
        assert result[0]['scheme_name'] == 'SCH001'
