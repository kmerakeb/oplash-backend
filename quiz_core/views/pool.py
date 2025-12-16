# quiz_core/views/pool.py
"""
Question Pool Management Views
===============================
Create and manage curated question pools.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods

from ..models import Question
from ..models_extended import QuestionPool, QuestionPoolMembership
from ..forms_extended import QuestionPoolForm, AddQuestionsToPoolForm


@login_required
def pool_list(request):
    """List all question pools."""
    pools = QuestionPool.objects.annotate(
        question_count=Count('questions')
    ).order_by('-created_at')
    
    # Filter by user's pools or public pools
    if not request.user.is_staff:
        pools = pools.filter(
            Q(created_by=request.user) | Q(is_public=True)
        )
    
    paginator = Paginator(pools, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
    }
    
    return render(request, 'quiz_core/pool_list.html', context)


@login_required
def pool_detail(request, pool_id):
    """View a question pool with its questions."""
    pool = get_object_or_404(QuestionPool, id=pool_id)
    
    # Check permissions
    if not pool.is_public and pool.created_by != request.user and not request.user.is_staff:
        messages.error(request, 'You do not have permission to view this pool.')
        return redirect('quiz_core:pool_list')
    
    # Get questions in pool
    memberships = QuestionPoolMembership.objects.filter(
        pool=pool
    ).select_related('question', 'question__category').order_by('order')
    
    paginator = Paginator(memberships, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'pool': pool,
        'page_obj': page_obj,
    }
    
    return render(request, 'quiz_core/pool_detail.html', context)


@login_required
def pool_create(request):
    """Create a new question pool."""
    if request.method == 'POST':
        form = QuestionPoolForm(request.POST)
        if form.is_valid():
            pool = form.save(commit=False)
            pool.created_by = request.user
            pool.save()
            
            messages.success(request, 'Question pool created successfully!')
            return redirect('quiz_core:pool_detail', pool_id=pool.id)
    else:
        form = QuestionPoolForm()
    
    context = {
        'form': form,
    }
    
    return render(request, 'quiz_core/pool_form.html', context)


@login_required
def pool_edit(request, pool_id):
    """Edit a question pool."""
    pool = get_object_or_404(QuestionPool, id=pool_id)
    
    # Check permissions
    if pool.created_by != request.user and not request.user.is_staff:
        messages.error(request, 'You do not have permission to edit this pool.')
        return redirect('quiz_core:pool_detail', pool_id=pool.id)
    
    if request.method == 'POST':
        form = QuestionPoolForm(request.POST, instance=pool)
        if form.is_valid():
            form.save()
            messages.success(request, 'Pool updated successfully!')
            return redirect('quiz_core:pool_detail', pool_id=pool.id)
    else:
        form = QuestionPoolForm(instance=pool)
    
    context = {
        'form': form,
        'pool': pool,
    }
    
    return render(request, 'quiz_core/pool_form.html', context)


@login_required
def pool_add_questions(request, pool_id):
    """Add questions to a pool."""
    pool = get_object_or_404(QuestionPool, id=pool_id)
    
    # Check permissions
    if pool.created_by != request.user and not request.user.is_staff:
        messages.error(request, 'You do not have permission to modify this pool.')
        return redirect('quiz_core:pool_detail', pool_id=pool.id)
    
    if request.method == 'POST':
        form = AddQuestionsToPoolForm(request.POST, pool=pool)
        if form.is_valid():
            questions = form.cleaned_data['questions']
            
            # Get current max order
            max_order = QuestionPoolMembership.objects.filter(
                pool=pool
            ).aggregate(models.Max('order'))['order__max'] or 0
            
            # Add questions
            for question in questions:
                max_order += 1
                QuestionPoolMembership.objects.create(
                    pool=pool,
                    question=question,
                    order=max_order,
                    added_by=request.user
                )
            
            # Update pool statistics
            pool.total_questions = pool.questions.count()
            pool.save()
            
            messages.success(request, f'{len(questions)} question(s) added to pool!')
            return redirect('quiz_core:pool_detail', pool_id=pool.id)
    else:
        form = AddQuestionsToPoolForm(pool=pool)
    
    context = {
        'form': form,
        'pool': pool,
    }
    
    return render(request, 'quiz_core/pool_add_questions.html', context)


@login_required
@require_http_methods(["POST"])
def pool_remove_question(request, pool_id, question_id):
    """Remove a question from a pool."""
    pool = get_object_or_404(QuestionPool, id=pool_id)
    question = get_object_or_404(Question, id=question_id)
    
    # Check permissions
    if pool.created_by != request.user and not request.user.is_staff:
        return JsonResponse({'success': False, 'error': 'Permission denied'}, status=403)
    
    # Remove membership
    QuestionPoolMembership.objects.filter(
        pool=pool,
        question=question
    ).delete()
    
    # Update pool statistics
    pool.total_questions = pool.questions.count()
    pool.save()
    
    if request.is_ajax():
        return JsonResponse({'success': True})
    
    messages.success(request, 'Question removed from pool.')
    return redirect('quiz_core:pool_detail', pool_id=pool.id)


@login_required
@require_http_methods(["POST"])
def pool_reorder(request, pool_id):
    """Reorder questions in a pool."""
    pool = get_object_or_404(QuestionPool, id=pool_id)
    
    # Check permissions
    if pool.created_by != request.user and not request.user.is_staff:
        return JsonResponse({'success': False, 'error': 'Permission denied'}, status=403)
    
    # Get new order from POST data
    order_data = request.POST.getlist('question_ids[]')
    
    # Update order
    for index, question_id in enumerate(order_data):
        QuestionPoolMembership.objects.filter(
            pool=pool,
            question_id=question_id
        ).update(order=index)
    
    return JsonResponse({'success': True})


@login_required
@require_http_methods(["POST"])
def pool_delete(request, pool_id):
    """Delete a question pool."""
    pool = get_object_or_404(QuestionPool, id=pool_id)
    
    # Check permissions
    if pool.created_by != request.user and not request.user.is_staff:
        messages.error(request, 'You do not have permission to delete this pool.')
        return redirect('quiz_core:pool_detail', pool_id=pool.id)
    
    pool.delete()
    
    messages.success(request, 'Pool deleted successfully!')
    return redirect('quiz_core:pool_list')


# Import/Export Views

@login_required
def import_questions(request):
    """Import questions from file."""
    from ..forms_extended import BulkImportForm
    from ..models_extended import BulkImportLog
    
    if request.method == 'POST':
        form = BulkImportForm(request.POST, request.FILES)
        if form.is_valid():
            import_log = form.save(commit=False)
            import_log.uploaded_by = request.user
            import_log.file_name = import_log.file_path.name
            import_log.save()
            
            # Process import asynchronously (would use Celery in production)
            # For now, just mark as pending
            messages.success(
                request,
                'File uploaded successfully! Import will be processed shortly.'
            )
            return redirect('quiz_core:import_status', import_id=import_log.id)
    else:
        form = BulkImportForm()
    
    # Get recent imports
    recent_imports = BulkImportLog.objects.filter(
        uploaded_by=request.user
    ).order_by('-started_at')[:10]
    
    context = {
        'form': form,
        'recent_imports': recent_imports,
    }
    
    return render(request, 'quiz_core/import_questions.html', context)


@login_required
def import_status(request, import_id):
    """View status of an import."""
    import_log = get_object_or_404(BulkImportLog, id=import_id)
    
    # Check permissions
    if import_log.uploaded_by != request.user and not request.user.is_staff:
        messages.error(request, 'You do not have permission to view this import.')
        return redirect('quiz_core:import_questions')
    
    context = {
        'import_log': import_log,
    }
    
    return render(request, 'quiz_core/import_status.html', context)


@login_required
def export_questions(request):
    """Export questions in various formats."""
    from ..forms_extended import ExportQuestionsForm
    import json
    from django.http import HttpResponse
    
    if request.method == 'POST':
        form = ExportQuestionsForm(request.POST)
        if form.is_valid():
            # Get selected questions (from session or POST)
            question_ids = request.session.get('export_question_ids', [])
            questions = Question.objects.filter(id__in=question_ids).prefetch_related('choices', 'tags')
            
            export_format = form.cleaned_data['format']
            include_choices = form.cleaned_data['include_choices']
            include_explanations = form.cleaned_data['include_explanations']
            include_analytics = form.cleaned_data['include_analytics']
            
            if export_format == 'json':
                # Export as JSON
                data = []
                for q in questions:
                    question_data = {
                        'id': str(q.id),
                        'text': q.text,
                        'type': q.type,
                        'category': q.category.name if q.category else None,
                    }
                    
                    if include_explanations:
                        question_data['explanation'] = q.explanation
                    
                    if include_choices:
                        question_data['choices'] = [
                            {
                                'text': c.text,
                                'is_correct': c.is_correct,
                                'order': c.order
                            }
                            for c in q.choices.all()
                        ]
                    
                    if include_analytics and hasattr(q, 'analytics'):
                        question_data['analytics'] = {
                            'difficulty': q.analytics.difficulty_score,
                            'quality': q.analytics.quality_score,
                            'times_used': q.analytics.times_used,
                        }
                    
                    data.append(question_data)
                
                response = HttpResponse(
                    json.dumps(data, indent=2),
                    content_type='application/json'
                )
                response['Content-Disposition'] = 'attachment; filename="questions_export.json"'
                return response
            
            # Add other export formats (CSV, XLSX, PDF, DOCX) as needed
            
            messages.info(request, f'{export_format.upper()} export coming soon!')
            return redirect('quiz_core:question_list')
    else:
        form = ExportQuestionsForm()
    
    context = {
        'form': form,
    }
    
    return render(request, 'quiz_core/export_questions.html', context)


@login_required
@require_http_methods(["POST"])
def select_questions_for_export(request):
    """Store selected questions in session for export."""
    question_ids = request.POST.getlist('question_ids[]')
    request.session['export_question_ids'] = question_ids
    
    return JsonResponse({
        'success': True,
        'count': len(question_ids)
    })
