# quiz_core/management/commands/calculate_all_analytics.py
"""
Calculate Analytics for All Questions
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from quiz_core.services import AnalyticsService
from quiz_core.models import Question, Category


class Command(BaseCommand):
    help = 'Calculate analytics for all questions and categories'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--questions-only',
            action='store_true',
            help='Calculate only question analytics, skip categories',
        )
        parser.add_argument(
            '--categories-only',
            action='store_true',
            help='Calculate only category analytics, skip questions',
        )
    
    def handle(self, *args, **options):
        questions_only = options['questions_only']
        categories_only = options['categories_only']
        
        if not categories_only:
            self.stdout.write('Calculating question analytics...')
            count = AnalyticsService.bulk_recalculate_analytics()
            self.stdout.write(
                self.style.SUCCESS(f'✓ Calculated analytics for {count} questions')
            )
        
        if not questions_only:
            self.stdout.write('Calculating category analytics...')
            categories = Category.objects.all()
            count = 0
            
            for category in categories:
                AnalyticsService.calculate_category_analytics(category)
                count += 1
            
            self.stdout.write(
                self.style.SUCCESS(f'✓ Calculated analytics for {count} categories')
            )
        
        self.stdout.write(self.style.SUCCESS('Analytics calculation complete!'))