# quiz_core/management/commands/fix_analytics.py
"""
Fix Missing Analytics Records
"""
from django.core.management.base import BaseCommand
from quiz_core.models import Question
from quiz_core.models_extended import QuestionAnalytics


class Command(BaseCommand):
    help = 'Create missing analytics records for questions'
    
    def handle(self, *args, **options):
        self.stdout.write('Checking for questions without analytics...')
        
        questions_without_analytics = Question.objects.filter(
            analytics__isnull=True
        )
        
        count = questions_without_analytics.count()
        
        if count == 0:
            self.stdout.write(
                self.style.SUCCESS('✓ All questions have analytics records')
            )
            return
        
        self.stdout.write(f'Found {count} questions without analytics')
        self.stdout.write('Creating analytics records...')
        
        created = 0
        for question in questions_without_analytics:
            QuestionAnalytics.objects.create(question=question)
            created += 1
        
        self.stdout.write(
            self.style.SUCCESS(f'✓ Created {created} analytics records')
        )
