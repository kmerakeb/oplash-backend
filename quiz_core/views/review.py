# quiz_core/views/review.py
"""
Review & Collaboration Views
=============================
Peer review, comments, and feedback management.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Count, Avg
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.utils import timezone

from ..models import Question
from ..models_extended import QuestionReview, QuestionComment, QuestionFeedback
from ..forms_extended import QuestionReviewForm, QuestionCommentForm, QuestionFeedbackForm
from ..utils_extended import award_review_xp


@login_required
def review_dashboard(request):
    """Dashboard for all review activities."""
    
    # Pending reviews
    pending_reviews = QuestionReview.objects.filter(
        status='pending'
    ).select_related('question', 'reviewer').order_by('-created_at')
    
    # My reviews
    my_reviews = QuestionReview.objects.filter(
        reviewer=request.user
    ).select_related('question').order_by('-created_at')[:10]
    
    # Questions needing review
    questions_needing_review = Question.objects.annotate(
        review_count=Count('reviews')
    ).filter(review_count=0).order_by('-created_at')[:10]
    
    # Review statistics
    review_stats = {
        'pending': QuestionReview.objects.filter(status='pending').count(),
        'approved': QuestionReview.objects.filter(status='approved').count(),
        'rejected': QuestionReview.objects.filter(status='rejected').count(),
        'needs_revision': QuestionReview.objects.filter(status='needs_revision').count(),
    }
    
    # My review stats
    my_stats = {
        'total': my_reviews.count(),
        'this_month': QuestionReview.objects.filter(
            reviewer=request.user,
            created_at__month=timezone.now().month
        ).count(),
    }
    
    context = {
        'pending_reviews': pending_reviews,
        'my_reviews': my_reviews,
        'questions_needing_review': questions_needing_review,
        'review_stats': review_stats,
        'my_stats': my_stats,
    }
    
    return render(request, 'quiz_core/review_dashboard.html', context)


@login_required
def review_question(request, question_id):
    """Submit a review for a question."""
    question = get_object_or_404(Question, id=question_id)
    
    # Check if already reviewed
    existing_review = QuestionReview.objects.filter(
        question=question,
        reviewer=request.user
    ).first()
    
    if request.method == 'POST':
        form = QuestionReviewForm(request.POST, instance=existing_review)
        if form.is_valid():
            review = form.save(commit=False)
            review.question = question
            review.reviewer = request.user
            
            if review.status != 'pending':
                review.completed_at = timezone.now()
            
            review.save()
            
            # Award XP
            award_review_xp(request.user, review)
            
            messages.success(request, 'Review submitted successfully!')
            return redirect('quiz_core:question_detail', question_id=question.id)
    else:
        form = QuestionReviewForm(instance=existing_review)
    
    # Get existing reviews
    other_reviews = QuestionReview.objects.filter(
        question=question
    ).exclude(reviewer=request.user).select_related('reviewer')
    
    context = {
        'form': form,
        'question': question,
        'existing_review': existing_review,
        'other_reviews': other_reviews,
    }
    
    return render(request, 'quiz_core/review_form.html', context)


@login_required
def review_list(request):
    """List all reviews with filtering."""
    reviews = QuestionReview.objects.select_related(
        'question', 'reviewer', 'question__category'
    ).order_by('-created_at')
    
    # Apply filters
    status = request.GET.get('status')
    if status:
        reviews = reviews.filter(status=status)
    
    reviewer = request.GET.get('reviewer')
    if reviewer:
        reviews = reviews.filter(reviewer__username__icontains=reviewer)
    
    # Pagination
    paginator = Paginator(reviews, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'current_status': status,
    }
    
    return render(request, 'quiz_core/review_list.html', context)


@login_required
def comment_add(request, question_id):
    """Add a comment to a question."""
    question = get_object_or_404(Question, id=question_id)
    parent_id = request.POST.get('parent_id')
    
    if request.method == 'POST':
        form = QuestionCommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.question = question
            comment.author = request.user
            
            if parent_id:
                parent = get_object_or_404(QuestionComment, id=parent_id)
                comment.parent = parent
            
            comment.save()
            
            if request.is_ajax():
                return JsonResponse({
                    'success': True,
                    'comment_id': str(comment.id),
                    'content': comment.content,
                    'author': comment.author.username,
                    'created_at': comment.created_at.isoformat(),
                })
            
            messages.success(request, 'Comment added successfully!')
            return redirect('quiz_core:question_detail', question_id=question.id)
    
    return redirect('quiz_core:question_detail', question_id=question.id)


@login_required
@require_http_methods(["POST"])
def comment_resolve(request, comment_id):
    """Mark a comment as resolved."""
    comment = get_object_or_404(QuestionComment, id=comment_id)
    
    # Check permissions (author or admin)
    if comment.author == request.user or request.user.is_staff:
        comment.is_resolved = True
        comment.save()
        
        if request.is_ajax():
            return JsonResponse({'success': True})
        
        messages.success(request, 'Comment marked as resolved.')
    else:
        if request.is_ajax():
            return JsonResponse({'success': False, 'error': 'Permission denied'}, status=403)
        messages.error(request, 'You do not have permission to resolve this comment.')
    
    return redirect('quiz_core:question_detail', question_id=comment.question.id)


@login_required
@require_http_methods(["POST"])
def comment_vote(request, comment_id):
    """Upvote or downvote a comment."""
    comment = get_object_or_404(QuestionComment, id=comment_id)
    vote_type = request.POST.get('vote_type')
    
    if vote_type == 'up':
        comment.upvotes += 1
    elif vote_type == 'down':
        comment.downvotes += 1
    else:
        return JsonResponse({'success': False, 'error': 'Invalid vote type'}, status=400)
    
    comment.save()
    
    return JsonResponse({
        'success': True,
        'upvotes': comment.upvotes,
        'downvotes': comment.downvotes,
    })


@login_required
def feedback_dashboard(request):
    """Dashboard for managing feedback."""
    
    # Unresolved feedback
    unresolved = QuestionFeedback.objects.filter(
        is_resolved=False
    ).select_related('question', 'user').order_by('-created_at')
    
    # Recently resolved
    recently_resolved = QuestionFeedback.objects.filter(
        is_resolved=True
    ).select_related('question', 'user', 'resolved_by').order_by('-resolved_at')[:10]
    
    # Feedback by type
    by_type = QuestionFeedback.objects.values('feedback_type').annotate(
        total=Count('id'),
        unresolved=Count('id', filter=Q(is_resolved=False))
    ).order_by('-total')
    
    # Questions with most feedback
    most_feedback = Question.objects.annotate(
        feedback_count=Count('feedback', filter=Q(feedback__is_resolved=False))
    ).filter(feedback_count__gt=0).order_by('-feedback_count')[:10]
    
    context = {
        'unresolved': unresolved,
        'recently_resolved': recently_resolved,
        'by_type': by_type,
        'most_feedback': most_feedback,
    }
    
    return render(request, 'quiz_core/feedback_dashboard.html', context)


@login_required
@require_http_methods(["POST"])
def feedback_resolve(request, feedback_id):
    """Resolve a feedback item."""
    feedback = get_object_or_404(QuestionFeedback, id=feedback_id)
    
    feedback.is_resolved = True
    feedback.resolved_by = request.user
    feedback.resolved_at = timezone.now()
    feedback.resolution_notes = request.POST.get('resolution_notes', '')
    feedback.save()
    
    if request.is_ajax():
        return JsonResponse({'success': True})
    
    messages.success(request, 'Feedback marked as resolved.')
    return redirect('quiz_core:feedback_dashboard')


@login_required
def comment_list(request, question_id):
    """List all comments for a question."""
    question = get_object_or_404(Question, id=question_id)
    
    # Get root comments (no parent)
    comments = QuestionComment.objects.filter(
        question=question,
        parent=None
    ).select_related('author').prefetch_related('replies').order_by('-created_at')
    
    context = {
        'question': question,
        'comments': comments,
    }
    
    return render(request, 'quiz_core/comment_list.html', context)


# AJAX Views

@login_required
def review_stats_json(request):
    """Return review statistics as JSON."""
    
    stats = {
        'total': QuestionReview.objects.count(),
        'by_status': {},
        'avg_ratings': {},
        'recent_activity': []
    }
    
    # By status
    for status, _ in QuestionReview.STATUS_CHOICES:
        stats['by_status'][status] = QuestionReview.objects.filter(status=status).count()
    
    # Average ratings
    avg = QuestionReview.objects.aggregate(
        clarity=Avg('clarity_rating'),
        difficulty=Avg('difficulty_rating'),
        relevance=Avg('relevance_rating'),
    )
    stats['avg_ratings'] = {k: round(v, 2) if v else 0 for k, v in avg.items()}
    
    # Recent activity
    recent = QuestionReview.objects.select_related(
        'reviewer', 'question'
    ).order_by('-created_at')[:5]
    
    stats['recent_activity'] = [
        {
            'reviewer': r.reviewer.username,
            'question': r.question.text[:50],
            'status': r.status,
            'created_at': r.created_at.isoformat(),
        }
        for r in recent
    ]
    
    return JsonResponse(stats)
