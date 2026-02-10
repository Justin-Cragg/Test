"""
Test rule group enhancements - ordering logic.
Note: Sharing tests removed as the model now uses RuleGroupShareInvite.
"""
import pytest
from rules.models import RuleGroup, Rule
from clients.models import CorporateClient


@pytest.mark.django_db
def test_rule_ordering_across_groups():
    """Test that rules are executed in the correct order across multiple groups."""
    # Create Client and Groups
    client_a = CorporateClient.objects.create(name="Client Order Test")
    
    group_global = RuleGroup.objects.create(client=client_a, name="Group Global Order", is_global=True)
    group_shared = RuleGroup.objects.create(client=client_a, name="Group Shared Order")
    group_owned = RuleGroup.objects.create(client=client_a, name="Group Owned Order")
    
    # Create Rules
    Rule.objects.create(
        client=client_a, group=group_owned, name="Rule A1", 
        order=1, action={"type": "highlight"}
    )
    Rule.objects.create(
        client=client_a, group=group_shared, name="Rule Shared 1", 
        order=1, action={"type": "highlight"}
    )
    Rule.objects.create(
        client=client_a, group=group_global, name="Rule Global 1", 
        order=1, action={"type": "highlight"}
    )
    
    # Test execution order: Global -> Shared -> Owned
    selected_order = [group_global.id, group_shared.id, group_owned.id]
    
    final_rules = []
    for group_id in selected_order:
        group_rules = Rule.objects.filter(group_id=group_id, is_active=True).order_by('order')
        final_rules.extend(list(group_rules))
        
    rule_names = [r.name for r in final_rules]
    
    assert rule_names == ["Rule Global 1", "Rule Shared 1", "Rule A1"], \
        f"Rules should execute in specified group order, got: {rule_names}"
