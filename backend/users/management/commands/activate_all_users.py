from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

User = get_user_model()


class Command(BaseCommand):
    help = 'Activate all inactive users in the system'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be changed without making changes',
        )

    def handle(self, *args, **options):
        dry_run = options.get('dry_run', False)
        
        # Find all inactive users
        inactive_users = User.objects.filter(is_active=False)
        count = inactive_users.count()
        
        if count == 0:
            self.stdout.write(self.style.SUCCESS('✓ All users are already active'))
            return
        
        if dry_run:
            self.stdout.write(self.style.WARNING(f'DRY RUN: Would activate {count} user(s):'))
            for user in inactive_users:
                self.stdout.write(f'  - {user.username} ({user.email})')
            return
        
        # Activate all inactive users
        for user in inactive_users:
            user.is_active = True
            user.save()
            self.stdout.write(f'✓ Activated user: {user.username} ({user.email})')
        
        self.stdout.write(
            self.style.SUCCESS(f'\n✓ Successfully activated {count} user(s)')
        )
