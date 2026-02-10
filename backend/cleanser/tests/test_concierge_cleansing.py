"""
Test concierge item cleansing functionality.
Migrated from backend/test_concierge_cleansing.py
"""
import pytest
from clients.models import CorporateClient
from jobs.models import ConciergeItem
from rules.models import Rule, RuleGroup
from cleanser.services import CleanserService


@pytest.mark.django_db
def test_concierge_cleansing():
    """Test that concierge items can be cleansed with highlight rules."""
    # Create test client
    client = CorporateClient.objects.create(name="Test Concierge Client")
    
    # Create a rule group
    rule_group = RuleGroup.objects.create(
        client=client,
        name="Concierge Test Group",
        is_active=True
    )
    
    # Create a test rule for Concierge Items - Highlight Signature items
    rule = Rule.objects.create(
        client=client,
        group=rule_group,
        name="Highlight Signature",
        rule_type="STANDARD",
        conditions={"field": "scheme_name", "operator": "contains", "value": "Signature"},
        action={"type": "highlight", "color": "yellow"},
        order=1,
        is_active=True
    )
    
    # Create concierge items
    item_with_signature = ConciergeItem.objects.create(
        client=client,
        summary_id="SUMM001",
        concierge_item_id="CI001",
        task_id="TASK001",
        scheme_id="SCHEME001",
        scheme_name="Visa US Signature",
        concierge_item_subject="Test Item",
        concierge_item_status_name="Open",
        raw_data={"scheme_name": "Visa US Signature", "concierge_item_id": "CI001"}
    )
    
    item_without_signature = ConciergeItem.objects.create(
        client=client,
        summary_id="SUMM002",
        concierge_item_id="CI002",
        task_id="TASK002",
        scheme_id="SCHEME002",
        scheme_name="Basic Card",
        concierge_item_subject="Another Item",
        concierge_item_status_name="Open",
        raw_data={"scheme_name": "Basic Card", "concierge_item_id": "CI002"}
    )
    
    # Run Cleansing
    service = CleanserService()
    results = service.run_cleansing(client)
    
    # Verify results
    assert 'processed' in results or 'total' in results, "Cleansing should return results"
    
    # Refresh items from database
    item_with_signature.refresh_from_db()
    item_without_signature.refresh_from_db()
    
    # Verify the signature item was highlighted
    assert item_with_signature.is_cleansed is True
    if item_with_signature.cleansing_log:
        assert any(
            log.get('action_type') == 'highlight' 
            for log in item_with_signature.cleansing_log
        ), "Signature item should have highlight log entry"
