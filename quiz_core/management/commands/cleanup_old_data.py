# quiz_core/management/commands/cleanup_old_data.py
"""
Cleanup Old Data (Versions, Logs, etc.)
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from quiz_core.models_extended import (
    QuestionVersion, QuestionAccessLog, BulkImportLog
)


class Command(BaseCommand):
    help = 'Cleanup old data (versions, logs, etc.)'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=90,
            help='Keep data from last N days (default: 90)',
        )
        parser.add_argument(
            '--keep-versions',
            type=int,
            default=10,
            help='Number of versions to keep per question (default: 10)',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be deleted without actually deleting',
        )
    
    def handle(self, *args, **options):
        days = options['days']
        keep_versions = options['keep_versions']
        dry_run = options['dry_run']
        
        cutoff_date = timezone.now() - timedelta(days=days)
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING('DRY RUN - No data will be deleted')
            )
        
        # Cleanup old versions (keep last N per question)
        self.stdout.write('Cleaning up old question versions...')
        from quiz_core.models import Question
        
        deleted_versions = 0
        for question in Question.objects.all():
            versions = question.versions.order_by('-version_number')
            if versions.count() > keep_versions:
                old_versions = versions[keep_versions:]
                count = old_versions.count()
                if not dry_run:
                    old_versions.delete()
                deleted_versions += count
        
        self.stdout.write(
            self.style.SUCCESS(
                f'✓ {"Would delete" if dry_run else "Deleted"} '
                f'{deleted_versions} old versions'
            )
        )
        
        # Cleanup old access logs
        self.stdout.write('Cleaning up old access logs...')
        old_logs = QuestionAccessLog.objects.filter(
            timestamp__lt=cutoff_date
        )
        count = old_logs.count()
        if not dry_run:
            old_logs.delete()
        
        self.stdout.write(
            self.style.SUCCESS(
                f'✓ {"Would delete" if dry_run else "Deleted"} '
                f'{count} old access logs'
            )
        )
        
        # Cleanup old import logs
        self.stdout.write('Cleaning up old import logs...')
        old_imports = BulkImportLog.objects.filter(
            started_at__lt=cutoff_date,
            status__in=['completed', 'failed']
        )
        count = old_imports.count()
        if not dry_run:
            old_imports.delete()
        
        self.stdout.write(
            self.style.SUCCESS(
                f'✓ {"Would delete" if dry_run else "Deleted"} '
                f'{count} old import logs'
            )
        )
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    'This was a dry run. Run without --dry-run to actually delete data.'
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS('Cleanup complete!')
            )
