# quiz_core/services/analytics_service.py
"""
Analytics Service - Business logic for analytics calculations.
"""
from django.db.models import Count, Avg, Q, Sum
from ..models import Question
from ..models_extended import (
    QuestionAnalytics, CategoryAnalytics, AnswerPattern
)


class AnalyticsService:
    """Service for analytics operations."""
    
    @staticmethod
    def calculate_question_analytics(question):
        """
        Calculate comprehensive analytics for a question.
        """
        analytics, created = QuestionAnalytics.objects.get_or_create(
            question=question
        )
        
        # This would typically query UserAnswer model from exam_management
        # For now, we'll just update the analytics structure
        
        # Calculate difficulty based on success rate
        if analytics.times_answered >= 10:
            success_rate = analytics.times_correct / analytics.times_answered
            analytics.difficulty_score = 1 - success_rate
        
        # Calculate quality score
        analytics.quality_score = AnalyticsService._calculate_quality_score(analytics)
        
        analytics.save()
        return analytics
    
    @staticmethod
    def calculate_category_analytics(category):
        """Calculate analytics for a category."""
        analytics, created = CategoryAnalytics.objects.get_or_create(
            category=category
        )
        
        questions = Question.objects.filter(category=category)
        analytics.total_questions = questions.count()
        
        # Aggregate from question analytics
        question_analytics = QuestionAnalytics.objects.filter(
            question__category=category
        )
        
        if question_analytics.exists():
            analytics.total_attempts = question_analytics.aggregate(
                Sum('times_answered')
            )['times_answered__sum'] or 0
            
            analytics.avg_difficulty = question_analytics.aggregate(
                Avg('difficulty_score')
            )['difficulty_score__avg'] or 0.5
            
            analytics.avg_quality_score = question_analytics.aggregate(
                Avg('quality_score')
            )['quality_score__avg'] or 0.5
        
        analytics.save()
        return analytics
    
    @staticmethod
    def bulk_recalculate_analytics():
        """Recalculate analytics for all questions."""
        questions = Question.objects.all()
        count = 0
        
        for question in questions:
            AnalyticsService.calculate_question_analytics(question)
            count += 1
        
        return count
    
    @staticmethod
    def _calculate_quality_score(analytics):
        """Calculate overall quality score."""
        scores = []
        
        # Usage factor
        if analytics.times_used >= 50:
            scores.append(1.0)
        elif analytics.times_used >= 20:
            scores.append(0.8)
        else:
            scores.append(0.6)
        
        # Discrimination factor
        if analytics.discrimination_index >= 0.3:
            scores.append(1.0)
        elif analytics.discrimination_index >= 0.15:
            scores.append(0.7)
        else:
            scores.append(0.5)
        
        # Feedback factor
        total_feedback = analytics.positive_feedback_count + analytics.negative_feedback_count
        if total_feedback > 0:
            feedback_ratio = analytics.positive_feedback_count / total_feedback
            scores.append(feedback_ratio)
        else:
            scores.append(0.7)
        
        return sum(scores) / len(scores)
