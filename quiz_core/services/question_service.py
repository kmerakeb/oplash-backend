# quiz_core/services/question_service.py
"""
Question Service - Business logic for question management.
"""
from django.db import transaction
from django.db.models import Q
from django.core.exceptions import ValidationError
from ..models import Question, Choice, Category, SubCategory, Tag
from ..models_extended import (
    QuestionAnalytics, QuestionVersion, QuestionCollaboration
)
import logging

logger = logging.getLogger(__name__)


class QuestionService:
    """Service for question management operations."""
    
    @staticmethod
    @transaction.atomic
    def create_question(user, question_data, choices_data=None):
        """
        Create a new question with choices.
        
        Args:
            user: User creating the question
            question_data: Dict with question fields
            choices_data: List of choice dicts
        
        Returns:
            Question instance
        """
        # Validate question data
        if not question_data.get('text'):
            raise ValidationError("Question text is required")
        
        if not question_data.get('type'):
            raise ValidationError("Question type is required")
        
        # Create question
        question = Question.objects.create(**question_data)
        
        # Create choices if provided
        if choices_data:
            QuestionService._create_choices(question, choices_data)
        
        # Create analytics
        QuestionAnalytics.objects.create(question=question)
        
        # Create initial version
        QuestionService._create_version(
            question=question,
            changed_by=user,
            change_type='created',
            change_reason='Initial creation'
        )
        
        logger.info(f"Question created: {question.id} by {user.username}")
        
        return question
    
    @staticmethod
    @transaction.atomic
    def update_question(user, question, question_data, choices_data=None):
        """
        Update an existing question.
        
        Args:
            user: User updating the question
            question: Question instance
            question_data: Dict with fields to update
            choices_data: Optional new choices data
        
        Returns:
            Updated Question instance
        """
        # Create version before update
        QuestionService._create_version(
            question=question,
            changed_by=user,
            change_type='updated',
            change_reason='Question updated'
        )
        
        # Update question fields
        for key, value in question_data.items():
            setattr(question, key, value)
        question.save()
        
        # Update choices if provided
        if choices_data is not None:
            question.choices.all().delete()
            QuestionService._create_choices(question, choices_data)
        
        logger.info(f"Question updated: {question.id} by {user.username}")
        
        return question
    
    @staticmethod
    @transaction.atomic
    def duplicate_question(user, question):
        """
        Create a duplicate of a question.
        
        Args:
            user: User duplicating the question
            question: Question to duplicate
        
        Returns:
            New Question instance
        """
        # Create duplicate
        duplicate = Question.objects.create(
            text=f"[Copy] {question.text}",
            type=question.type,
            explanation=question.explanation,
            image=question.image,
            category=question.category,
            subcategory=question.subcategory,
        )
        
        # Copy tags
        duplicate.tags.set(question.tags.all())
        
        # Copy choices
        for choice in question.choices.all():
            Choice.objects.create(
                question=duplicate,
                text=choice.text,
                image=choice.image,
                is_correct=choice.is_correct,
                order=choice.order
            )
        
        # Create analytics
        QuestionAnalytics.objects.create(question=duplicate)
        
        # Create version
        QuestionService._create_version(
            question=duplicate,
            changed_by=user,
            change_type='created',
            change_reason=f'Duplicated from question {question.id}'
        )
        
        logger.info(f"Question duplicated: {question.id} -> {duplicate.id}")
        
        return duplicate
    
    @staticmethod
    def search_questions(search_params):
        """
        Advanced question search.
        
        Args:
            search_params: Dict with search filters
        
        Returns:
            QuerySet of matching questions
        """
        questions = Question.objects.select_related(
            'category', 'subcategory'
        ).prefetch_related('tags', 'analytics')
        
        # Text search
        if search_text := search_params.get('search_text'):
            questions = questions.filter(
                Q(text__icontains=search_text) |
                Q(explanation__icontains=search_text)
            )
        
        # Type filter
        if question_types := search_params.get('types'):
            questions = questions.filter(type__in=question_types)
        
        # Category filter
        if category_ids := search_params.get('category_ids'):
            questions = questions.filter(category_id__in=category_ids)
        
        # Tag filter
        if tag_ids := search_params.get('tag_ids'):
            questions = questions.filter(tags__id__in=tag_ids).distinct()
        
        # Difficulty filter
        if 'difficulty_min' in search_params or 'difficulty_max' in search_params:
            difficulty_filter = Q()
            if difficulty_min := search_params.get('difficulty_min'):
                difficulty_filter &= Q(analytics__difficulty_score__gte=difficulty_min)
            if difficulty_max := search_params.get('difficulty_max'):
                difficulty_filter &= Q(analytics__difficulty_score__lte=difficulty_max)
            questions = questions.filter(difficulty_filter)
        
        # Quality filter
        if quality_min := search_params.get('quality_min'):
            questions = questions.filter(analytics__quality_score__gte=quality_min)
        
        # Date range
        if created_after := search_params.get('created_after'):
            questions = questions.filter(created_at__gte=created_after)
        if created_before := search_params.get('created_before'):
            questions = questions.filter(created_at__lte=created_before)
        
        # Sort
        sort_by = search_params.get('sort_by', '-created_at')
        questions = questions.order_by(sort_by)
        
        return questions
    
    @staticmethod
    def _create_choices(question, choices_data):
        """Create choices for a question."""
        for choice_data in choices_data:
            Choice.objects.create(
                question=question,
                **choice_data
            )
    
    @staticmethod
    def _create_version(question, changed_by, change_type, change_reason=''):
        """Create a version snapshot."""
        last_version = question.versions.order_by('-version_number').first()
        version_number = (last_version.version_number + 1) if last_version else 1
        
        QuestionVersion.objects.create(
            question=question,
            version_number=version_number,
            question_data={
                'text': question.text,
                'type': question.type,
                'explanation': question.explanation,
            },
            choices_data=[{
                'text': c.text,
                'is_correct': c.is_correct,
                'order': c.order
            } for c in question.choices.all()],
            changed_by=changed_by,
            change_type=change_type,
            change_reason=change_reason
        )
