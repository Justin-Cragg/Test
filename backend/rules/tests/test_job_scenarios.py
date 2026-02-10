
from django.test import TestCase
from rules.models import Rule, RuleGroup
from clients.models import CorporateClient
from jobs.models import Job
from cleanser.services import CleanserService

class JobScenariosTest(TestCase):
    def setUp(self):
        self.client = CorporateClient.objects.create(name="Test Client Jobs")
        self.group = RuleGroup.objects.create(client=self.client, name="Test Group Jobs")
        self.service = CleanserService()
        
        # Create Sample Jobs
        # Job 1: To be deleted
        Job.objects.create(
            client=self.client,
            job_id="JOB-001",
            job_status="Cancelled",
            job_type="Standard",
            job_location_country="UK",
            raw_data={
                "job_id": "JOB-001",
                "job_status": "Cancelled",
                "job_type": "Standard",
                "job_location_country": "UK"
            }
        )
        
        # Job 2: To be highlighted
        Job.objects.create(
            client=self.client,
            job_id="JOB-002",
            job_status="Completed",
            job_type="VIP",
            job_location_country="USA",
            raw_data={
                "job_id": "JOB-002",
                "job_status": "Completed",
                "job_type": "VIP",
                "job_location_country": "USA"
            }
        )
        
        # Job 3: To be updated
        Job.objects.create(
            client=self.client,
            job_id="JOB-003",
            job_status="Active",
            job_type="Standard",
            job_location_country="UK",
            raw_data={
                "job_id": "JOB-003",
                "job_status": "Active",
                "job_type": "Standard",
                "job_location_country": "UK"
            }
        )

    def test_job_rules_execution(self):
        # Rule 1: Delete Cancelled Jobs
        Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Delete Cancelled",
            rule_type="STANDARD",
            order=1,
            conditions={
                "field": "job_status",
                "operator": "equals",
                "value": "Cancelled"
            },
            action={"type": "delete"}
        )

        # Rule 2: Highlight VIP Jobs
        Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Highlight VIP",
            rule_type="STANDARD",
            order=2,
            conditions={
                "field": "job_type",
                "operator": "equals",
                "value": "VIP"
            },
            action={"type": "highlight", "color": "purple"}
        )

        # Rule 3: Update Country UK -> United Kingdom
        Rule.objects.create(
            client=self.client,
            group=self.group,
            name="Normalize UK",
            rule_type="STANDARD",
            order=3,
            conditions={
                "field": "job_location_country",
                "operator": "equals",
                "value": "UK"
            },
            action={
                "type": "update",
                "updates": [
                    {"field": "job_location_country", "value": "United Kingdom"}
                ]
            }
        )

        # Run Cleansing
        results = self.service.run_cleansing(self.client)
        
        # --- Assertions ---
        
        # 1. Check Deletion (JOB-001)
        job_1 = Job.objects.get(job_id="JOB-001")
        self.assertTrue(job_1.is_deleted, "JOB-001 should be deleted")
        self.assertTrue(job_1.is_cleansed)

        # 2. Check Highlight (JOB-002)
        job_2 = Job.objects.get(job_id="JOB-002")
        self.assertFalse(job_2.is_deleted)
        highlights = job_2.cleansed_data.get('_highlights', [])
        self.assertTrue(any(h['rule'] == 'Highlight VIP' and h['color'] == 'purple' for h in highlights), "JOB-002 should be highlighted purple")

        # 3. Check Update (JOB-003)
        job_3 = Job.objects.get(job_id="JOB-003")
        self.assertEqual(job_3.cleansed_data.get('job_location_country'), "United Kingdom", "JOB-003 country should be updated to United Kingdom")
        
        # Check that JOB-001 (deleted) does not have updated data in cleansed_data (it should be empty or marked)
        # The service implementation sets cleansed_data = {} for deleted items.
        self.assertEqual(job_1.cleansed_data, {})

