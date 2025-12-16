# quiz_core/views/analytics.py
"""
Analytics & Reporting Views
============================
Dashboards, reports, and statistics for questions.
"""
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Avg, Q, Sum
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from datetime import timedelta
import json

from ..models import Question, Category, SubCategory, Tag
from ..models_extended import (
    QuestionAnalytics, CategoryAnalytics, AnswerPattern,
    QuestionReview, QuestionFeedback
)
from ..forms_extended import AnalyticsFilterForm
from ..utils_extended import (
    generate_question_report, generate_category_report,
    calculate_category_analytics, bulk_calculate_analytics
)


@login_required
def analytics_dashboard(request):
    """Main analytics dashboard with key metrics."""
    
    # Overall statistics
    total_questions = Question.objects.count()
    total_categories = Category.objects.count()
    total_reviews = QuestionReview.objects.count()
    total_feedback = QuestionFeedback.objects.filter(is_resolved=False).count()
    
    # Questions by type
    questions_by_type = Question.objects.values('type').annotate(
        count=Count('id')
    ).order_by('-count')
    
    # Top categories by question count
    top_categories = Category.objects.annotate(
        question_count=Count('question')
    ).order_by('-question_count')[:10]
    
    # Recent analytics
    recent_analytics = QuestionAnalytics.objects.select_related(
        'question', 'question__category'
    ).order_by('-last_calculated')[:10]
    
    # Quality distribution
    quality_distribution = QuestionAnalytics.objects.aggregate(
        high_quality=Count('id', filter=Q(quality_score__gte=0.8)),
        medium_quality=Count('id', filter=Q(quality_score__gte=0.5, quality_score__lt=0.8)),
        low_quality=Count('id', filter=Q(quality_score__lt=0.5)),
    )
    
    # Difficulty distribution
    difficulty_distribution = QuestionAnalytics.objects.aggregate(
        easy=Count('id', filter=Q(difficulty_score__lt=0.3)),
        medium=Count('id', filter=Q(difficulty_score__gte=0.3, difficulty_score__lt=0.7)),
        hard=Count('id', filter=Q(difficulty_score__gte=0.7)),
    )
    
    # Average metrics
    avg_metrics = QuestionAnalytics.objects.aggregate(
        avg_difficulty=Avg('difficulty_score'),
        avg_quality=Avg('quality_score'),
        avg_success_rate=Avg('times_correct') / Avg('times_answered') * 100 if QuestionAnalytics.objects.filter(times_answered__gt=0).exists() else 0,
    )
    
    # Most used questions
    most_used = QuestionAnalytics.objects.select_related(
        'question'
    ).order_by('-times_used')[:10]
    
    # Questions needing attention
    needs_attention = QuestionAnalytics.objects.filter(
        Q(quality_score__lt=0.5) | 
        Q(reported_issues_count__gte=3) |
        Q(discrimination_index__lt=0)
    ).select_related('question')[:10]
    
    context = {
        'total_questions': total_questions,
        'total_categories': total_categories,
        'total_reviews': total_reviews,
        'total_feedback': total_feedback,
        'questions_by_type': questions_by_type,
        'top_categories': top_categories,
        'recent_analytics': recent_analytics,
        'quality_distribution': quality_distribution,
        'difficulty_distribution': difficulty_distribution,
        'avg_metrics': avg_metrics,
        'most_used': most_used,
        'needs_attention': needs_attention,
    }
    
    return render(request, 'quiz_core/analytics_dashboard.html', context)


@login_required
def question_analytics_detail(request, question_id):
    """Detailed analytics for a specific question."""
    question = get_object_or_404(Question, id=question_id)
    
    # Generate comprehensive report
    report = generate_question_report(question)
    
    # Get answer patterns
    answer_patterns = AnswerPattern.objects.filter(
        question=question
    ).select_related('choice').order_by('-selection_count')
    
    # Get feedback
    feedback = QuestionFeedback.objects.filter(
        question=question
    ).select_related('user').order_by('-created_at')
    
    # Get reviews
    reviews = QuestionReview.objects.filter(
        question=question
    ).select_related('reviewer').order_by('-created_at')
    
    context = {
        'question': question,
        'report': report,
        'answer_patterns': answer_patterns,
        'feedback': feedback,
        'reviews': reviews,
    }
    
    return render(request, 'quiz_core/question_analytics_detail.html', context)


@login_required
def category_analytics(request, category_id=None):
    """Analytics for categories."""
    
    if category_id:
        # Single category report
        category = get_object_or_404(Category, id=category_id)
        
        # Generate report
        report = generate_category_report(category)
        
        # Get subcategory breakdown
        subcategories = SubCategory.objects.filter(
            category=category
        ).annotate(
            question_count=Count('question')
        ).order_by('-question_count')
        
        context = {
            'category': category,
            'report': report,
            'subcategories': subcategories,
        }
        
        return render(request, 'quiz_core/category_analytics_detail.html', context)
    
    else:
        # All categories overview
        categories = Category.objects.annotate(
            question_count=Count('question'),
            avg_difficulty=Avg('question__analytics__difficulty_score'),
            avg_quality=Avg('question__analytics__quality_score'),
        ).order_by('-question_count')
        
        context = {
            'categories': categories,
        }
        
        return render(request, 'quiz_core/category_analytics_list.html', context)


@login_required
def performance_trends(request):
    """Show performance trends over time."""
    form = AnalyticsFilterForm(request.GET or None)
    
    # Default to last 30 days
    date_to = timezone.now()
    date_from = date_to - timedelta(days=30)
    
    if form.is_valid():
        if form.cleaned_data.get('date_from'):
            date_from = form.cleaned_data['date_from']
        if form.cleaned_data.get('date_to'):
            date_to = form.cleaned_data['date_to']
    
    # Get analytics in date range
    analytics = QuestionAnalytics.objects.filter(
        last_calculated__gte=date_from,
        last_calculated__lte=date_to
    ).select_related('question')
    
    # Calculate trends
    trends = {
        'difficulty': analytics.values('last_calculated__date').annotate(
            avg=Avg('difficulty_score')
        ).order_by('last_calculated__date'),
        'quality': analytics.values('last_calculated__date').annotate(
            avg=Avg('quality_score')
        ).order_by('last_calculated__date'),
        'usage': analytics.values('last_calculated__date').annotate(
            total=Sum('times_used')
        ).order_by('last_calculated__date'),
    }
    
    context = {
        'form': form,
        'date_from': date_from,
        'date_to': date_to,
        'trends': trends,
    }
    
    return render(request, 'quiz_core/performance_trends.html', context)


@login_required
def quality_report(request):
    """Generate quality report for all questions."""
    
    # Group questions by quality
    high_quality = QuestionAnalytics.objects.filter(
        quality_score__gte=0.8
    ).select_related('question', 'question__category').order_by('-quality_score')[:20]
    
    medium_quality = QuestionAnalytics.objects.filter(
        quality_score__gte=0.5,
        quality_score__lt=0.8
    ).select_related('question', 'question__category').count()
    
    low_quality = QuestionAnalytics.objects.filter(
        quality_score__lt=0.5
    ).select_related('question', 'question__category').order_by('quality_score')[:20]
    
    # Quality by category
    quality_by_category = CategoryAnalytics.objects.select_related(
        'category'
    ).order_by('-avg_quality_score')
    
    context = {
        'high_quality': high_quality,
        'medium_quality_count': medium_quality,
        'low_quality': low_quality,
        'quality_by_category': quality_by_category,
    }
    
    return render(request, 'quiz_core/quality_report.html', context)


@login_required
def difficulty_report(request):
    """Generate difficulty report for all questions."""
    
    # Group questions by difficulty
    easy = QuestionAnalytics.objects.filter(
        difficulty_score__lt=0.3
    ).select_related('question', 'question__category').order_by('difficulty_score')[:20]
    
    medium = QuestionAnalytics.objects.filter(
        difficulty_score__gte=0.3,
        difficulty_score__lt=0.7
    ).select_related('question', 'question__category').count()
    
    hard = QuestionAnalytics.objects.filter(
        difficulty_score__gte=0.7
    ).select_related('question', 'question__category').order_by('-difficulty_score')[:20]
    
    # Difficulty by category
    difficulty_by_category = CategoryAnalytics.objects.select_related(
        'category'
    ).order_by('-avg_difficulty')
    
    context = {
        'easy': easy,
        'medium_count': medium,
        'hard': hard,
        'difficulty_by_category': difficulty_by_category,
    }
    
    return render(request, 'quiz_core/difficulty_report.html', context)


@login_required
def feedback_report(request):
    """Report on all feedback."""
    
    # Unresolved feedback
    unresolved = QuestionFeedback.objects.filter(
        is_resolved=False
    ).select_related('question', 'user').order_by('-created_at')
    
    # Feedback by type
    by_type = QuestionFeedback.objects.values('feedback_type').annotate(
        count=Count('id'),
        resolved=Count('id', filter=Q(is_resolved=True)),
        unresolved=Count('id', filter=Q(is_resolved=False)),
    ).order_by('-count')
    
    # Questions with most issues
    most_issues = Question.objects.annotate(
        feedback_count=Count('feedback', filter=Q(feedback__is_resolved=False))
    ).filter(feedback_count__gt=0).order_by('-feedback_count')[:20]
    
    context = {
        'unresolved': unresolved,
        'by_type': by_type,
        'most_issues': most_issues,
    }
    
    return render(request, 'quiz_core/feedback_report.html', context)


# AJAX/API Views

@login_required
def analytics_data_json(request):
    """Return analytics data as JSON for charts."""
    
    # Questions by type
    by_type = list(Question.objects.values('type').annotate(
        count=Count('id')
    ))
    
    # Quality distribution
    quality = {
        'high': QuestionAnalytics.objects.filter(quality_score__gte=0.8).count(),
        'medium': QuestionAnalytics.objects.filter(quality_score__gte=0.5, quality_score__lt=0.8).count(),
        'low': QuestionAnalytics.objects.filter(quality_score__lt=0.5).count(),
    }
    
    # Difficulty distribution
    difficulty = {
        'easy': QuestionAnalytics.objects.filter(difficulty_score__lt=0.3).count(),
        'medium': QuestionAnalytics.objects.filter(difficulty_score__gte=0.3, difficulty_score__lt=0.7).count(),
        'hard': QuestionAnalytics.objects.filter(difficulty_score__gte=0.7).count(),
    }
    
    # Top categories
    categories = list(Category.objects.annotate(
        count=Count('question')
    ).values('name', 'count').order_by('-count')[:10])
    
    data = {
        'by_type': by_type,
        'quality': quality,
        'difficulty': difficulty,
        'categories': categories,
    }
    
    return JsonResponse(data)


@login_required
def export_analytics_csv(request):
    """Export analytics data as CSV."""
    import csv
    from django.utils.text import slugify
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="question_analytics_{timezone.now().date()}.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'Question ID', 'Question Text', 'Type', 'Category',
        'Times Used', 'Times Answered', 'Success Rate %',
        'Difficulty Score', 'Quality Score', 'Discrimination Index'
    ])
    
    analytics = QuestionAnalytics.objects.select_related(
        'question', 'question__category'
    ).all()
    
    for a in analytics:
        writer.writerow([
            str(a.question.id),
            a.question.text[:100],
            a.question.get_type_display(),
            a.question.category.name if a.question.category else '',
            a.times_used,
            a.times_answered,
            f"{a.success_rate:.1f}",
            f"{a.difficulty_score:.2f}",
            f"{a.quality_score:.2f}",
            f"{a.discrimination_index:.2f}",
        ])
    
    return response


@login_required
def recalculate_all_analytics(request):
    """Recalculate analytics for all questions (background task)."""
    if request.method == 'POST':
        try:
            count = bulk_calculate_analytics()
            return JsonResponse({
                'success': True,
                'message': f'Recalculated analytics for {count} questions.'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=400)
    
    return JsonResponse({'error': 'POST required'}, status=405)
