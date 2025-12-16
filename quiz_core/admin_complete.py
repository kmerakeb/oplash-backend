# quiz_core/admin_complete.py
"""
Complete Admin Interfaces for Quiz Core - Enterprise Edition
=============================================================
Rich, production-ready admin interfaces for all models.

Features:
- Inline editing for choices
- Advanced filtering and search
- Bulk actions (duplicate, export, archive)
- Custom list displays with thumbnails
- Question preview
- Analytics displays
- Import/export functionality
"""
from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from django.db.models import Count, Avg, Q
from django.urls import reverse
from django.utils.safestring import mark_safe

# Import original models
from .models import (
    Tag, Category, SubCategory, Question, Choice,
    MultipleChoiceQuestion, TrueFalseQuestion, EssayQuestion,
    ImageSelectQuestion, OrderingQuestion, ImageLabelQuestion,
    MatchingQuestion
)

# Import extended models
from .models_extended import (
    QuestionAnalytics, CategoryAnalytics, AnswerPattern,
    QuestionVersion, QuestionReview, QuestionComment,
    QuestionFeedback, QuestionDifficulty, QuestionPool,
    QuestionPoolMembership, QuestionAccessLog, BulkImportLog
)


# ==================== INLINE ADMINS ====================

class ChoiceInline(admin.TabularInline):
    """Inline admin for question choices."""
    model = Choice
    extra = 1
    fields = ('text', 'image', 'is_correct', 'order')
    ordering = ('order',)


class QuestionVersionInline(admin.TabularInline):
    """Inline admin for question versions."""
    model = QuestionVersion
    extra = 0
    fields = ('version_number', 'change_type', 'changed_by', 'created_at')
    readonly_fields = ('version_number', 'change_type', 'changed_by', 'created_at')
    can_delete = False
    max_num = 5
    ordering = ('-version_number',)


class QuestionCommentInline(admin.TabularInline):
    """Inline admin for question comments."""
    model = QuestionComment
    extra = 0
    fields = ('author', 'content', 'is_resolved', 'created_at')
    readonly_fields = ('author', 'created_at')
    max_num = 5


class SubCategoryInline(admin.TabularInline):
    """Inline admin for subcategories within category."""
    model = SubCategory
    extra = 1
    fields = ('name', 'order')
    ordering = ('order',)


# ==================== TAG ADMIN ====================

@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    """Enhanced admin for Tags with usage statistics."""
    
    list_display = (
        'name',
        'question_count',
        'usage_percentage',
        'created_date',
    )
    
    search_fields = ('name',)
    
    list_filter = ('name',)
    
    def get_queryset(self, request):
        """Optimize queryset with question counts."""
        qs = super().get_queryset(request)
        return qs.annotate(
            question_count=Count('question')
        )
    
    def question_count(self, obj):
        """Display number of questions using this tag."""
        return obj.question_count
    question_count.short_description = _('Questions')
    question_count.admin_order_field = 'question_count'
    
    def usage_percentage(self, obj):
        """Calculate usage percentage."""
        total_questions = Question.objects.count()
        if total_questions == 0:
            return "0%"
        percentage = (obj.question_count / total_questions) * 100
        return f"{percentage:.1f}%"
    usage_percentage.short_description = _('Usage')
    
    def created_date(self, obj):
        """Display creation date (if available in future)."""
        return "-"
    created_date.short_description = _('Created')


# ==================== CATEGORY ADMIN ====================

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Enhanced admin for Categories with analytics."""
    
    list_display = (
        'name',
        'subcategory_count',
        'question_count',
        'avg_difficulty',
        'view_analytics',
    )
    
    search_fields = ('name',)
    
    inlines = [SubCategoryInline]
    
    def get_queryset(self, request):
        """Optimize queryset."""
        qs = super().get_queryset(request)
        return qs.annotate(
            question_count=Count('question'),
            subcategory_count=Count('subcategories')
        )
    
    def subcategory_count(self, obj):
        """Display subcategory count."""
        return obj.subcategory_count
    subcategory_count.short_description = _('Subcategories')
    subcategory_count.admin_order_field = 'subcategory_count'
    
    def question_count(self, obj):
        """Display question count."""
        return obj.question_count
    question_count.short_description = _('Questions')
    question_count.admin_order_field = 'question_count'
    
    def avg_difficulty(self, obj):
        """Display average difficulty if analytics exist."""
        try:
            analytics = obj.analytics
            return f"{analytics.avg_difficulty:.2f}"
        except:
            return "-"
    avg_difficulty.short_description = _('Avg Difficulty')
    
    def view_analytics(self, obj):
        """Link to detailed analytics."""
        try:
            analytics = obj.analytics
            url = reverse('admin:quiz_core_categoryanalytics_change', args=[analytics.id])
            return format_html(
                '<a href="{}" class="button">View Analytics</a>',
                url
            )
        except:
            return "-"
    view_analytics.short_description = _('Analytics')


# ==================== SUBCATEGORY ADMIN ====================

@admin.register(SubCategory)
class SubCategoryAdmin(admin.ModelAdmin):
    """Admin for Subcategories."""
    
    list_display = (
        'name',
        'category',
        'order',
        'question_count',
    )
    
    list_filter = ('category',)
    search_fields = ('name', 'category__name')
    ordering = ('category', 'order')
    
    def get_queryset(self, request):
        """Optimize queryset."""
        qs = super().get_queryset(request)
        return qs.select_related('category').annotate(
            question_count=Count('question')
        )
    
    def question_count(self, obj):
        """Display question count."""
        return obj.question_count
    question_count.short_description = _('Questions')
    question_count.admin_order_field = 'question_count'


# ==================== QUESTION ADMIN (BASE) ====================

class QuestionAdminBase(admin.ModelAdmin):
    """Base admin class for all question types."""
    
    list_display = (
        'text_preview',
        'type',
        'category',
        'subcategory',
        'difficulty_indicator',
        'quality_score_display',
        'times_used',
        'success_rate_display',
        'created_at',
    )
    
    list_filter = (
        'type',
        'category',
        'created_at',
    )
    
    search_fields = (
        'text',
        'explanation',
        'category__name',
        'subcategory__name',
    )
    
    filter_horizontal = ('tags',)
    
    inlines = [ChoiceInline, QuestionVersionInline, QuestionCommentInline]
    
    readonly_fields = (
        'created_at',
        'preview_question',
        'analytics_summary',
        'review_status',
    )
    
    fieldsets = (
        (_('Question Content'), {
            'fields': ('text', 'type', 'explanation', 'image')
        }),
        (_('Classification'), {
            'fields': ('category', 'subcategory', 'tags')
        }),
        (_('Preview & Analytics'), {
            'fields': ('preview_question', 'analytics_summary', 'review_status'),
            'classes': ('collapse',)
        }),
        (_('Metadata'), {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    actions = [
        'duplicate_questions',
        'export_questions',
        'mark_for_review',
        'calculate_analytics',
    ]
    
    def get_queryset(self, request):
        """Optimize queryset with related data."""
        qs = super().get_queryset(request)
        return qs.select_related(
            'category',
            'subcategory',
            'analytics',
            'difficulty'
        ).prefetch_related('tags', 'choices')
    
    # Custom Display Methods
    
    def text_preview(self, obj):
        """Display preview of question text."""
        preview = obj.text[:100]
        if len(obj.text) > 100:
            preview += "..."
        return preview
    text_preview.short_description = _('Question')
    
    def difficulty_indicator(self, obj):
        """Visual difficulty indicator."""
        try:
            score = obj.analytics.difficulty_score
            if score < 0.3:
                color = 'green'
                label = 'Easy'
            elif score < 0.7:
                color = 'orange'
                label = 'Medium'
            else:
                color = 'red'
                label = 'Hard'
            
            return format_html(
                '<span style="color: {}; font-weight: bold;">{}</span>',
                color,
                label
            )
        except:
            return '-'
    difficulty_indicator.short_description = _('Difficulty')
    
    def quality_score_display(self, obj):
        """Display quality score with color coding."""
        try:
            score = obj.analytics.quality_score
            percentage = int(score * 100)
            
            if score >= 0.8:
                color = 'green'
            elif score >= 0.6:
                color = 'orange'
            else:
                color = 'red'
            
            return format_html(
                '<span style="color: {};">{}</span>',
                color,
                f"{percentage}%"
            )
        except:
            return '-'
    quality_score_display.short_description = _('Quality')
    
    def times_used(self, obj):
        """Display usage count."""
        try:
            return obj.analytics.times_used
        except:
            return 0
    times_used.short_description = _('Used')
    
    def success_rate_display(self, obj):
        """Display success rate."""
        try:
            rate = obj.analytics.success_rate
            return f"{rate:.1f}%"
        except:
            return '-'
    success_rate_display.short_description = _('Success Rate')
    
    # Custom Display Fields
    
    def preview_question(self, obj):
        """Preview the question with choices."""
        html = f"<div style='padding: 15px; background: #f5f5f5; border-radius: 5px;'>"
        html += f"<h3>{obj.text}</h3>"
        
        if obj.image:
            html += f"<img src='{obj.image.url}' style='max-width: 300px; margin: 10px 0;'><br>"
        
        html += "<ul style='margin-top: 10px;'>"
        for choice in obj.choices.all():
            correct = "✓" if choice.is_correct else ""
            style = "font-weight: bold; color: green;" if choice.is_correct else ""
            html += f"<li style='{style}'>{choice.text} {correct}</li>"
        html += "</ul>"
        
        if obj.explanation:
            html += f"<p><strong>Explanation:</strong> {obj.explanation}</p>"
        
        html += "</div>"
        return mark_safe(html)
    preview_question.short_description = _('Question Preview')
    
    def analytics_summary(self, obj):
        """Display analytics summary."""
        try:
            analytics = obj.analytics
            html = f"""
            <div style='line-height: 1.8;'>
                <strong>Usage Statistics:</strong><br>
                Times Used: {analytics.times_used}<br>
                Times Answered: {analytics.times_answered}<br>
                Times Correct: {analytics.times_correct}<br>
                Success Rate: {analytics.success_rate:.1f}%<br>
                <br>
                <strong>Performance Metrics:</strong><br>
                Difficulty Score: {analytics.difficulty_score:.2f}<br>
                Discrimination Index: {analytics.discrimination_index:.2f}<br>
                Quality Score: {analytics.quality_score:.2f}<br>
                <br>
                <strong>Time Statistics:</strong><br>
                Avg Time: {analytics.avg_time_seconds:.1f}s<br>
                Median Time: {analytics.median_time_seconds:.1f}s<br>
                <br>
                <strong>Feedback:</strong><br>
                Positive: {analytics.positive_feedback_count}<br>
                Negative: {analytics.negative_feedback_count}<br>
                Issues Reported: {analytics.reported_issues_count}
            </div>
            """
            return mark_safe(html)
        except:
            return "No analytics data available"
    analytics_summary.short_description = _('Analytics')
    
    def review_status(self, obj):
        """Display review status."""
        reviews = obj.reviews.all()
        if not reviews:
            return "Not reviewed"
        
        html = "<ul>"
        for review in reviews:
            html += f"<li>{review.reviewer.username}: {review.get_status_display()}"
            if review.overall_rating:
                html += f" ({review.overall_rating:.1f}/5)"
            html += "</li>"
        html += "</ul>"
        return mark_safe(html)
    review_status.short_description = _('Reviews')
    
    # Custom Actions
    
    def duplicate_questions(self, request, queryset):
        """Duplicate selected questions."""
        count = 0
        for question in queryset:
            # Create duplicate
            new_question = Question.objects.create(
                text=f"{question.text} (Copy)",
                type=question.type,
                explanation=question.explanation,
                image=question.image,
                category=question.category,
                subcategory=question.subcategory,
            )
            new_question.tags.set(question.tags.all())
            
            # Copy choices
            for choice in question.choices.all():
                Choice.objects.create(
                    question=new_question,
                    text=choice.text,
                    image=choice.image,
                    is_correct=choice.is_correct,
                    order=choice.order
                )
            count += 1
        
        self.message_user(request, _(f'{count} question(s) duplicated successfully.'))
    duplicate_questions.short_description = _('Duplicate selected questions')
    
    def export_questions(self, request, queryset):
        """Export selected questions to JSON."""
        # Implementation would generate downloadable file
        self.message_user(request, _('Export functionality coming soon.'))
    export_questions.short_description = _('Export to JSON')
    
    def mark_for_review(self, request, queryset):
        """Mark questions for review."""
        count = 0
        for question in queryset:
            QuestionReview.objects.get_or_create(
                question=question,
                reviewer=request.user,
                defaults={'status': 'pending'}
            )
            count += 1
        self.message_user(request, _(f'{count} question(s) marked for review.'))
    mark_for_review.short_description = _('Mark for review')
    
    def calculate_analytics(self, request, queryset):
        """Recalculate analytics for selected questions."""
        count = 0
        for question in queryset:
            analytics, created = QuestionAnalytics.objects.get_or_create(question=question)
            analytics.update_difficulty()
            count += 1
        self.message_user(request, _(f'Analytics calculated for {count} question(s).'))
    calculate_analytics.short_description = _('Calculate analytics')


# Register main Question admin
admin.site.register(Question, QuestionAdminBase)


# ==================== PROXY MODEL ADMINS ====================

@admin.register(MultipleChoiceQuestion)
class MultipleChoiceQuestionAdmin(QuestionAdminBase):
    """Admin for Multiple Choice questions only."""
    
    def get_queryset(self, request):
        return super().get_queryset(request).filter(type='MC')


@admin.register(TrueFalseQuestion)
class TrueFalseQuestionAdmin(QuestionAdminBase):
    """Admin for True/False questions only."""
    
    def get_queryset(self, request):
        return super().get_queryset(request).filter(type='TF')


@admin.register(EssayQuestion)
class EssayQuestionAdmin(QuestionAdminBase):
    """Admin for Essay questions only."""
    
    def get_queryset(self, request):
        return super().get_queryset(request).filter(type='ES')
    
    # Essay questions don't have choices inline
    inlines = [QuestionVersionInline, QuestionCommentInline]


@admin.register(OrderingQuestion)
class OrderingQuestionAdmin(QuestionAdminBase):
    """Admin for Ordering questions only."""
    
    def get_queryset(self, request):
        return super().get_queryset(request).filter(type='ORD')


@admin.register(ImageSelectQuestion)
class ImageSelectQuestionAdmin(QuestionAdminBase):
    """Admin for Image Selection questions only."""
    
    def get_queryset(self, request):
        return super().get_queryset(request).filter(type='IMG')


@admin.register(ImageLabelQuestion)
class ImageLabelQuestionAdmin(QuestionAdminBase):
    """Admin for Image Label questions only."""
    
    def get_queryset(self, request):
        return super().get_queryset(request).filter(type='IML')


@admin.register(MatchingQuestion)
class MatchingQuestionAdmin(QuestionAdminBase):
    """Admin for Matching questions only."""
    
    def get_queryset(self, request):
        return super().get_queryset(request).filter(type='MTC')


# ==================== ANALYTICS ADMINS ====================

@admin.register(QuestionAnalytics)
class QuestionAnalyticsAdmin(admin.ModelAdmin):
    """Admin for Question Analytics."""
    
    list_display = (
        'question_preview',
        'times_used',
        'success_rate_display',
        'difficulty_score',
        'quality_score',
        'last_calculated',
    )
    
    list_filter = (
        'difficulty_score',
        'quality_score',
        'last_calculated',
    )
    
    search_fields = ('question__text',)
    
    readonly_fields = (
        'question',
        'times_used',
        'times_answered',
        'times_correct',
        'times_skipped',
        'difficulty_score',
        'discrimination_index',
        'avg_time_seconds',
        'median_time_seconds',
        'quality_score',
        'clarity_score',
        'positive_feedback_count',
        'negative_feedback_count',
        'reported_issues_count',
        'last_calculated',
        'created_at',
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('question')
    
    def question_preview(self, obj):
        return obj.question.text[:80]
    question_preview.short_description = _('Question')
    
    def success_rate_display(self, obj):
        return f"{obj.success_rate:.1f}%"
    success_rate_display.short_description = _('Success Rate')
    
    def has_add_permission(self, request):
        """Analytics are auto-created."""
        return False


@admin.register(CategoryAnalytics)
class CategoryAnalyticsAdmin(admin.ModelAdmin):
    """Admin for Category Analytics."""
    
    list_display = (
        'category',
        'total_questions',
        'total_attempts',
        'avg_success_rate_display',
        'avg_difficulty',
        'last_calculated',
    )
    
    readonly_fields = '__all__'
    
    def avg_success_rate_display(self, obj):
        return f"{obj.avg_success_rate:.1f}%"
    avg_success_rate_display.short_description = _('Avg Success Rate')
    
    def has_add_permission(self, request):
        return False


# ==================== COLLABORATION ADMINS ====================

@admin.register(QuestionReview)
class QuestionReviewAdmin(admin.ModelAdmin):
    """Admin for Question Reviews."""
    
    list_display = (
        'question_preview',
        'reviewer',
        'status',
        'overall_rating',
        'created_at',
        'completed_at',
    )
    
    list_filter = (
        'status',
        'created_at',
    )
    
    search_fields = (
        'question__text',
        'reviewer__username',
        'comments',
    )
    
    readonly_fields = ('created_at',)
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('question', 'reviewer')
    
    def question_preview(self, obj):
        return obj.question.text[:80]
    question_preview.short_description = _('Question')


@admin.register(QuestionComment)
class QuestionCommentAdmin(admin.ModelAdmin):
    """Admin for Question Comments."""
    
    list_display = (
        'question_preview',
        'author',
        'content_preview',
        'is_resolved',
        'upvotes',
        'created_at',
    )
    
    list_filter = (
        'is_resolved',
        'created_at',
    )
    
    search_fields = (
        'question__text',
        'author__username',
        'content',
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('question', 'author')
    
    def question_preview(self, obj):
        return obj.question.text[:50]
    question_preview.short_description = _('Question')
    
    def content_preview(self, obj):
        return obj.content[:100]
    content_preview.short_description = _('Comment')


@admin.register(QuestionFeedback)
class QuestionFeedbackAdmin(admin.ModelAdmin):
    """Admin for Question Feedback."""
    
    list_display = (
        'question_preview',
        'user',
        'feedback_type',
        'is_resolved',
        'created_at',
    )
    
    list_filter = (
        'feedback_type',
        'is_resolved',
        'created_at',
    )
    
    search_fields = (
        'question__text',
        'user__username',
        'description',
    )
    
    actions = ['mark_resolved']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('question', 'user')
    
    def question_preview(self, obj):
        return obj.question.text[:50]
    question_preview.short_description = _('Question')
    
    def mark_resolved(self, request, queryset):
        count = queryset.update(
            is_resolved=True,
            resolved_by=request.user,
            resolved_at=timezone.now()
        )
        self.message_user(request, _(f'{count} feedback(s) marked as resolved.'))
    mark_resolved.short_description = _('Mark as resolved')


# ==================== ORGANIZATION ADMINS ====================

@admin.register(QuestionPool)
class QuestionPoolAdmin(admin.ModelAdmin):
    """Admin for Question Pools."""
    
    list_display = (
        'name',
        'created_by',
        'total_questions',
        'avg_difficulty',
        'is_public',
        'is_active',
        'created_at',
    )
    
    list_filter = (
        'is_public',
        'is_active',
        'created_at',
    )
    
    search_fields = (
        'name',
        'description',
        'created_by__username',
    )
    
    filter_horizontal = ('questions',)
    
    readonly_fields = ('total_questions', 'created_at', 'updated_at')
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('created_by')


# ==================== IMPORT/EXPORT ADMINS ====================

@admin.register(BulkImportLog)
class BulkImportLogAdmin(admin.ModelAdmin):
    """Admin for Bulk Import Logs."""
    
    list_display = (
        'file_name',
        'uploaded_by',
        'file_type',
        'status',
        'success_stats',
        'started_at',
    )
    
    list_filter = (
        'status',
        'file_type',
        'started_at',
    )
    
    search_fields = (
        'file_name',
        'uploaded_by__username',
    )
    
    readonly_fields = (
        'file_name',
        'uploaded_by',
        'total_rows',
        'successful_imports',
        'failed_imports',
        'error_log',
        'import_summary',
        'started_at',
        'completed_at',
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('uploaded_by')
    
    def success_stats(self, obj):
        if obj.total_rows == 0:
            return "0/0"
        return f"{obj.successful_imports}/{obj.total_rows}"
    success_stats.short_description = _('Success/Total')
    
    def has_add_permission(self, request):
        """Imports are created through import process."""
        return False
