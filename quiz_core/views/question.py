# quiz_core/views/question.py
"""
Question Management Views
=========================
CRUD operations and management for questions.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Count, Avg
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods

from ..models import Question, Choice, Category, SubCategory, Tag
from ..models_extended import (
    QuestionAnalytics, QuestionVersion, QuestionReview,
    QuestionComment, QuestionFeedback, QuestionDifficulty
)
from ..forms import get_form_for_question
from ..forms_extended import (
    EnhancedQuestionForm, BulkChoiceForm, QuestionSearchForm,
    QuestionFeedbackForm, QuickEditQuestionForm
)
from ..utils_extended import (
    create_question_version, calculate_question_analytics,
    predict_question_difficulty, detect_similar_questions,
    log_question_access, award_question_creation_xp
)


@login_required
def question_list(request):
    """Display paginated list of questions with advanced filtering."""
    form = QuestionSearchForm(request.GET or None)
    questions = Question.objects.all().select_related(
        'category', 'subcategory', 'analytics', 'difficulty'
    ).prefetch_related('tags', 'choices')
    
    # Apply filters
    if form.is_valid():
        q = form.cleaned_data.get('q')
        if q:
            questions = questions.filter(
                Q(text__icontains=q) |
                Q(explanation__icontains=q) |
                Q(category__name__icontains=q)
            )
        
        question_type = form.cleaned_data.get('type')
        if question_type:
            questions = questions.filter(type=question_type)
        
        category = form.cleaned_data.get('category')
        if category:
            questions = questions.filter(category=category)
        
        subcategory = form.cleaned_data.get('subcategory')
        if subcategory:
            questions = questions.filter(subcategory=subcategory)
        
        tags = form.cleaned_data.get('tags')
        if tags:
            for tag in tags:
                questions = questions.filter(tags=tag)
        
        difficulty_min = form.cleaned_data.get('difficulty_min')
        if difficulty_min is not None:
            questions = questions.filter(analytics__difficulty_score__gte=difficulty_min)
        
        difficulty_max = form.cleaned_data.get('difficulty_max')
        if difficulty_max is not None:
            questions = questions.filter(analytics__difficulty_score__lte=difficulty_max)
        
        quality_min = form.cleaned_data.get('quality_min')
        if quality_min is not None:
            questions = questions.filter(analytics__quality_score__gte=quality_min)
        
        sort_by = form.cleaned_data.get('sort_by', '-created_at')
        questions = questions.order_by(sort_by)
    else:
        questions = questions.order_by('-created_at')
    
    # Pagination
    paginator = Paginator(questions, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'form': form,
        'page_obj': page_obj,
        'total_questions': questions.count(),
    }
    
    return render(request, 'quiz_core/question_list.html', context)


@login_required
def question_detail(request, question_id):
    """Display detailed view of a question with analytics."""
    question = get_object_or_404(
        Question.objects.select_related(
            'category', 'subcategory', 'analytics', 'difficulty'
        ).prefetch_related('tags', 'choices', 'reviews', 'feedback', 'versions'),
        id=question_id
    )
    
    # Log access
    log_question_access(question, request.user, 'view', request)
    
    # Get related data
    analytics = getattr(question, 'analytics', None)
    difficulty = getattr(question, 'difficulty', None)
    reviews = question.reviews.select_related('reviewer').order_by('-created_at')[:5]
    feedback = question.feedback.filter(is_resolved=False).order_by('-created_at')[:5]
    versions = question.versions.select_related('changed_by').order_by('-version_number')[:5]
    comments = question.comments.filter(parent=None).select_related('author').order_by('-created_at')[:10]
    
    # Similar questions
    similar = detect_similar_questions(question, threshold=0.7)[:5]
    
    context = {
        'question': question,
        'analytics': analytics,
        'difficulty': difficulty,
        'reviews': reviews,
        'feedback': feedback,
        'versions': versions,
        'comments': comments,
        'similar_questions': similar,
    }
    
    return render(request, 'quiz_core/question_detail.html', context)


@login_required
def question_create(request):
    """Create a new question with AI assistance."""
    if request.method == 'POST':
        form = EnhancedQuestionForm(request.POST, request.FILES)
        choice_form = BulkChoiceForm(request.POST)
        
        if form.is_valid() and choice_form.is_valid():
            question = form.save(commit=False)
            
            # AI features
            if form.cleaned_data.get('auto_categorize') and not question.category:
                from ..utils_extended import auto_categorize_question
                category, subcategory, confidence = auto_categorize_question(question.text)
                question.category = category
                question.subcategory = subcategory
                messages.info(request, f'Auto-categorized as "{category.name}" (confidence: {confidence:.0%})')
            
            question.save()
            form.save_m2m()  # Save tags
            
            # Create choices
            choices_data = choice_form.get_choices_list()
            for choice_data in choices_data:
                Choice.objects.create(
                    question=question,
                    text=choice_data['text'],
                    is_correct=choice_data['is_correct'],
                    order=choice_data['order']
                )
            
            # Create initial version
            create_question_version(
                question, request.user,
                change_reason='Initial creation',
                change_type='created'
            )
            
            # Predict difficulty
            if form.cleaned_data.get('predict_difficulty'):
                predict_question_difficulty(question)
            
            # Check for duplicates
            if form.cleaned_data.get('check_duplicates'):
                similar = detect_similar_questions(question, threshold=0.8)
                if similar:
                    messages.warning(
                        request,
                        f'Found {len(similar)} similar question(s). Please review for duplicates.'
                    )
            
            # Award XP
            award_question_creation_xp(request.user, question)
            
            # Log access
            log_question_access(question, request.user, 'create', request)
            
            messages.success(request, 'Question created successfully!')
            return redirect('quiz_core:question_detail', question_id=question.id)
    else:
        form = EnhancedQuestionForm()
        choice_form = BulkChoiceForm()
    
    context = {
        'form': form,
        'choice_form': choice_form,
    }
    
    return render(request, 'quiz_core/question_form.html', context)


@login_required
def question_edit(request, question_id):
    """Edit an existing question."""
    question = get_object_or_404(Question, id=question_id)
    
    # Check permissions (you can add custom permission check here)
    
    if request.method == 'POST':
        form = QuickEditQuestionForm(request.POST, request.FILES, instance=question)
        
        if form.is_valid():
            # Create version before saving
            create_question_version(
                question, request.user,
                change_reason=request.POST.get('change_reason', 'Updated question'),
                change_type='updated'
            )
            
            question = form.save()
            
            # Recalculate analytics
            calculate_question_analytics(question)
            
            # Log access
            log_question_access(question, request.user, 'edit', request)
            
            messages.success(request, 'Question updated successfully!')
            return redirect('quiz_core:question_detail', question_id=question.id)
    else:
        form = QuickEditQuestionForm(instance=question)
    
    context = {
        'form': form,
        'question': question,
    }
    
    return render(request, 'quiz_core/question_edit.html', context)


@login_required
def question_duplicate(request, question_id):
    """Duplicate a question."""
    original = get_object_or_404(Question, id=question_id)
    
    # Create duplicate
    duplicate = Question.objects.create(
        text=f"{original.text} (Copy)",
        type=original.type,
        explanation=original.explanation,
        image=original.image,
        category=original.category,
        subcategory=original.subcategory,
    )
    duplicate.tags.set(original.tags.all())
    
    # Copy choices
    for choice in original.choices.all():
        Choice.objects.create(
            question=duplicate,
            text=choice.text,
            image=choice.image,
            is_correct=choice.is_correct,
            order=choice.order
        )
    
    # Create initial version
    create_question_version(
        duplicate, request.user,
        change_reason=f'Duplicated from question {original.id}',
        change_type='created'
    )
    
    # Log access
    log_question_access(original, request.user, 'duplicate', request)
    
    messages.success(request, f'Question duplicated! You can now edit the copy.')
    return redirect('quiz_core:question_edit', question_id=duplicate.id)


@login_required
@require_http_methods(["POST"])
def question_delete(request, question_id):
    """Soft delete a question (mark as inactive)."""
    question = get_object_or_404(Question, id=question_id)
    
    # Check permissions
    
    # Instead of hard delete, we could add is_active field
    # For now, create a version and then delete
    create_question_version(
        question, request.user,
        change_reason='Question deleted',
        change_type='deleted'
    )
    
    # Log access
    log_question_access(question, request.user, 'delete', request)
    
    question.delete()
    
    messages.success(request, 'Question deleted successfully!')
    return redirect('quiz_core:question_list')


@login_required
def question_preview(request, question_id):
    """Preview a question as students would see it."""
    question = get_object_or_404(
        Question.objects.prefetch_related('choices'),
        id=question_id
    )
    
    # Get the appropriate form for this question type
    form = get_form_for_question(question)
    
    context = {
        'question': question,
        'form': form,
        'preview_mode': True,
    }
    
    return render(request, 'quiz_core/question_preview.html', context)


@login_required
def question_feedback(request, question_id):
    """Submit feedback for a question."""
    question = get_object_or_404(Question, id=question_id)
    
    if request.method == 'POST':
        form = QuestionFeedbackForm(request.POST)
        if form.is_valid():
            feedback = form.save(commit=False)
            feedback.question = question
            feedback.user = request.user
            feedback.save()
            
            messages.success(request, 'Thank you for your feedback!')
            return redirect('quiz_core:question_detail', question_id=question.id)
    else:
        form = QuestionFeedbackForm()
    
    context = {
        'form': form,
        'question': question,
    }
    
    return render(request, 'quiz_core/question_feedback.html', context)


# AJAX Views

@login_required
def question_quick_stats(request, question_id):
    """Return quick stats for a question (AJAX)."""
    question = get_object_or_404(Question, id=question_id)
    
    try:
        analytics = question.analytics
        data = {
            'times_used': analytics.times_used,
            'times_answered': analytics.times_answered,
            'success_rate': round(analytics.success_rate, 1),
            'difficulty_score': round(analytics.difficulty_score, 2),
            'quality_score': round(analytics.quality_score, 2),
        }
    except:
        data = {
            'times_used': 0,
            'times_answered': 0,
            'success_rate': 0,
            'difficulty_score': 0.5,
            'quality_score': 0.5,
        }
    
    return JsonResponse(data)


@login_required
@require_http_methods(["POST"])
def calculate_analytics_ajax(request, question_id):
    """Recalculate analytics for a question (AJAX)."""
    question = get_object_or_404(Question, id=question_id)
    
    try:
        analytics = calculate_question_analytics(question)
        return JsonResponse({
            'success': True,
            'analytics': {
                'difficulty_score': round(analytics.difficulty_score, 2),
                'quality_score': round(analytics.quality_score, 2),
                'success_rate': round(analytics.success_rate, 1),
            }
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=400)
