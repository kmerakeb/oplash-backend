# quiz_core/services/review_service.py
"""
Review Service - Business logic for question reviews.
"""
from django.db import transaction
from ..models_extended import QuestionReview, ReviewComment


class ReviewService:
    """Service for review operations."""
    
    @staticmethod
    @transaction.atomic
    def create_review(user, question, review_data):
        """Create a new question review."""
        review = QuestionReview.objects.create(
            question=question,
            reviewer=user,
            **review_data
        )
        return review
    
    @staticmethod
    def add_comment_to_review(user, review, comment_text):
        """Add a comment to a review."""
        comment = ReviewComment.objects.create(
            review=review,
            author=user,
            content=comment_text
        )
        return comment
    
    @staticmethod
    def get_pending_reviews(user=None):
        """Get pending reviews, optionally filtered by user."""
        reviews = QuestionReview.objects.filter(status='pending')
        
        if user:
            reviews = reviews.filter(reviewer=user)
        
        return reviews.select_related('question', 'reviewer')
