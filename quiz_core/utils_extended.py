# quiz_core/utils_extended.py
"""
Extended Utilities for Quiz Core - Enterprise Edition
======================================================
Analytics, AI, reporting, and helper functions.

Integration with user_profiles:
- Award XP for question creation/review
- Log activities
- Update user statistics
"""
from django.db.models import Count, Avg, Q, F, Sum
from django.utils import timezone
from datetime import timedelta
import json

from .models import Question, Choice, Category, SubCategory, Tag
from .models_extended import (
    QuestionAnalytics, CategoryAnalytics, AnswerPattern,
    QuestionVersion, QuestionReview, QuestionFeedback,
    QuestionDifficulty, QuestionPool, QuestionAccessLog
)


# ==================== ANALYTICS FUNCTIONS ====================

def calculate_question_analytics(question):
    """
    Calculate comprehensive analytics for a question.
    Should be called after each exam attempt that includes this question.
    """
    from exam_management.models import UserAnswer
    
    # Get or create analytics
    analytics, created = QuestionAnalytics.objects.get_or_create(question=question)
    
    # Get all answers for this question
    answers = UserAnswer.objects.filter(question=question)
    
    # Update counts
    analytics.times_used = answers.values('exam').distinct().count()
    analytics.times_answered = answers.exclude(selected_choice=None, answer_text='').count()
    analytics.times_correct = answers.filter(is_correct=True).count()
    analytics.times_skipped = answers.filter(selected_choice=None, answer_text='').count()
    
    # Calculate difficulty score (0 = easy, 1 = hard)
    if analytics.times_answered > 0:
        success_rate = analytics.times_correct / analytics.times_answered
        analytics.difficulty_score = 1 - success_rate
    
    # Calculate time statistics if available
    time_data = answers.filter(time_spent__isnull=False)
    if time_data.exists():
        analytics.avg_time_seconds = time_data.aggregate(Avg('time_spent'))['time_spent__avg'] or 0
        # Median calculation (simplified)
        times = list(time_data.values_list('time_spent', flat=True))
        times.sort()
        if len(times) % 2 == 0:
            analytics.median_time_seconds = (times[len(times)//2] + times[len(times)//2 - 1]) / 2
        else:
            analytics.median_time_seconds = times[len(times)//2]
    
    # Calculate discrimination index (how well it differentiates performers)
    if analytics.times_answered >= 20:  # Need sufficient data
        analytics.discrimination_index = calculate_discrimination_index(question)
    
    # Update quality score based on multiple factors
    analytics.quality_score = calculate_quality_score(question, analytics)
    
    analytics.save()
    
    return analytics


def calculate_discrimination_index(question):
    """
    Calculate discrimination index: correlation between question performance
    and overall exam performance.
    
    Returns value between -1 and 1:
    - Positive values (0.3+): Good - high performers answer correctly
    - Near zero: Poor - doesn't differentiate ability
    - Negative: Very poor - low performers answer correctly
    """
    from exam_management.models import UserAnswer, ExamAttempt
    
    # Get all answers for this question
    answers = UserAnswer.objects.filter(question=question).select_related('exam', 'user')
    
    if answers.count() < 20:
        return 0.0
    
    # Get exam attempts and calculate total scores
    exam_ids = answers.values_list('exam_id', distinct=True)
    attempts = ExamAttempt.objects.filter(
        exam_id__in=exam_ids
    ).annotate(
        total_correct=Count('user_answers', filter=Q(user_answers__is_correct=True))
    )
    
    # Divide into top 27% and bottom 27%
    attempt_count = attempts.count()
    cutoff = int(attempt_count * 0.27)
    
    top_performers = attempts.order_by('-total_correct')[:cutoff]
    bottom_performers = attempts.order_by('total_correct')[:cutoff]
    
    # Calculate success rate for each group on this question
    top_user_ids = set(top_performers.values_list('user_id', flat=True))
    bottom_user_ids = set(bottom_performers.values_list('user_id', flat=True))
    
    top_correct = answers.filter(user_id__in=top_user_ids, is_correct=True).count()
    bottom_correct = answers.filter(user_id__in=bottom_user_ids, is_correct=True).count()
    
    if cutoff > 0:
        discrimination = (top_correct - bottom_correct) / cutoff
        return max(-1.0, min(1.0, discrimination))  # Clamp to [-1, 1]
    
    return 0.0


def calculate_quality_score(question, analytics):
    """
    Calculate overall quality score (0-1) based on multiple factors:
    - Usage frequency
    - Discrimination index
    - Feedback
    - Clarity
    - Time appropriateness
    """
    score_components = []
    
    # Usage factor (questions used more are validated)
    if analytics.times_used >= 50:
        score_components.append(1.0)
    elif analytics.times_used >= 20:
        score_components.append(0.8)
    elif analytics.times_used >= 5:
        score_components.append(0.6)
    else:
        score_components.append(0.4)
    
    # Discrimination factor (good questions differentiate ability)
    if analytics.discrimination_index >= 0.3:
        score_components.append(1.0)
    elif analytics.discrimination_index >= 0.15:
        score_components.append(0.7)
    elif analytics.discrimination_index >= 0:
        score_components.append(0.5)
    else:
        score_components.append(0.2)  # Negative discrimination is bad
    
    # Feedback factor
    total_feedback = analytics.positive_feedback_count + analytics.negative_feedback_count
    if total_feedback > 0:
        feedback_ratio = analytics.positive_feedback_count / total_feedback
        score_components.append(feedback_ratio)
    else:
        score_components.append(0.7)  # Neutral if no feedback
    
    # Issue reports (reduce score if many issues)
    if analytics.reported_issues_count == 0:
        score_components.append(1.0)
    elif analytics.reported_issues_count <= 2:
        score_components.append(0.8)
    else:
        score_components.append(0.5)
    
    # Calculate weighted average
    return sum(score_components) / len(score_components)


def calculate_category_analytics(category):
    """Calculate analytics for a category."""
    analytics, created = CategoryAnalytics.objects.get_or_create(category=category)
    
    # Get all questions in this category
    questions = Question.objects.filter(category=category)
    analytics.total_questions = questions.count()
    
    # Calculate average metrics from question analytics
    question_analytics = QuestionAnalytics.objects.filter(question__category=category)
    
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
        
        # Calculate average success rate
        total_answered = question_analytics.aggregate(Sum('times_answered'))['times_answered__sum'] or 0
        total_correct = question_analytics.aggregate(Sum('times_correct'))['times_correct__sum'] or 0
        
        if total_answered > 0:
            analytics.avg_success_rate = (total_correct / total_answered) * 100
    
    # Count questions needing review (low quality or many issues)
    analytics.questions_need_review = question_analytics.filter(
        Q(quality_score__lt=0.5) | Q(reported_issues_count__gte=3)
    ).count()
    
    analytics.save()
    return analytics


def update_answer_patterns(question):
    """Track which choices are selected how often."""
    from exam_management.models import UserAnswer
    
    # Get all answers for this question
    answers = UserAnswer.objects.filter(
        question=question,
        selected_choice__isnull=False
    )
    
    if not answers.exists():
        return
    
    total_answers = answers.count()
    
    # Calculate for each choice
    for choice in question.choices.all():
        selection_count = answers.filter(selected_choice=choice).count()
        percentage = (selection_count / total_answers) * 100 if total_answers > 0 else 0
        
        pattern, created = AnswerPattern.objects.update_or_create(
            question=question,
            choice=choice,
            defaults={
                'selection_count': selection_count,
                'percentage': percentage
            }
        )
        
        # Analyze if distractor is effective
        if not choice.is_correct:
            # Good distractors are selected by 15-30% of test takers
            pattern.is_distractor_effective = 15 <= percentage <= 30
            pattern.save()


# ==================== AI & DIFFICULTY ====================

def predict_question_difficulty(question):
    """
    Use AI/ML to predict question difficulty before it's used.
    Factors: question length, vocabulary, concept complexity, etc.
    """
    difficulty, created = QuestionDifficulty.objects.get_or_create(question=question)
    
    # Calculate complexity factors
    text_length = len(question.text.split())
    
    # Simple heuristic-based prediction (replace with ML model in production)
    complexity_score = 0.5
    
    # Longer questions tend to be harder
    if text_length > 50:
        complexity_score += 0.2
    elif text_length > 30:
        complexity_score += 0.1
    
    # Multiple correct answers increase complexity
    if question.type == 'MC' and question.is_multi_select():
        complexity_score += 0.15
    
    # Essay questions are generally harder
    if question.type == 'ES':
        complexity_score += 0.2
    
    # Matching and ordering are complex
    if question.type in ['MTC', 'ORD']:
        complexity_score += 0.15
    
    difficulty.complexity_score = min(1.0, complexity_score)
    
    # Determine level based on complexity
    if complexity_score < 0.3:
        difficulty.calculated_level = 'beginner'
    elif complexity_score < 0.6:
        difficulty.calculated_level = 'intermediate'
    elif complexity_score < 0.8:
        difficulty.calculated_level = 'advanced'
    else:
        difficulty.calculated_level = 'expert'
    
    # Confidence is lower until we have real data
    difficulty.confidence_score = 0.5
    
    difficulty.save()
    return difficulty


def auto_categorize_question(question_text):
    """
    Use AI to suggest category/subcategory for a question.
    Returns: (category, subcategory, confidence)
    """
    # In production, use NLP/ML model
    # For now, simple keyword matching
    
    keywords = {
        'mathematics': ['math', 'equation', 'calculate', 'number', 'algebra'],
        'science': ['atom', 'cell', 'physics', 'chemistry', 'biology'],
        'history': ['war', 'century', 'historical', 'ancient', 'revolution'],
        'literature': ['author', 'book', 'novel', 'poem', 'story'],
        'geography': ['country', 'capital', 'continent', 'ocean', 'mountain'],
    }
    
    text_lower = question_text.lower()
    
    for category_name, words in keywords.items():
        if any(word in text_lower for word in words):
            category, _ = Category.objects.get_or_create(name=category_name.title())
            return category, None, 0.7
    
    # Default category
    category, _ = Category.objects.get_or_create(name='General')
    return category, None, 0.3


def detect_similar_questions(question, threshold=0.8):
    """
    Find similar questions to detect duplicates or near-duplicates.
    Uses simple text similarity (upgrade to embeddings in production).
    """
    from difflib import SequenceMatcher
    
    all_questions = Question.objects.exclude(id=question.id)
    similar = []
    
    for q in all_questions:
        similarity = SequenceMatcher(None, question.text, q.text).ratio()
        if similarity >= threshold:
            similar.append({
                'question': q,
                'similarity': similarity
            })
    
    return sorted(similar, key=lambda x: x['similarity'], reverse=True)


# ==================== VERSIONING ====================

def create_question_version(question, changed_by, change_reason='', change_type='updated'):
    """Create a new version snapshot of a question."""
    # Get current version number
    last_version = QuestionVersion.objects.filter(question=question).order_by('-version_number').first()
    version_number = (last_version.version_number + 1) if last_version else 1
    
    # Serialize current state
    question_data = {
        'text': question.text,
        'type': question.type,
        'explanation': question.explanation,
        'category_id': question.category_id,
        'subcategory_id': question.subcategory_id,
        'image': question.image.url if question.image else None,
    }
    
    choices_data = list(question.choices.values(
        'id', 'text', 'image', 'is_correct', 'order'
    ))
    
    # Create version
    version = QuestionVersion.objects.create(
        question=question,
        version_number=version_number,
        question_data=question_data,
        choices_data=choices_data,
        changed_by=changed_by,
        change_reason=change_reason,
        change_type=change_type
    )
    
    return version


def restore_question_version(version):
    """Restore a question to a specific version."""
    question = version.question
    
    # Restore question data
    data = version.question_data
    question.text = data['text']
    question.type = data['type']
    question.explanation = data['explanation']
    question.category_id = data['category_id']
    question.subcategory_id = data['subcategory_id']
    question.save()
    
    # Restore choices
    question.choices.all().delete()
    for choice_data in version.choices_data:
        Choice.objects.create(
            question=question,
            text=choice_data['text'],
            image=choice_data.get('image'),
            is_correct=choice_data['is_correct'],
            order=choice_data['order']
        )
    
    # Create new version record
    create_question_version(
        question,
        changed_by=None,  # System restore
        change_reason=f'Restored to version {version.version_number}',
        change_type='updated'
    )
    
    return question


# ==================== REPORTING ====================

def generate_question_report(question):
    """Generate comprehensive report for a question."""
    analytics = QuestionAnalytics.objects.filter(question=question).first()
    difficulty = QuestionDifficulty.objects.filter(question=question).first()
    reviews = QuestionReview.objects.filter(question=question)
    feedback = QuestionFeedback.objects.filter(question=question)
    
    report = {
        'question_id': str(question.id),
        'question_text': question.text,
        'type': question.get_type_display(),
        'category': question.category.name if question.category else None,
        
        # Performance
        'performance': {
            'times_used': analytics.times_used if analytics else 0,
            'times_answered': analytics.times_answered if analytics else 0,
            'success_rate': analytics.success_rate if analytics else 0,
            'difficulty_score': analytics.difficulty_score if analytics else 0.5,
            'discrimination_index': analytics.discrimination_index if analytics else 0,
        },
        
        # Quality
        'quality': {
            'quality_score': analytics.quality_score if analytics else 0.5,
            'clarity_score': analytics.clarity_score if analytics else 0.5,
            'positive_feedback': analytics.positive_feedback_count if analytics else 0,
            'negative_feedback': analytics.negative_feedback_count if analytics else 0,
            'issues_reported': analytics.reported_issues_count if analytics else 0,
        },
        
        # Difficulty Assessment
        'difficulty_assessment': {
            'calculated_level': difficulty.get_calculated_level_display() if difficulty else 'Unknown',
            'confidence': difficulty.confidence_score if difficulty else 0,
        },
        
        # Reviews
        'reviews': {
            'total': reviews.count(),
            'approved': reviews.filter(status='approved').count(),
            'rejected': reviews.filter(status='rejected').count(),
            'pending': reviews.filter(status='pending').count(),
            'avg_rating': reviews.aggregate(Avg('clarity_rating'))['clarity_rating__avg'],
        },
        
        # Feedback
        'feedback_summary': {
            'total': feedback.count(),
            'unresolved': feedback.filter(is_resolved=False).count(),
            'by_type': {
                feedback_type: feedback.filter(feedback_type=feedback_type).count()
                for feedback_type, _ in QuestionFeedback.FEEDBACK_TYPES
            }
        },
    }
    
    return report


def generate_category_report(category):
    """Generate comprehensive report for a category."""
    questions = Question.objects.filter(category=category)
    analytics = CategoryAnalytics.objects.filter(category=category).first()
    
    report = {
        'category': category.name,
        'total_questions': questions.count(),
        'questions_by_type': {
            q_type: questions.filter(type=q_type).count()
            for q_type, _ in Question._meta.get_field('type').choices
        },
        
        # Performance
        'performance': {
            'total_attempts': analytics.total_attempts if analytics else 0,
            'avg_success_rate': analytics.avg_success_rate if analytics else 0,
            'avg_difficulty': analytics.avg_difficulty if analytics else 0.5,
        },
        
        # Quality
        'quality': {
            'avg_quality_score': analytics.avg_quality_score if analytics else 0.5,
            'questions_need_review': analytics.questions_need_review if analytics else 0,
        },
        
        # Top performing questions
        'top_questions': [
            {
                'text': q.text[:100],
                'success_rate': q.analytics.success_rate if hasattr(q, 'analytics') else 0
            }
            for q in questions.filter(analytics__isnull=False).order_by('-analytics__quality_score')[:5]
        ],
        
        # Needs improvement
        'needs_improvement': [
            {
                'text': q.text[:100],
                'quality_score': q.analytics.quality_score if hasattr(q, 'analytics') else 0
            }
            for q in questions.filter(analytics__isnull=False).order_by('analytics__quality_score')[:5]
        ],
    }
    
    return report


# ==================== ACCESS LOGGING ====================

def log_question_access(question, user, action, request=None, details=None):
    """Log access to a question for audit trail."""
    log_data = {
        'question': question,
        'user': user,
        'action': action,
        'details': details or {}
    }
    
    if request:
        log_data['ip_address'] = get_client_ip(request)
        log_data['user_agent'] = request.META.get('HTTP_USER_AGENT', '')
    
    return QuestionAccessLog.objects.create(**log_data)


def get_client_ip(request):
    """Extract client IP address from request."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


# ==================== INTEGRATION WITH USER_PROFILES ====================

def award_question_creation_xp(user, question):
    """Award XP when user creates a question."""
    try:
        from user_profiles.utils import award_xp
        
        # Base XP for creating question
        base_xp = 25
        
        # Bonus XP based on question type complexity
        complexity_bonus = {
            'MC': 0,
            'TF': 0,
            'ES': 10,
            'ORD': 15,
            'IMG': 10,
            'IML': 15,
            'MTC': 20,
        }
        
        total_xp = base_xp + complexity_bonus.get(question.type, 0)
        
        award_xp(
            user=user,
            points=total_xp,
            reason=f"Created question: {question.text[:50]}"
        )
    except ImportError:
        pass  # user_profiles not available


def award_review_xp(user, review):
    """Award XP when user reviews a question."""
    try:
        from user_profiles.utils import award_xp
        
        # XP based on review quality
        xp = 15
        if review.comments:
            xp += 5
        if review.suggestions:
            xp += 5
        
        award_xp(
            user=user,
            points=xp,
            reason=f"Reviewed question: {review.question.text[:50]}"
        )
    except ImportError:
        pass


def log_question_activity(user, action, question):
    """Log activity to user_profiles."""
    try:
        from user_profiles.utils import log_activity
        
        log_activity(
            user=user,
            activity_type='question',
            description=f"{action}: {question.text[:100]}"
        )
    except ImportError:
        pass


# ==================== BULK OPERATIONS ====================

def bulk_calculate_analytics(question_ids=None):
    """Calculate analytics for multiple questions."""
    if question_ids:
        questions = Question.objects.filter(id__in=question_ids)
    else:
        questions = Question.objects.all()
    
    count = 0
    for question in questions:
        calculate_question_analytics(question)
        update_answer_patterns(question)
        count += 1
    
    return count


def bulk_recalculate_difficulty():
    """Recalculate difficulty for all questions with sufficient data."""
    questions = Question.objects.filter(
        analytics__times_answered__gte=10
    )
    
    count = 0
    for question in questions:
        predict_question_difficulty(question)
        count += 1
    
    return count
