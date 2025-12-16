# quiz_core/management/commands/review_stats.py
"""
Display Review Statistics
"""
from django.core.management.base import BaseCommand
from quiz_core.models_extended import QuestionReview, QuestionFeedback
from django.db.models import Count


class Command(BaseCommand):
    help = 'Display review and feedback statistics'
    
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('=== Review Statistics ==='))
        
        # Review stats
        total_reviews = QuestionReview.objects.count()
        reviews_by_status = QuestionReview.objects.values('status').annotate(
            count=Count('id')
        )
        
        self.stdout.write(f'\nTotal Reviews: {total_reviews}')
        self.stdout.write('\nBy Status:')
        for item in reviews_by_status:
            self.stdout.write(f"  {item['status']}: {item['count']}")
        
        # Feedback stats
        self.stdout.write(self.style.SUCCESS('\n=== Feedback Statistics ==='))
        
        total_feedback = QuestionFeedback.objects.count()
        feedback_by_type = QuestionFeedback.objects.values('feedback_type').annotate(
            count=Count('id')
        )
        
        resolved = QuestionFeedback.objects.filter(is_resolved=True).count()
        unresolved = QuestionFeedback.objects.filter(is_resolved=False).count()
        
        self.stdout.write(f'\nTotal Feedback: {total_feedback}')
        self.stdout.write(f'Resolved: {resolved}')
        self.stdout.write(f'Unresolved: {unresolved}')
        
        self.stdout.write('\nBy Type:')
        for item in feedback_by_type:
            self.stdout.write(f"  {item['feedback_type']}: {item['count']}")