# ai_tutor/recommender.py


# Purpose:
# Uses rule-based logic (like weakest category from scores) for recommendations.

# Complements semantic search with deterministic logic.

from exam_management.models import ExamAttempt, Exam
from resources.models import Article
from collections import defaultdict
from django.db.models import Count, Q
from quiz_core.models import Category, Tag
from .models import UserLearningHistory


def get_user_category_performance(user):
    """Returns a dict of {category: [scores]} for a user's exam attempts."""
    attempts = ExamAttempt.objects.filter(user=user, exam__category__isnull=False).select_related('exam__category')
    
    category_scores = defaultdict(list)
    for attempt in attempts:
        category = attempt.exam.category
        if category:
            category_scores[category].append(attempt.score or 0)

    return category_scores


def get_weakest_categories_with_scores(category_scores, top_n=3):
    """Returns top N weakest categories and their average scores."""
    sorted_categories = sorted(
        category_scores.items(),
        key=lambda item: (sum(item[1]) / len(item[1])) if item[1] else float('inf')
    )
    return [(cat, sum(scores) / len(scores)) for cat, scores in sorted_categories[:top_n]]



def recommend_exams_for_user(user, limit=5):
    category_scores = get_user_category_performance(user)
    weak_categories = get_weakest_categories_with_scores(category_scores)

    if not weak_categories:
        # fallback to most popular quizzes if user has no attempts
        return Exam.objects.filter(is_published=True).annotate(num_attempts=Count('examattempt')).order_by('-num_attempts')[:limit]
    weak_category_objs = [cat for cat, score in weak_categories]
    return Exam.objects.filter(
        is_published=True,
        category__in=weak_category_objs
    ).annotate(num_attempts=Count('examattempt')).order_by('-num_attempts')[:limit]


def recommend_articles_for_user(user, limit=5):
    category_scores = get_user_category_performance(user)
    weak_categories = get_weakest_categories_with_scores(category_scores)
    
    if not weak_categories:
        return Article.objects.all().order_by('-views', '-created_at')[:limit]
    weak_category_objs = [cat for cat, score in weak_categories]
    return Article.objects.filter(
        category__in=weak_category_objs
    ).order_by('-views', '-created_at')[:limit]
    
def get_user_recent_topics(user):
    from .models import UserLearningHistory
    history = UserLearningHistory.objects.filter(user=user).first()
    return [history.last_topic] if history else []
