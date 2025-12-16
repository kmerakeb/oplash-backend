# quiz_core/services/pool_service.py
"""
Pool Service - Business logic for question pools.
"""
from django.db import transaction
from ..models import Question
from ..models_extended import QuestionPool, QuestionPoolMembership


class PoolService:
    """Service for question pool operations."""
    
    @staticmethod
    @transaction.atomic
    def create_pool(user, name, description='', is_public=False):
        """Create a new question pool."""
        pool = QuestionPool.objects.create(
            name=name,
            description=description,
            created_by=user,
            is_public=is_public
        )
        return pool
    
    @staticmethod
    @transaction.atomic
    def add_questions_to_pool(pool, question_ids, user):
        """Add questions to a pool."""
        added = 0
        
        for question_id in question_ids:
            try:
                question = Question.objects.get(id=question_id)
                
                if not QuestionPoolMembership.objects.filter(
                    pool=pool,
                    question=question
                ).exists():
                    QuestionPoolMembership.objects.create(
                        pool=pool,
                        question=question,
                        added_by=user,
                        order=pool.questions.count()
                    )
                    added += 1
            except Question.DoesNotExist:
                continue
        
        # Update pool statistics
        pool.total_questions = pool.questions.count()
        pool.save()
        
        return added
    
    @staticmethod
    def get_user_pools(user):
        """Get pools accessible by user."""
        return QuestionPool.objects.filter(
            Q(created_by=user) | Q(is_public=True)
        ).select_related('created_by')

