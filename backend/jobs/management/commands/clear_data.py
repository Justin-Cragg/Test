from django.core.management.base import BaseCommand
from jobs.models import Job, ConciergeItem


class Command(BaseCommand):
    help = 'Clear all data from Jobs and ConciergeItems tables'

    def add_arguments(self, parser):
        parser.add_argument(
            '--jobs',
            action='store_true',
            help='Clear only Jobs table',
        )
        parser.add_argument(
            '--concierge',
            action='store_true',
            help='Clear only ConciergeItems table',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Skip confirmation prompt',
        )

    def handle(self, *args, **options):
        clear_jobs = options['jobs']
        clear_concierge = options['concierge']
        force = options['force']
        
        # If neither flag is specified, clear both
        if not clear_jobs and not clear_concierge:
            clear_jobs = True
            clear_concierge = True
        
        # Count current records
        job_count = Job.objects.count()
        concierge_count = ConciergeItem.objects.count()
        
        # Build confirmation message
        message_parts = []
        if clear_jobs:
            message_parts.append(f"{job_count} Job(s)")
        if clear_concierge:
            message_parts.append(f"{concierge_count} ConciergeItem(s)")
        
        if not force:
            self.stdout.write(
                self.style.WARNING(
                    f"This will delete {' and '.join(message_parts)}. "
                    "This action cannot be undone!"
                )
            )
            confirm = input("Are you sure you want to continue? (yes/no): ")
            if confirm.lower() != 'yes':
                self.stdout.write(self.style.ERROR("Operation cancelled."))
                return
        
        # Perform deletion
        deleted_counts = []
        
        if clear_jobs:
            deleted_job_count, _ = Job.objects.all().delete()
            deleted_counts.append(f"{deleted_job_count} Job(s)")
            self.stdout.write(
                self.style.SUCCESS(f"Successfully deleted {deleted_job_count} Job(s)")
            )
        
        if clear_concierge:
            deleted_concierge_count, _ = ConciergeItem.objects.all().delete()
            deleted_counts.append(f"{deleted_concierge_count} ConciergeItem(s)")
            self.stdout.write(
                self.style.SUCCESS(f"Successfully deleted {deleted_concierge_count} ConciergeItem(s)")
            )
        
        self.stdout.write(
            self.style.SUCCESS(
                f"✓ Data cleared: {' and '.join(deleted_counts)}"
            )
        )
