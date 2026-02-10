
import os
import django
import sys
import json

# Setup Django environment
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from jobs.models import ConciergeItem
from rules.models import Rule
from rules.domain.services import RuleEngine

def debug():
    print("--- Debugging Rule Action ---")
    
    # Check Rules
    print("\nChecking Rules:")
    rules = Rule.objects.filter(is_active=True)
    for rule in rules:
        print(f"Rule ID: {rule.id}, Name: {rule.name}")
        print(f"  Action: {rule.action}")
        
        # Test Action Application
        engine = RuleEngine()
        fake_row = {"CONCIERGE ITEM STATUS NAME": "To do"}
        
        if engine.evaluate(rule, fake_row):
            print("  Rule Matches 'To do'")
            new_data, report = engine.apply_action(rule, fake_row)
            print(f"  Apply Action Result: {new_data}")
            print(f"  Report: {report}")
        else:
            print("  Rule DOES NOT Match 'To do'")

if __name__ == "__main__":
    debug()
