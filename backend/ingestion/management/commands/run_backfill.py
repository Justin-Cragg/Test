"""
Management command for running backfill ingestion.

Usage:
    python manage.py run_backfill --source jobs --start-date 2024-01-01 --end-date 2024-12-31
    python manage.py run_backfill --source concierge --start-date 2024-01-01 --end-date 2024-12-31 --client "Client Name"
"""
from datetime import datetime

from django.core.management.base import BaseCommand, CommandError

from ingestion.tasks import ingest_jobs_task, ingest_concierge_task
from clients.models import CorporateClient


class Command(BaseCommand):
    help = 'Run a backfill ingestion from Snowflake for a date range'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--source',
            type=str,
            required=True,
            choices=['jobs', 'concierge'],
            help='Data source to backfill (jobs or concierge)'
        )
        parser.add_argument(
            '--start-date',
            type=str,
            required=True,
            help='Start date in YYYY-MM-DD format'
        )
        parser.add_argument(
            '--end-date',
            type=str,
            required=True,
            help='End date in YYYY-MM-DD format'
        )
        parser.add_argument(
            '--client',
            type=str,
            required=False,
            help='Optional client name to filter'
        )
        parser.add_argument(
            '--sync',
            action='store_true',
            help='Run synchronously (blocking) instead of async'
        )
    
    def handle(self, *args, **options):
        source = options['source']
        start_date_str = options['start_date']
        end_date_str = options['end_date']
        client_name = options.get('client')
        sync = options.get('sync', False)
        
        # Validate dates
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
        except ValueError as e:
            raise CommandError(f"Invalid date format: {e}")
        
        if start_date > end_date:
            raise CommandError("start-date must be before end-date")
        
        # Validate client if provided
        client_id = None
        if client_name:
            try:
                client = CorporateClient.objects.get(name__iexact=client_name)
                client_id = client.id
                self.stdout.write(f"Filtering by client: {client.name}")
            except CorporateClient.DoesNotExist:
                raise CommandError(f"Client '{client_name}' not found")
        
        # Select task
        if source == 'jobs':
            task = ingest_jobs_task
        else:
            task = ingest_concierge_task
        
        self.stdout.write(
            f"Starting {source} backfill from {start_date_str} to {end_date_str}..."
        )
        
        # Run task
        if sync:
            # Run synchronously
            result = task(
                trigger='backfill',
                client_id=client_id,
                start_date=start_date.isoformat(),
                end_date=end_date.isoformat()
            )
            
            self.stdout.write(self.style.SUCCESS(
                f"Backfill completed: {result}"
            ))
        else:
            # Run async via Celery
            result = task.delay(
                trigger='backfill',
                client_id=client_id,
                start_date=start_date.isoformat(),
                end_date=end_date.isoformat()
            )
            
            self.stdout.write(self.style.SUCCESS(
                f"Backfill task queued with ID: {result.id}"
            ))
            self.stdout.write(
                "Monitor progress in admin or wait for completion."
            )
