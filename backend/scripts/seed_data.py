import os
import sys
import django
from django.utils import timezone
from datetime import datetime, timedelta
import random
import uuid

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from clients.models import CorporateClient
from jobs.models import Job, ConciergeItem
from rules.models import RuleGroup, Rule
from django.contrib.auth import get_user_model

User = get_user_model()

# Job-related data for realistic seeding
JOB_STATUSES = ["Done", "In Progress", "Pending", "Cancelled"]
JOB_TYPES = ["Benefit", "Restaurant", "Hotel", "Travel", "Spa", "Event", "Shopping", "Golf"]
LOCATIONS = [
    ("United Kingdom", "London"),
    ("United Kingdom", "Manchester"),
    ("United States", "New York"),
    ("United States", "Miami"),
    ("Spain", "Barcelona"),
    ("Spain", "Madrid"),
    ("France", "Paris"),
    ("Italy", "Rome"),
    ("Germany", "Berlin"),
    ("Australia", "Sydney"),
    ("Hong Kong SAR", "Hong Kong"),
    ("Singapore", "Singapore"),
    ("South Africa", "Cape Town"),
    ("South Africa", "Johannesburg"),
    ("UAE", "Dubai"),
]

VENDORS = [
    "Online Vendor",
    "St. James's Place Concierge",
    "Holiday Extras",
    "Scott's",
    "The Devonshire",
    "Lifestyle Team",
    "Luxury Hotels",
    "Premium Airlines",
]

JOB_DEPARTMENTS = ["Member Benefit", "Restaurant", "Travel", "Lifestyle", "Shopping"]
JOB_BOOKING_STATUSES = ["Final research or booking/purchase communicated to member", "Booked request - ready to close", "Research request - ready to close"]

CONCIERGE_STATUSES = ["Active", "Completed", "Pending"]
CONCIERGE_TYPES = ["Travel", "Dining", "Entertainment", "Shopping", "Wellness"]

# Job subjects for testing rules
JOB_SUBJECTS = [
    "Restaurant booking at {restaurant}",
    "Hotel reservation in {city}",
    "Travel arrangements to {city}",
    "CANCELLED - Restaurant booking at {restaurant}",
    "Spa appointment booking",
    "Golf course reservation",
    "Event tickets purchase",
    "Cancelled reservation - Hotel in {city}",
    "Shopping assistance required",
]

# Teams for testing admin rules
TEAMS = ["Concierge", "Travel", "Lifestyle", "Admin", "Operations", "Customer Service", "Admin Team", "Support"]

# User and client data
USER_FIRST_NAMES = ["Alice", "Bob", "Charlie", "Diana", "Emma", "Frank", "Grace", "Henry", "Ivy", "Jack",
                    "Karen", "Leo", "Megan", "Nathan", "Olivia", "Patrick", "Quinn", "Rachel", "Steve", "Tina",
                    "Uma", "Victor", "Wendy", "Xavier", "Yara", "Zoe", "Adam", "Beth", "Carl", "Drew"]

USER_LAST_NAMES = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez",
                   "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson", "Thomas", "Moore", "Jackson", "Martin", "Lee"]

CORPORATE_NAMES = [
    "Alphacard Group", "ABSA", "Visa USA", "Mastercard Elite", "American Express Premium",
    "JPMorgan Chase Private", "Goldman Sachs Wealth", "Morgan Stanley Elite", "Barclays Private",
    "HSBC Wealth Management", "Standard Chartered Private", "UBS Advisors", "Deutsche Bank Prime",
    "Credit Suisse Wealth", "BNP Paribas Luxury", "Societe Generale Private", "ING Luxury",
    "Intesa Sanpaolo Private", "Santander Wealth", "Wells Fargo Private", "Bank of America Merrill",
    "Citi Private Bank", "Blackstone Advisors", "KKR Partners", "Apollo Advisors",
    "TPG Capital", "Carlyle Group", "Kohlberg Kravis Roberts", "Bain Capital", "Boston Consulting",
    "McKinsey Partners", "Goldman Sachs Partners", "Morgan Stanley Advisors", "Bank of England Partners",
    "Reserve Bank Advisors", "Royal Bank of Scotland", "Lloyds Private Banking", "NatWest Wealth",
    "Virgin Money Premium", "Pershing Private"
]


def create_users_and_clients():
    """Create 40 users and 40 clients with appropriate allocations"""
    print("Creating users and clients...")
    
    # Get or create admin user (keep superuser as is)
    try:
        admin_user = User.objects.get(username='admin')
        print(f"Using existing admin user: {admin_user.username}")
    except User.DoesNotExist:
        admin_user = User.objects.create_superuser('admin', 'admin@example.com', 'admin')
        print(f"Created admin superuser: {admin_user.username}")
    
    # Create 40 clients
    clients = []
    for i, client_name in enumerate(CORPORATE_NAMES[:40]):
        client, created = CorporateClient.objects.get_or_create(name=client_name)
        clients.append(client)
        if created:
            print(f"Created client {i+1}: {client.name}")
    
    # Create 40 users and allocate to clients
    users = []
    for i in range(40):
        first_name = random.choice(USER_FIRST_NAMES)
        last_name = random.choice(USER_LAST_NAMES)
        username = f"{first_name.lower()}.{last_name.lower()}{i}"
        
        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                'email': f"{username}@corporate-cleanser.com",
                'first_name': first_name,
                'last_name': last_name,
                'is_staff': False,
                'is_superuser': False,
            }
        )
        if created:
            print(f"Created user {i+1}: {username}")
        
        users.append(user)
    
    # Allocate users to clients (multiple users per client)
    # Each client gets 1-3 users
    for client in clients:
        num_users = random.randint(1, 3)
        allocated_users = random.sample(users, num_users)
        for user in allocated_users:
            client.users.add(user)
    
    # Add admin to all clients
    for client in clients:
        client.users.add(admin_user)
    
    print(f"\nCreated {len(clients)} clients and {len(users)} users")
    return clients, users, admin_user


def create_jobs_for_clients(job_clients):
    """Create 200 jobs per client spread across Dec 2025, Jan 2026, Feb 2026"""
    print("\nCreating jobs...")
    
    job_counter = 0
    
    for client_idx, client in enumerate(job_clients):
        print(f"Creating jobs for client {client_idx + 1}: {client.name}")
        
        # Create 200 jobs total: ~67 per month
        jobs_per_month = 67
        
        for month_offset in range(3):  # Dec, Jan, Feb
            if month_offset == 0:
                base_date = datetime(2025, 12, 1)
            elif month_offset == 1:
                base_date = datetime(2026, 1, 1)
            else:
                base_date = datetime(2026, 2, 1)
            
            for job_num in range(jobs_per_month):
                # Generate random date within the month
                day = random.randint(1, 28)
                hour = random.randint(0, 23)
                minute = random.randint(0, 59)
                
                brief_date = base_date.replace(day=day, hour=hour, minute=minute)
                close_date = brief_date + timedelta(days=random.randint(0, 7))
                
                job_id = f"JOB-{client.name[:3].upper()}-{month_offset + 1}-{job_num:03d}"
                
                scheme_id = str(2000 + random.randint(0, 500))
                location_country, location_city = random.choice(LOCATIONS)
                
                # Generate subject using templates
                subject_template = random.choice(JOB_SUBJECTS)
                job_subject = subject_template.format(
                    restaurant=random.choice(["Scott's", "The Devonshire", "Luxury Restaurant"]),
                    city=location_city
                )
                
                # Assign team
                team = random.choice(TEAMS)
                
                # Format dates as YYYY-MM-DD HH:MM:SS
                brief_date_str = brief_date.strftime('%Y-%m-%d %H:%M:%S')
                close_date_str = close_date.strftime('%Y-%m-%d %H:%M:%S')
                
                Job.objects.get_or_create(
                    job_id=job_id,
                    client=client,
                    defaults={
                        "member_scheme_id": scheme_id,
                        "member_scheme_name": f"{client.name} Scheme",
                        "member_scheme_group": client.name,
                        "job_status": random.choice(JOB_STATUSES),
                        "job_type": random.choice(JOB_TYPES),
                        "job_subject": job_subject,
                        "job_location_country": location_country,
                        "job_location_city": location_city,
                        "job_vendor_name": random.choice(VENDORS),
                        "job_brief_date": brief_date_str,
                        "job_close_date": close_date_str,
                        "job_dept": random.choice(JOB_DEPARTMENTS),
                        "job_booking_status": random.choice(JOB_BOOKING_STATUSES),
                        "job_booking_made": str(random.randint(0, 1)),
                        "created_employee_subteam": team,
                        "raw_data": {
                            "Member_Scheme_ID": scheme_id,
                            "Member_Scheme_Name": f"{client.name} Scheme",
                            "Member_Scheme_Group": client.name,
                            "Job_Status": random.choice(JOB_STATUSES),
                            "Job_Type": random.choice(JOB_TYPES),
                            "Job_Subject": job_subject,
                            "Job_Location_Country": location_country,
                            "Job_Location_City": location_city,
                            "Job_Vendor_Name": random.choice(VENDORS),
                            "Job_Brief_Date": brief_date_str,
                            "Job_Close_Date": close_date_str,
                            "Created_Employee_Subteam": team,
                        }
                    }
                )
                job_counter += 1
    
    print(f"Created {job_counter} jobs")


def create_concierge_for_clients(concierge_clients):
    """Create ~200 concierge items per client spread across Dec 2025, Jan 2026, Feb 2026"""
    print("\nCreating concierge items...")
    
    concierge_counter = 0
    
    for client_idx, client in enumerate(concierge_clients):
        print(f"Creating concierge items for client {client_idx + 1}: {client.name}")
        
        # Create ~200 items total: ~67 per month
        items_per_month = 67
        
        for month_offset in range(3):  # Dec, Jan, Feb
            if month_offset == 0:
                base_date = datetime(2025, 12, 1)
            elif month_offset == 1:
                base_date = datetime(2026, 1, 1)
            else:
                base_date = datetime(2026, 2, 1)
            
            for item_num in range(items_per_month):
                # Generate random date within the month
                day = random.randint(1, 28)
                hour = random.randint(0, 23)
                minute = random.randint(0, 59)
                
                created_date = base_date.replace(day=day, hour=hour, minute=minute)
                
                # Use UUID to ensure uniqueness across runs
                unique_id = str(uuid.uuid4())[:8].upper()
                summary_id = f"SUM-{client.name[:3].upper()}-{month_offset + 1}-{item_num:03d}-{unique_id}"
                concierge_item_id = f"ITEM-{client.name[:3].upper()}-{month_offset + 1}-{item_num:03d}-{unique_id}"
                task_id = f"TASK-{client.name[:3].upper()}-{month_offset + 1}-{item_num:03d}-{unique_id}"
                
                scheme_id = str(3000 + random.randint(0, 500))
                concierge_category = random.choice(CONCIERGE_TYPES)
                
                # Generate subject
                subject = f"{concierge_category} request for member"
                if random.random() < 0.1:  # 10% chance of cancelled subject
                    subject = f"CANCELLED - {subject}"
                
                # Assign team
                team = random.choice(TEAMS)
                
                # Format date as YYYY-MM-DD HH:MM:SS
                created_date_str = created_date.strftime('%Y-%m-%d %H:%M:%S')
                
                ConciergeItem.objects.get_or_create(
                    summary_id=summary_id,
                    concierge_item_id=concierge_item_id,
                    task_id=task_id,
                    client=client,
                    defaults={
                        "scheme_id": scheme_id,
                        "scheme_name": f"{client.name} {concierge_category} Scheme",
                        "scheme_grouping": client.name,
                        "concierge_item_subject": subject,
                        "concierge_item_status_name": random.choice(CONCIERGE_STATUSES),
                        "concierge_item_category": concierge_category,
                        "task_status_name": random.choice(CONCIERGE_STATUSES),
                        "brief_method_name": random.choice(["Email", "Phone", "In-Person", "Online"]),
                        "concierge_item_created_time_est": created_date_str,
                        "ci_created_employee_team": team,
                        "raw_data": {
                            "SCHEME_ID": scheme_id,
                            "SCHEME_NAME": f"{client.name} {concierge_category} Scheme",
                            "SCHEME_GROUP": client.name,
                            "CONCIERGE_CATEGORY": concierge_category,
                            "CONCIERGE_ITEM_SUBJECT": subject,
                            "CONCIERGE_ITEM_STATUS_NAME": random.choice(CONCIERGE_STATUSES),
                            "TASK_STATUS_NAME": random.choice(CONCIERGE_STATUSES),
                            "CREATED_AT": created_date_str,
                            "CI_CREATED_EMPLOYEE_TEAM": team,
                        }
                    }
                )
                concierge_counter += 1
    
    print(f"Created {concierge_counter} concierge items")


def create_rule_groups_and_rules(all_clients, admin_user):
    """Create sample rule groups and rules for the first few clients"""
    print("\nCreating rule groups and rules...")
    
    rule_counter = 0
    group_counter = 0
    
    # Create rules for the first 5 clients as examples
    for client in all_clients[:5]:
        print(f"Creating rules for client: {client.name}")
        
        # Create a rule group for this client
        rule_group, created = RuleGroup.objects.get_or_create(
            client=client,
            name="Basic Cleansing Rules",
            defaults={
                "description": "Standard rules for cleansing job and concierge data",
                "is_active": True,
                "is_global": False,
                "created_by": admin_user,
            }
        )
        if created:
            group_counter += 1
        
        # Rule 1: Delete jobs with "cancelled" in subject
        rule1, created = Rule.objects.get_or_create(
            client=client,
            group=rule_group,
            name="Delete Cancelled Jobs",
            defaults={
                "description": "Automatically delete jobs that have 'cancelled' in the subject",
                "rule_type": "STANDARD",
                "conditions": {
                    "field": "Job_Subject",
                    "operator": "contains",
                    "value": "cancelled",
                    "case_sensitive": False
                },
                "action": {
                    "type": "delete"
                },
                "order": 1,
                "is_active": True,
            }
        )
        if created:
            rule_counter += 1
        
        # Rule 2: Highlight jobs/concierge items where team contains "admin"
        rule2, created = Rule.objects.get_or_create(
            client=client,
            group=rule_group,
            name="Highlight Admin Team Items",
            defaults={
                "description": "Highlight items where the team contains 'admin'",
                "rule_type": "STANDARD",
                "conditions": {
                    "operator": "OR",
                    "conditions": [
                        {
                            "field": "Created_Employee_Subteam",
                            "operator": "contains",
                            "value": "admin",
                            "case_sensitive": False
                        },
                        {
                            "field": "CI_CREATED_EMPLOYEE_TEAM",
                            "operator": "contains",
                            "value": "admin",
                            "case_sensitive": False
                        }
                    ]
                },
                "action": {
                    "type": "highlight",
                    "color": "yellow"
                },
                "order": 2,
                "is_active": True,
            }
        )
        if created:
            rule_counter += 1
        
        # Rule 3: AI rule for data quality check
        rule3, created = Rule.objects.get_or_create(
            client=client,
            group=rule_group,
            name="AI Quality Check - Missing Information",
            defaults={
                "description": "Use AI to identify jobs with incomplete or low-quality data",
                "rule_type": "AI",
                "ai_prompt": "Analyze this job/concierge item and determine if it has missing or incomplete critical information.\n\nCheck for:\n- Missing location (country or city)\n- Missing vendor/provider information\n- Missing member details\n- Incomplete or vague subject/description\n- Missing dates\n\nIf the item has significant missing information, return TRUE. Otherwise, return FALSE.\n\nItem data: {item_data}",
                "action": {
                    "type": "highlight",
                    "color": "orange"
                },
                "order": 3,
                "is_active": True,
            }
        )
        if created:
            rule_counter += 1
        
        # Rule 4: AI rule for duplicate detection
        rule4, created = Rule.objects.get_or_create(
            client=client,
            group=rule_group,
            name="AI Duplicate Detection",
            defaults={
                "description": "Use AI to identify potential duplicate entries",
                "rule_type": "AI",
                "ai_prompt": "Analyze this item and compare it with other items in the dataset to identify potential duplicates.\n\nConsider:\n- Similar subjects/descriptions\n- Same member ID\n- Same dates\n- Same location and vendor\n- Same request type\n\nIf this appears to be a duplicate of another entry, return TRUE. Otherwise, return FALSE.\n\nItem data: {item_data}",
                "action": {
                    "type": "highlight",
                    "color": "red"
                },
                "order": 4,
                "is_active": True,
            }
        )
        if created:
            rule_counter += 1
        
        # Rule 5: Standard rule to delete jobs with specific status
        rule5, created = Rule.objects.get_or_create(
            client=client,
            group=rule_group,
            name="Delete Cancelled Status Jobs",
            defaults={
                "description": "Delete jobs with 'Cancelled' status",
                "rule_type": "STANDARD",
                "conditions": {
                    "field": "Job_Status",
                    "operator": "equals",
                    "value": "Cancelled"
                },
                "action": {
                    "type": "delete"
                },
                "order": 5,
                "is_active": True,
            }
        )
        if created:
            rule_counter += 1
    
    print(f"Created {group_counter} rule groups and {rule_counter} rules")
    return group_counter, rule_counter


def main():
    print("=" * 60)
    print("Database Seeding Script")
    print("=" * 60)
    
    # Create users and clients
    all_clients, all_users, admin_user = create_users_and_clients()
    
    # Split clients: first 20 get jobs, last 20 get concierge items
    job_clients = all_clients[:20]
    concierge_clients = all_clients[20:40]
    
    print(f"\nClients {1}-{len(job_clients)}: Will have JOBS")
    print(f"Clients {len(job_clients)+1}-{len(all_clients)}: Will have CONCIERGE ITEMS")
    
    # Create jobs and concierge items
    create_jobs_for_clients(job_clients)
    create_concierge_for_clients(concierge_clients)
    
    # Create rule groups and rules
    group_count, rule_count = create_rule_groups_and_rules(all_clients, admin_user)
    
    print("\n" + "=" * 60)
    print("Database seeded successfully!")
    print("=" * 60)
    print(f"\nSummary:")
    print(f"  - {len(all_users)} users created")
    print(f"  - {len(all_clients)} clients created")
    print(f"  - {len(job_clients)} clients with ~{len(job_clients) * 200} jobs created")
    print(f"  - {len(concierge_clients)} clients with ~{len(concierge_clients) * 200} concierge items created")
    print(f"  - {group_count} rule groups created")
    print(f"  - {rule_count} rules created")


if __name__ == "__main__":
    main()
