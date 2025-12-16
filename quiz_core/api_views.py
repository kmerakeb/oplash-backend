# quiz_core/api_views_complete.py - PART 1
"""
Complete Quiz Core API Views - Questions CRUD & Analytics
Enterprise-level views with comprehensive features
"""

from rest_framework import viewsets, views, status, filters, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django_filters.rest_framework import DjangoFilterBackend

from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile

from quiz_core.models import (
    Tag, Category, SubCategory, Question, Choice,
    ForumCategory, Thread, Post, Notification, ThreadSubscription, PostEditHistory
)

from quiz_core.models import (
    QuestionAnalytics, CategoryAnalytics, AnswerPattern,
    QuestionVersion, QuestionCollaboration, QuestionReview,
    ReviewComment, QuestionFeedback, QuestionDifficulty,
    QuestionPool, QuestionPoolMembership, QuestionAccessLog,
    BulkImportLog
)


from rest_framework.pagination import PageNumberPagination

from django.db.models import Q, Count, Avg, Sum, F, Max


from django.core.cache import cache


from quiz_core.serializers import (
    QuestionAccessLogSerializer,
    QuestionAnalyticsSerializer, QuestionCollaborationSerializer
)


from django.http import HttpResponse


from quiz_core.serializers import (
    QuestionPoolSerializer, QuestionPoolDetailSerializer,
    QuestionPoolMembershipSerializer, AddQuestionsToPoolSerializer,
    ReorderPoolQuestionsSerializer, BulkImportLogSerializer,
    BulkImportCreateSerializer, ExportQuestionsSerializer,
    QuestionReviewSerializer, ReviewCommentSerializer,
    QuestionFeedbackSerializer, QuestionDetailSerializer,
    PerformanceTrendSerializer, QualityReportSerializer,
    DifficultyReportSerializer
)


from quiz_core.serializers import (
    ForumCategorySerializer, ThreadListSerializer,
    ThreadDetailSerializer, ThreadCreateSerializer,
    PostSerializer, PostCreateSerializer,
    ThreadSubscriptionSerializer, PostEditHistorySerializer,
    NotificationSerializer, NotificationListSerializer,
    MarkNotificationsReadSerializer
)


import logging
import json
import csv
import io
from datetime import timedelta


from quiz_core.serializers import (
    TagSerializer, CategorySerializer, SubCategorySerializer,
    QuestionListSerializer,
    QuestionCreateSerializer, QuestionUpdateSerializer,
    ChoiceSerializer, ChoiceWithAnswerSerializer,
    QuestionAnalyticsSerializer, CategoryAnalyticsSerializer,
    AnswerPatternSerializer, QuestionVersionSerializer, QuestionDifficultySerializer,
    QuestionStatsSerializer, AnalyticsSummarySerializer,
)


logger = logging.getLogger(__name__)
User = get_user_model()


# ==================== UTILITY FUNCTIONS ====================

def success_response(data=None, message="Success", status_code=status.HTTP_200_OK):
    """Standard success response format."""
    response_data = {
        'success': True,
        'message': message
    }
    if data is not None:
        response_data['data'] = data
    
    return Response(response_data, status=status_code)


def error_response(message="Error occurred", errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    """Standard error response format."""
    response_data = {
        'success': False,
        'message': message
    }
    if errors:
        response_data['errors'] = errors
    
    return Response(response_data, status=status_code)


def log_question_access(question, user, action, request):
    """Log question access for audit trail."""
    QuestionAccessLog.objects.create(
        question=question,
        user=user,
        action=action,
        ip_address=request.META.get('REMOTE_ADDR', ''),
        user_agent=request.META.get('HTTP_USER_AGENT', ''),
        details={}
    )

# ==================== TAGS & CATEGORIES ====================

class TagViewSet(viewsets.ModelViewSet):
    """
    ViewSet for tag management.
    
    Provides CRUD operations for question tags.
    """
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name']
    ordering = ['name']

class CategoryViewSet(viewsets.ModelViewSet):
    """
    ViewSet for category management with analytics.
    
    Provides CRUD operations and analytics for categories.
    """
    queryset = Category.objects.prefetch_related('subcategories')
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name']
    ordering = ['name']
    
    @action(detail=True, methods=['get'])
    def analytics(self, request, pk=None):
        """Get category analytics."""
        category = self.get_object()
        
        # Get or create analytics
        analytics, created = CategoryAnalytics.objects.get_or_create(
            category=category
        )
        
        # Update statistics if needed
        if created or (timezone.now() - analytics.last_calculated).days > 1:
            self._update_category_analytics(analytics)
        
        serializer = CategoryAnalyticsSerializer(analytics)
        return success_response(serializer.data)
    
    def _update_category_analytics(self, analytics):
        """Update category analytics."""
        category = analytics.category
        questions = Question.objects.filter(category=category)
        
        analytics.total_questions = questions.count()
        
        # Calculate average metrics
        question_analytics = QuestionAnalytics.objects.filter(
            question__category=category
        )
        
        if question_analytics.exists():
            analytics.avg_success_rate = question_analytics.aggregate(
                Avg('difficulty_score')
            )['difficulty_score__avg'] or 0
            
            analytics.avg_quality_score = question_analytics.aggregate(
                Avg('quality_score')
            )['quality_score__avg'] or 0
        
        analytics.save()

class SubCategoryViewSet(viewsets.ModelViewSet):
    """ViewSet for subcategory management."""
    queryset = SubCategory.objects.select_related('category')
    serializer_class = SubCategorySerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['category']
    search_fields = ['name']
    ordering = ['order', 'name']

# ==================== QUESTIONS CRUD ====================

class QuestionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for question management with full CRUD and analytics.
    
    Provides comprehensive question management including:
    - CRUD operations
    - Analytics tracking
    - Duplicate functionality
    - Preview
    - Feedback
    - Version history
    """
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['type', 'category', 'subcategory']
    search_fields = ['text', 'explanation']
    ordering_fields = ['created_at', 'text']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Get questions with optimized queries."""
        return Question.objects.select_related(
            'category', 'subcategory'
        ).prefetch_related(
            'tags', 'choices', 'analytics'
        )
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'list':
            return QuestionListSerializer
        elif self.action == 'create':
            return QuestionCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return QuestionUpdateSerializer
        return QuestionDetailSerializer
    
    def retrieve(self, request, *args, **kwargs):
        """Get question detail and log access."""
        instance = self.get_object()
        
        # Log access
        log_question_access(instance, request.user, 'view', request)
        
        # Update analytics
        try:
            analytics = instance.analytics
            analytics.times_used += 1
            analytics.save()
        except QuestionAnalytics.DoesNotExist:
            QuestionAnalytics.objects.create(question=instance, times_used=1)
        
        serializer = self.get_serializer(instance)
        return success_response(serializer.data)
    
    def create(self, request, *args, **kwargs):
        """Create question with choices."""
        serializer = self.get_serializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Question creation failed",
                errors=serializer.errors
            )
        
        question = serializer.save()
        
        # Log creation
        log_question_access(question, request.user, 'create', request)
        
        # Create initial version
        QuestionVersion.objects.create(
            question=question,
            version_number=1,
            question_data={
                'text': question.text,
                'type': question.type,
                'explanation': question.explanation
            },
            choices_data=[{
                'text': c.text,
                'is_correct': c.is_correct,
                'order': c.order
            } for c in question.choices.all()],
            changed_by=request.user,
            change_type='created'
        )
        
        detail_serializer = QuestionDetailSerializer(question, context={'request': request})
        
        return success_response(
            detail_serializer.data,
            "Question created successfully",
            status_code=status.HTTP_201_CREATED
        )
    
    def update(self, request, *args, **kwargs):
        """Update question and track version."""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        
        serializer = self.get_serializer(
            instance,
            data=request.data,
            partial=partial,
            context={'request': request}
        )
        
        if not serializer.is_valid():
            return error_response(
                "Question update failed",
                errors=serializer.errors
            )
        
        question = serializer.save()
        
        # Log update
        log_question_access(question, request.user, 'edit', request)
        
        detail_serializer = QuestionDetailSerializer(question, context={'request': request})
        
        return success_response(
            detail_serializer.data,
            "Question updated successfully"
        )
    
    def destroy(self, request, *args, **kwargs):
        """Delete question."""
        instance = self.get_object()
        
        # Log deletion
        log_question_access(instance, request.user, 'delete', request)
        
        instance.delete()
        
        return success_response(
            None,
            "Question deleted successfully",
            status_code=status.HTTP_204_NO_CONTENT
        )
    
    @action(detail=True, methods=['post'])
    def duplicate(self, request, pk=None):
        """
        POST /questions/<id>/duplicate/
        
        Duplicate a question with all choices.
        This replaces question_duplicate() template view.
        """
        original = self.get_object()
        
        # Create duplicate
        duplicate = Question.objects.create(
            text=f"[Copy] {original.text}",
            type=original.type,
            explanation=original.explanation,
            category=original.category,
            subcategory=original.subcategory
        )
        
        # Copy tags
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
        
        # Create analytics
        QuestionAnalytics.objects.create(question=duplicate)
        
        # Log duplication
        log_question_access(duplicate, request.user, 'duplicate', request)
        
        serializer = QuestionDetailSerializer(duplicate, context={'request': request})
        
        return success_response(
            serializer.data,
            "Question duplicated successfully",
            status_code=status.HTTP_201_CREATED
        )
    
    @action(detail=True, methods=['get'])
    def preview(self, request, pk=None):
        """
        GET /questions/<id>/preview/
        
        Get question preview (student view - no correct answers shown).
        This replaces question_preview() template view.
        """
        question = self.get_object()
        
        # Use regular serializer (hides correct answers)
        serializer = QuestionDetailSerializer(question, context={'request': request})
        
        return success_response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def feedback(self, request, pk=None):
        """
        POST /questions/<id>/feedback/
        
        Submit feedback for a question.
        This replaces question_feedback() template view.
        """
        question = self.get_object()
        
        feedback_type = request.data.get('feedback_type')
        feedback_text = request.data.get('feedback_text', '')
        
        if not feedback_type:
            return error_response("feedback_type is required")
        
        # Create feedback
        feedback = QuestionFeedback.objects.create(
            question=question,
            user=request.user,
            feedback_type=feedback_type,
            feedback_text=feedback_text
        )
        
        # Update analytics
        try:
            analytics = question.analytics
            if feedback_type in ['incorrect', 'confusing', 'error']:
                analytics.negative_feedback_count += 1
            else:
                analytics.positive_feedback_count += 1
            
            if feedback_type == 'error':
                analytics.reported_issues_count += 1
            
            analytics.save()
        except QuestionAnalytics.DoesNotExist:
            pass
        
        serializer = QuestionFeedbackSerializer(feedback)
        
        return success_response(
            serializer.data,
            "Feedback submitted successfully",
            status_code=status.HTTP_201_CREATED
        )
    
    @action(detail=True, methods=['get'])
    def stats(self, request, pk=None):
        """
        GET /questions/<id>/stats/
        
        Get quick statistics for a question.
        This replaces question_quick_stats() template view.
        """
        question = self.get_object()
        
        try:
            analytics = question.analytics
            
            stats = {
                'times_used': analytics.times_used,
                'times_answered': analytics.times_answered,
                'times_correct': analytics.times_correct,
                'times_skipped': analytics.times_skipped,
                'success_rate': analytics.success_rate,
                'skip_rate': analytics.skip_rate,
                'difficulty_score': analytics.difficulty_score,
                'quality_score': analytics.quality_score,
                'avg_time_seconds': analytics.avg_time_seconds,
                'feedback_positive': analytics.positive_feedback_count,
                'feedback_negative': analytics.negative_feedback_count,
                'reported_issues': analytics.reported_issues_count
            }
            
        except QuestionAnalytics.DoesNotExist:
            stats = {
                'times_used': 0,
                'times_answered': 0,
                'times_correct': 0,
                'times_skipped': 0,
                'success_rate': 0,
                'skip_rate': 0,
                'difficulty_score': 0.5,
                'quality_score': 0.5,
                'avg_time_seconds': 0,
                'feedback_positive': 0,
                'feedback_negative': 0,
                'reported_issues': 0
            }
        
        return success_response(stats)
    
    @action(detail=True, methods=['post'])
    def calculate_analytics(self, request, pk=None):
        """
        POST /questions/<id>/calculate-analytics/
        
        Recalculate analytics for a question.
        This replaces calculate_analytics_ajax() template view.
        """
        question = self.get_object()
        
        # Get or create analytics
        analytics, created = QuestionAnalytics.objects.get_or_create(
            question=question
        )
        
        # Recalculate difficulty
        analytics.update_difficulty()
        
        serializer = QuestionAnalyticsSerializer(analytics)
        
        return success_response(
            serializer.data,
            "Analytics recalculated successfully"
        )
    
    @action(detail=True, methods=['get'])
    def versions(self, request, pk=None):
        """
        GET /questions/<id>/versions/
        
        Get version history for a question.
        """
        question = self.get_object()
        versions = question.versions.all()
        
        serializer = QuestionVersionSerializer(versions, many=True)
        
        return success_response({
            'versions': serializer.data,
            'total_versions': versions.count()
        })
    
    @action(detail=True, methods=['post'], url_path='rollback/(?P<version_number>[0-9]+)')
    def rollback(self, request, pk=None, version_number=None):
        """
        POST /questions/<id>/rollback/<version_number>/
        
        Rollback question to a previous version.
        """
        question = self.get_object()
        
        try:
            version = question.versions.get(version_number=version_number)
        except QuestionVersion.DoesNotExist:
            return error_response("Version not found", status_code=status.HTTP_404_NOT_FOUND)
        
        # Restore question data
        question.text = version.question_data.get('text', question.text)
        question.type = version.question_data.get('type', question.type)
        question.explanation = version.question_data.get('explanation', question.explanation)
        question.save()
        
        # Delete current choices
        question.choices.all().delete()
        
        # Restore choices
        for choice_data in version.choices_data:
            Choice.objects.create(
                question=question,
                text=choice_data.get('text', ''),
                is_correct=choice_data.get('is_correct', False),
                order=choice_data.get('order', 0)
            )
        
        # Create new version for rollback
        QuestionVersion.objects.create(
            question=question,
            version_number=question.versions.count() + 1,
            question_data={
                'text': question.text,
                'type': question.type,
                'explanation': question.explanation
            },
            choices_data=[{
                'text': c.text,
                'is_correct': c.is_correct,
                'order': c.order
            } for c in question.choices.all()],
            changed_by=request.user,
            change_type='updated',
            change_reason=f'Rolled back to version {version_number}'
        )
        
        serializer = QuestionDetailSerializer(question, context={'request': request})
        
        return success_response(
            serializer.data,
            f"Question rolled back to version {version_number}"
        )

# ==================== ANALYTICS ====================

class AnalyticsDashboardAPIView(views.APIView):
    """
    GET /api/v1/quiz-core/analytics/dashboard/
    
    Main analytics dashboard with summary statistics.
    This replaces analytics_dashboard() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get analytics dashboard."""
        
        # Total questions by type
        by_type = Question.objects.values('type').annotate(
            count=Count('id')
        )
        
        # Total questions by category
        by_category = Question.objects.values(
            'category__name'
        ).annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        
        # Questions by difficulty
        by_difficulty = QuestionDifficulty.objects.values(
            'calculated_level'
        ).annotate(
            count=Count('id')
        )
        
        # Quality metrics
        analytics = QuestionAnalytics.objects.aggregate(
            avg_quality=Avg('quality_score'),
            avg_difficulty=Avg('difficulty_score'),
            total_attempts=Sum('times_answered'),
            total_correct=Sum('times_correct')
        )
        
        # Questions needing review
        needs_review = QuestionAnalytics.objects.filter(
            Q(quality_score__lt=0.5) |
            Q(reported_issues_count__gt=0) |
            Q(negative_feedback_count__gt=5)
        ).count()
        
        summary = {
            'total_questions': Question.objects.count(),
            'by_type': {item['type']: item['count'] for item in by_type},
            'by_category': {
                item['category__name']: item['count']
                for item in by_category
            },
            'by_difficulty': {
                item['calculated_level']: item['count']
                for item in by_difficulty
            },
            'avg_quality_score': analytics['avg_quality'] or 0,
            'avg_difficulty': analytics['avg_difficulty'] or 0.5,
            'total_attempts': analytics['total_attempts'] or 0,
            'success_rate': (
                (analytics['total_correct'] / analytics['total_attempts'] * 100)
                if analytics['total_attempts'] else 0
            ),
            'needs_review': needs_review
        }
        
        serializer = AnalyticsSummarySerializer(summary)
        
        return success_response(serializer.data)

# ==================== QUESTION POOLS ====================

class QuestionPoolViewSet(viewsets.ModelViewSet):
    """
    ViewSet for question pool management.
    
    Provides CRUD operations and question management for pools.
    This replaces pool_list(), pool_detail(), pool_create(), etc.
    """
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filter pools by user or public pools."""
        user = self.request.user
        return QuestionPool.objects.filter(
            Q(created_by=user) | Q(is_public=True)
        ).select_related('created_by').prefetch_related('questions')
    
    def get_serializer_class(self):
        """Return appropriate serializer."""
        if self.action == 'retrieve':
            return QuestionPoolDetailSerializer
        return QuestionPoolSerializer
    
    def perform_create(self, serializer):
        """Create pool with current user."""
        serializer.save(created_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def add_questions(self, request, pk=None):
        """
        POST /pools/<id>/add-questions/
        
        Add questions to pool.
        This replaces pool_add_questions() template view.
        """
        pool = self.get_object()
        
        serializer = AddQuestionsToPoolSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Invalid data",
                errors=serializer.errors
            )
        
        question_ids = serializer.validated_data['question_ids']
        
        # Add questions
        added = 0
        for question_id in question_ids:
            try:
                question = Question.objects.get(id=question_id)
                
                # Check if already in pool
                if not QuestionPoolMembership.objects.filter(
                    pool=pool,
                    question=question
                ).exists():
                    QuestionPoolMembership.objects.create(
                        pool=pool,
                        question=question,
                        added_by=request.user,
                        order=pool.questions.count()
                    )
                    added += 1
            except Question.DoesNotExist:
                continue
        
        # Update pool statistics
        pool.total_questions = pool.questions.count()
        pool.save()
        
        return success_response(
            {'added': added},
            f"{added} questions added to pool"
        )
    
    @action(detail=True, methods=['delete'], url_path='questions/(?P<question_id>[^/.]+)')
    def remove_question(self, request, pk=None, question_id=None):
        """
        DELETE /pools/<id>/questions/<question_id>/
        
        Remove question from pool.
        This replaces pool_remove_question() template view.
        """
        pool = self.get_object()
        
        try:
            membership = QuestionPoolMembership.objects.get(
                pool=pool,
                question_id=question_id
            )
            membership.delete()
            
            # Update pool statistics
            pool.total_questions = pool.questions.count()
            pool.save()
            
            return success_response(
                None,
                "Question removed from pool"
            )
            
        except QuestionPoolMembership.DoesNotExist:
            return error_response(
                "Question not in pool",
                status_code=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['post'])
    def reorder(self, request, pk=None):
        """
        POST /pools/<id>/reorder/
        
        Reorder questions in pool.
        This replaces pool_reorder() template view.
        """
        pool = self.get_object()
        
        serializer = ReorderPoolQuestionsSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Invalid data",
                errors=serializer.errors
            )
        
        question_order = serializer.validated_data['question_order']
        
        # Update order
        for item in question_order:
            question_id = item.get('question_id')
            order = item.get('order', 0)
            
            try:
                membership = QuestionPoolMembership.objects.get(
                    pool=pool,
                    question_id=question_id
                )
                membership.order = order
                membership.save()
            except QuestionPoolMembership.DoesNotExist:
                continue
        
        return success_response(None, "Pool reordered successfully")
    
    @action(detail=True, methods=['get'])
    def export(self, request, pk=None):
        """
        GET /pools/<id>/export/
        
        Export pool questions.
        """
        pool = self.get_object()
        
        # Get all questions in pool
        memberships = pool.questionpoolmembership_set.select_related(
            'question'
        ).order_by('order')
        
        # Create CSV
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Header
        writer.writerow([
            'Order', 'Question Text', 'Type', 'Category',
            'Choices', 'Correct Answer', 'Explanation'
        ])
        
        # Questions
        for membership in memberships:
            question = membership.question
            choices = question.choices.all()
            
            choices_text = ' | '.join([
                f"{i+1}. {c.text}" for i, c in enumerate(choices)
            ])
            
            correct = ', '.join([
                str(i+1) for i, c in enumerate(choices) if c.is_correct
            ])
            
            writer.writerow([
                membership.order,
                question.text,
                question.get_type_display(),
                question.category.name if question.category else '',
                choices_text,
                correct,
                question.explanation or ''
            ])
        
        # Return CSV
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{pool.name}.csv"'
        
        return response

# ==================== IMPORT/EXPORT ====================

class ImportQuestionsAPIView(views.APIView):
    """
    POST /api/v1/quiz-core/import/
    
    Upload questions file for import.
    This replaces import_questions() template view.
    """
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    
    def post(self, request):
        """Upload file for import."""
        
        serializer = BulkImportCreateSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Invalid upload",
                errors=serializer.errors
            )
        
        file = serializer.validated_data['file']
        file_type = serializer.validated_data['file_type']
        
        # Create import log
        import_log = BulkImportLog.objects.create(
            uploaded_by=request.user,
            file_name=file.name,
            file_path=file,
            file_type=file_type,
            status='pending'
        )
        
        # TODO: Trigger async task to process import
        # For now, return the import log
        
        response_serializer = BulkImportLogSerializer(import_log)
        
        return success_response(
            response_serializer.data,
            "File uploaded successfully. Processing will begin shortly.",
            status_code=status.HTTP_201_CREATED
        )


class ImportStatusAPIView(views.APIView):
    """
    GET /api/v1/quiz-core/import/<id>/status/
    
    Check import status.
    This replaces import_status() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, import_id):
        """Get import status."""
        
        try:
            import_log = BulkImportLog.objects.get(
                id=import_id,
                uploaded_by=request.user
            )
        except BulkImportLog.DoesNotExist:
            return error_response(
                "Import not found",
                status_code=status.HTTP_404_NOT_FOUND
            )
        
        serializer = BulkImportLogSerializer(import_log)
        
        return success_response(serializer.data)


class ImportHistoryAPIView(views.APIView):
    """
    GET /api/v1/quiz-core/import/history/
    
    Get import history.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get import history."""
        
        imports = BulkImportLog.objects.filter(
            uploaded_by=request.user
        ).order_by('-started_at')[:20]
        
        serializer = BulkImportLogSerializer(imports, many=True)
        
        return success_response({
            'imports': serializer.data,
            'total': imports.count()
        })


class ExportQuestionsAPIView(views.APIView):
    """
    POST /api/v1/quiz-core/export/
    
    Export questions to file.
    This replaces export_questions() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Export questions."""
        
        serializer = ExportQuestionsSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Invalid request",
                errors=serializer.errors
            )
        
        question_ids = serializer.validated_data.get('question_ids', [])
        category_ids = serializer.validated_data.get('category_ids', [])
        export_format = serializer.validated_data['format']
        include_analytics = serializer.validated_data['include_analytics']
        include_choices = serializer.validated_data['include_choices']
        
        # Build query
        questions = Question.objects.select_related(
            'category', 'subcategory'
        ).prefetch_related('choices', 'tags')
        
        if question_ids:
            questions = questions.filter(id__in=question_ids)
        elif category_ids:
            questions = questions.filter(category_id__in=category_ids)
        
        # Export based on format
        if export_format == 'csv':
            return self._export_csv(questions, include_analytics, include_choices)
        elif export_format == 'json':
            return self._export_json(questions, include_analytics, include_choices)
        else:
            return error_response(f"Format {export_format} not supported yet")
    
    def _export_csv(self, questions, include_analytics, include_choices):
        """Export to CSV."""
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Header
        header = [
            'ID', 'Text', 'Type', 'Category', 'Subcategory',
            'Explanation', 'Tags'
        ]
        
        if include_choices:
            header.extend(['Choices', 'Correct Answer'])
        
        if include_analytics:
            header.extend([
                'Times Used', 'Success Rate', 'Difficulty', 'Quality Score'
            ])
        
        writer.writerow(header)
        
        # Questions
        for question in questions:
            row = [
                str(question.id),
                question.text,
                question.get_type_display(),
                question.category.name if question.category else '',
                question.subcategory.name if question.subcategory else '',
                question.explanation or '',
                ', '.join([t.name for t in question.tags.all()])
            ]
            
            if include_choices:
                choices = question.choices.all()
                choices_text = ' | '.join([c.text for c in choices])
                correct = ', '.join([
                    c.text for c in choices if c.is_correct
                ])
                row.extend([choices_text, correct])
            
            if include_analytics:
                try:
                    analytics = question.analytics
                    row.extend([
                        analytics.times_used,
                        f"{analytics.success_rate:.1f}%",
                        f"{analytics.difficulty_score:.2f}",
                        f"{analytics.quality_score:.2f}"
                    ])
                except:
                    row.extend(['0', '0%', '0.5', '0.5'])
            
            writer.writerow(row)
        
        # Return CSV
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="questions_export.csv"'
        
        return response
    
    def _export_json(self, questions, include_analytics, include_choices):
        """Export to JSON."""
        data = []
        
        for question in questions:
            item = {
                'id': str(question.id),
                'text': question.text,
                'type': question.type,
                'category': question.category.name if question.category else None,
                'subcategory': question.subcategory.name if question.subcategory else None,
                'explanation': question.explanation,
                'tags': [t.name for t in question.tags.all()]
            }
            
            if include_choices:
                item['choices'] = [{
                    'text': c.text,
                    'is_correct': c.is_correct,
                    'order': c.order
                } for c in question.choices.all()]
            
            if include_analytics:
                try:
                    analytics = question.analytics
                    item['analytics'] = {
                        'times_used': analytics.times_used,
                        'success_rate': analytics.success_rate,
                        'difficulty_score': analytics.difficulty_score,
                        'quality_score': analytics.quality_score
                    }
                except:
                    item['analytics'] = None
            
            data.append(item)
        
        # Return JSON
        response = HttpResponse(
            json.dumps(data, indent=2),
            content_type='application/json'
        )
        response['Content-Disposition'] = 'attachment; filename="questions_export.json"'
        
        return response


# ==================== REVIEWS & COLLABORATION ====================

class QuestionReviewViewSet(viewsets.ModelViewSet):
    """
    ViewSet for question review management.
    
    This replaces review_dashboard(), review_question(), review_list(), etc.
    """
    serializer_class = QuestionReviewSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Get reviews - all for admins, own for others."""
        user = self.request.user
        if user.is_staff:
            return QuestionReview.objects.select_related(
                'question', 'reviewer'
            ).prefetch_related('comments')
        return QuestionReview.objects.filter(
            reviewer=user
        ).select_related('question', 'reviewer')
    
    def perform_create(self, serializer):
        """Create review with current user."""
        serializer.save(reviewer=self.request.user)
    
    @action(detail=True, methods=['post'])
    def add_comment(self, request, pk=None):
        """
        POST /reviews/<id>/comments/
        
        Add comment to review.
        This replaces comment_add() template view.
        """
        review = self.get_object()
        
        comment_text = request.data.get('comment_text')
        
        if not comment_text:
            return error_response("comment_text is required")
        
        comment = ReviewComment.objects.create(
            review=review,
            commenter=request.user,
            comment_text=comment_text
        )
        
        serializer = ReviewCommentSerializer(comment)
        
        return success_response(
            serializer.data,
            "Comment added successfully",
            status_code=status.HTTP_201_CREATED
        )
    
    @action(detail=False, methods=['get'])
    def pending(self, request):
        """
        GET /reviews/pending/
        
        Get pending reviews.
        """
        pending = self.get_queryset().filter(
            review_status='pending'
        )
        
        serializer = self.get_serializer(pending, many=True)
        
        return success_response({
            'reviews': serializer.data,
            'count': pending.count()
        })


class ReviewCommentAPIView(views.APIView):
    """Comments management."""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, comment_id):
        """
        POST /reviews/comments/<id>/resolve/
        
        Resolve a comment.
        This replaces comment_resolve() template view.
        """
        try:
            comment = ReviewComment.objects.get(id=comment_id)
        except ReviewComment.DoesNotExist:
            return error_response(
                "Comment not found",
                status_code=status.HTTP_404_NOT_FOUND
            )
        
        comment.is_resolved = True
        comment.save()
        
        return success_response(None, "Comment resolved")


# ==================== ANALYTICS REPORTS ====================

class PerformanceTrendsAPIView(views.APIView):
    """
    GET /api/v1/quiz-core/analytics/trends/
    
    Get performance trends over time.
    This replaces performance_trends() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get performance trends."""
        
        days = int(request.query_params.get('days', 30))
        
        # This would typically query actual attempt data
        # For now, return sample structure
        
        trends = []
        for i in range(days):
            date = timezone.now().date() - timedelta(days=days-i-1)
            trends.append({
                'date': date,
                'attempts': 0,  # Would query from attempts
                'success_rate': 0.0,
                'avg_time': 0.0
            })
        
        serializer = PerformanceTrendSerializer(trends, many=True)
        
        return success_response(serializer.data)


class QualityReportAPIView(views.APIView):
    """
    GET /api/v1/quiz-core/analytics/quality-report/
    
    Quality metrics report.
    This replaces quality_report() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get quality report."""
        
        analytics = QuestionAnalytics.objects.all()
        
        report = {
            'high_quality': analytics.filter(quality_score__gte=0.8).count(),
            'medium_quality': analytics.filter(
                quality_score__gte=0.5,
                quality_score__lt=0.8
            ).count(),
            'low_quality': analytics.filter(quality_score__lt=0.5).count(),
            'needs_review': analytics.filter(
                Q(quality_score__lt=0.5) | Q(reported_issues_count__gt=0)
            ).count(),
            'with_feedback': analytics.filter(
                Q(positive_feedback_count__gt=0) | Q(negative_feedback_count__gt=0)
            ).count(),
            'avg_quality_score': analytics.aggregate(
                Avg('quality_score')
            )['quality_score__avg'] or 0.5
        }
        
        serializer = QualityReportSerializer(report)
        
        return success_response(serializer.data)


class DifficultyReportAPIView(views.APIView):
    """
    GET /api/v1/quiz-core/analytics/difficulty-report/
    
    Difficulty distribution report.
    This replaces difficulty_report() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get difficulty report."""
        
        from quiz_core.models_extended import QuestionDifficulty
        
        difficulties = QuestionDifficulty.objects.values(
            'calculated_level'
        ).annotate(count=Count('id'))
        
        report = {
            'beginner': 0,
            'intermediate': 0,
            'advanced': 0,
            'expert': 0,
            'avg_difficulty': QuestionAnalytics.objects.aggregate(
                Avg('difficulty_score')
            )['difficulty_score__avg'] or 0.5
        }
        
        for item in difficulties:
            level = item['calculated_level']
            count = item['count']
            if level in report:
                report[level] = count
        
        serializer = DifficultyReportSerializer(report)
        
        return success_response(serializer.data)

# ==================== UTILITY FUNCTIONS ====================

class ForumCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for forum categories (read-only for users).
    
    This replaces category_list_view() template view.
    """
    queryset = ForumCategory.objects.all()
    serializer_class = ForumCategorySerializer
    permission_classes = [AllowAny]
    lookup_field = 'slug'


class ThreadViewSet(viewsets.ModelViewSet):
    """
    ViewSet for discussion threads.
    
    This replaces thread_list_view(), thread_detail_view(), etc.
    """
    permission_classes = [IsAuthenticated]
    lookup_field = 'slug'
    
    def get_queryset(self):
        """Get threads with optimized queries."""
        return Thread.objects.select_related(
            'creator', 'category'
        ).prefetch_related('posts', 'subscriptions')
    
    def get_serializer_class(self):
        """Return appropriate serializer."""
        if self.action == 'list':
            return ThreadListSerializer
        elif self.action == 'create':
            return ThreadCreateSerializer
        return ThreadDetailSerializer
    
    def perform_create(self, serializer):
        """Create thread with current user as creator."""
        thread = serializer.save(creator=self.request.user)
        
        # Auto-subscribe creator
        ThreadSubscription.objects.create(
            user=self.request.user,
            thread=thread
        )
    
    @action(detail=True, methods=['post'])
    def subscribe(self, request, slug=None):
        """
        POST /forum/threads/<slug>/subscribe/
        
        Subscribe to thread.
        This replaces thread_subscribe_view() template view.
        """
        thread = self.get_object()
        
        # Create or get subscription
        subscription, created = ThreadSubscription.objects.get_or_create(
            user=request.user,
            thread=thread
        )
        
        if created:
            return success_response(
                None,
                "Subscribed to thread successfully",
                status_code=status.HTTP_201_CREATED
            )
        else:
            return success_response(None, "Already subscribed to thread")
    
    @action(detail=True, methods=['delete'])
    def unsubscribe(self, request, slug=None):
        """
        DELETE /forum/threads/<slug>/unsubscribe/
        
        Unsubscribe from thread.
        This replaces thread_unsubscribe_view() template view.
        """
        thread = self.get_object()
        
        try:
            subscription = ThreadSubscription.objects.get(
                user=request.user,
                thread=thread
            )
            subscription.delete()
            
            return success_response(None, "Unsubscribed successfully")
            
        except ThreadSubscription.DoesNotExist:
            return error_response(
                "Not subscribed to this thread",
                status_code=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['post'])
    def change_status(self, request, slug=None):
        """
        POST /forum/threads/<slug>/change-status/
        
        Change thread status (admin only).
        This replaces thread_change_status_view() template view.
        """
        if not request.user.is_staff:
            return error_response(
                "Permission denied",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        thread = self.get_object()
        new_status = request.data.get('status')
        
        if new_status not in ['open', 'closed', 'archived']:
            return error_response("Invalid status")
        
        thread.status = new_status
        thread.save()
        
        # Notify subscribers
        for subscription in thread.subscriptions.all():
            Notification.objects.create(
                recipient=subscription.user,
                actor=request.user,
                message=f"Thread '{thread.title}' status changed to {new_status}",
                url=thread.get_absolute_url(),
                type='general'
            )
        
        return success_response(None, f"Thread status changed to {new_status}")
    
    @action(detail=True, methods=['post'])
    def posts(self, request, slug=None):
        """
        POST /forum/threads/<slug>/posts/
        
        Create post in thread.
        """
        thread = self.get_object()
        
        # Check if thread is open
        if thread.status != 'open':
            return error_response(f"Thread is {thread.status}")
        
        serializer = PostCreateSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Invalid post data",
                errors=serializer.errors
            )
        
        post = Post.objects.create(
            thread=thread,
            author=request.user,
            content=serializer.validated_data['content']
        )
        
        # Update thread timestamp
        thread.updated_at = timezone.now()
        thread.save()
        
        # Notify subscribers (except author)
        for subscription in thread.subscriptions.exclude(user=request.user):
            Notification.objects.create(
                recipient=subscription.user,
                actor=request.user,
                message=f"New post in '{thread.title}'",
                url=thread.get_absolute_url(),
                type='mention'
            )
        
        response_serializer = PostSerializer(post, context={'request': request})
        
        return success_response(
            response_serializer.data,
            "Post created successfully",
            status_code=status.HTTP_201_CREATED
        )


class PostViewSet(viewsets.ModelViewSet):
    """
    ViewSet for forum posts.
    
    This replaces post_edit_view(), post_delete_view(), etc.
    """
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Get posts with optimized queries."""
        return Post.objects.select_related(
            'thread', 'author'
        ).prefetch_related('likes', 'edit_history')
    
    def update(self, request, *args, **kwargs):
        """Update post and track edit history."""
        instance = self.get_object()
        
        # Check permission
        if instance.author != request.user and not request.user.is_staff:
            return error_response(
                "Permission denied",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        # Save edit history
        PostEditHistory.objects.create(
            post=instance,
            content_before=instance.content,
            edited_by=request.user
        )
        
        # Update post
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        
        if not serializer.is_valid():
            return error_response(
                "Update failed",
                errors=serializer.errors
            )
        
        serializer.save()
        
        return success_response(
            serializer.data,
            "Post updated successfully"
        )
    
    def destroy(self, request, *args, **kwargs):
        """Soft delete post."""
        instance = self.get_object()
        
        # Check permission
        if instance.author != request.user and not request.user.is_staff:
            return error_response(
                "Permission denied",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        # Soft delete
        instance.soft_delete()
        
        return success_response(
            None,
            "Post deleted successfully",
            status_code=status.HTTP_204_NO_CONTENT
        )
    
    @action(detail=True, methods=['post'])
    def like(self, request, pk=None):
        """
        POST /forum/posts/<id>/like/
        
        Like/unlike a post.
        This replaces toggle_like() and like_post() template views.
        """
        post = self.get_object()
        
        # Check if already liked
        if request.user in post.likes.all():
            # Unlike
            post.likes.remove(request.user)
            action_taken = 'unliked'
        else:
            # Like
            post.likes.add(request.user)
            action_taken = 'liked'
            
            # Notify post author (if not self-like)
            if post.author != request.user:
                Notification.objects.create(
                    recipient=post.author,
                    actor=request.user,
                    message=f"{request.user.username} liked your post",
                    url=post.thread.get_absolute_url(),
                    type='general'
                )
        
        return success_response({
            'action': action_taken,
            'likes_count': post.likes.count()
        })


# ==================== NOTIFICATIONS ====================

class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for user notifications.
    
    This replaces notification_list_view() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Get notifications for current user."""
        return Notification.objects.filter(
            recipient=self.request.user
        ).select_related('actor').order_by('-created_at')
    
    def get_serializer_class(self):
        """Return appropriate serializer."""
        if self.action == 'list':
            return NotificationListSerializer
        return NotificationSerializer
    
    @action(detail=False, methods=['post'])
    def mark_read(self, request):
        """
        POST /notifications/mark-read/
        
        Mark notifications as read.
        """
        serializer = MarkNotificationsReadSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Invalid data",
                errors=serializer.errors
            )
        
        mark_all = serializer.validated_data.get('mark_all', False)
        notification_ids = serializer.validated_data.get('notification_ids', [])
        
        if mark_all:
            # Mark all as read
            count = Notification.objects.filter(
                recipient=request.user,
                is_read=False
            ).update(is_read=True)
            
            return success_response(
                {'marked': count},
                f"{count} notifications marked as read"
            )
        
        elif notification_ids:
            # Mark specific notifications as read
            count = Notification.objects.filter(
                id__in=notification_ids,
                recipient=request.user
            ).update(is_read=True)
            
            return success_response(
                {'marked': count},
                f"{count} notifications marked as read"
            )
        
        else:
            return error_response("No notifications specified")
    
    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        """
        GET /notifications/unread-count/
        
        Get count of unread notifications.
        """
        count = Notification.objects.filter(
            recipient=request.user,
            is_read=False
        ).count()
        
        return success_response({'unread_count': count})

# ==================== FEEDBACK MANAGEMENT ====================

class QuestionFeedbackViewSet(viewsets.ModelViewSet):
    """
    ViewSet for question feedback management.
    
    This complements question feedback functionality.
    """
    serializer_class = QuestionFeedbackSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Get feedback - all for staff, own for users."""
        if self.request.user.is_staff:
            return QuestionFeedback.objects.select_related(
                'question', 'user', 'resolved_by'
            )
        return QuestionFeedback.objects.filter(
            user=self.request.user
        ).select_related('question')
    
    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        """
        POST /feedback/<id>/resolve/
        
        Resolve feedback (staff only).
        This replaces feedback_resolve() template view.
        """
        if not request.user.is_staff:
            return error_response(
                "Permission denied",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        feedback = self.get_object()
        resolution_notes = request.data.get('resolution_notes', '')
        
        feedback.is_resolved = True
        feedback.resolved_by = request.user
        feedback.resolved_at = timezone.now()
        feedback.resolution_notes = resolution_notes
        feedback.save()
        
        serializer = self.get_serializer(feedback)
        
        return success_response(
            serializer.data,
            "Feedback resolved successfully"
        )
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """
        GET /feedback/stats/
        
        Get feedback statistics.
        """
        total = QuestionFeedback.objects.count()
        resolved = QuestionFeedback.objects.filter(is_resolved=True).count()
        pending = total - resolved
        
        by_type = QuestionFeedback.objects.values(
            'feedback_type'
        ).annotate(count=Count('id'))
        
        stats = {
            'total': total,
            'resolved': resolved,
            'pending': pending,
            'by_type': {item['feedback_type']: item['count'] for item in by_type}
        }
        
        return success_response(stats)

# ==================== FORUM HOME & UTILITIES ====================

class ForumHomeAPIView(views.APIView):
    """
    GET /api/v1/quiz-core/forum/
    
    Forum home with categories and recent threads.
    This replaces forum_home_view() template view.
    """
    permission_classes = [AllowAny]
    
    def get(self, request):
        """Get forum home data."""
        
        # Get categories
        categories = ForumCategory.objects.annotate(
            threads_count=Count('threads')
        )
        
        # Get recent threads
        recent_threads = Thread.objects.select_related(
            'creator', 'category'
        ).order_by('-updated_at')[:10]
        
        # Get pinned threads
        pinned_threads = Thread.objects.filter(
            is_pinned=True
        ).select_related('creator', 'category')
        
        data = {
            'categories': ForumCategorySerializer(categories, many=True).data,
            'recent_threads': ThreadListSerializer(
                recent_threads,
                many=True,
                context={'request': request}
            ).data,
            'pinned_threads': ThreadListSerializer(
                pinned_threads,
                many=True,
                context={'request': request}
            ).data,
            'total_threads': Thread.objects.count(),
            'total_posts': Post.objects.count()
        }
        
        return success_response(data)

# ==================== RECALCULATE ALL ANALYTICS ====================

class RecalculateAllAnalyticsAPIView(views.APIView):
    """
    POST /api/v1/quiz-core/analytics/recalculate-all/
    
    Recalculate analytics for all questions (admin only).
    This replaces recalculate_all_analytics() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Recalculate all analytics."""
        
        if not request.user.is_staff:
            return error_response(
                "Permission denied - admin only",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        from quiz_core.models_extended import QuestionAnalytics
        
        # Get all analytics
        all_analytics = QuestionAnalytics.objects.all()
        
        updated = 0
        for analytics in all_analytics:
            analytics.update_difficulty()
            updated += 1
        
        return success_response(
            {'updated': updated},
            f"Recalculated analytics for {updated} questions"
        )

# ==================== EXPORT ANALYTICS CSV ====================

class ExportAnalyticsCSVAPIView(views.APIView):
    """
    GET /api/v1/quiz-core/analytics/export-csv/
    
    Export analytics to CSV.
    This replaces export_analytics_csv() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Export analytics to CSV."""
        
        from quiz_core.models_extended import QuestionAnalytics
        import csv
        import io
        from django.http import HttpResponse
        
        # Create CSV
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Header
        writer.writerow([
            'Question ID', 'Question Text', 'Category',
            'Times Used', 'Times Answered', 'Times Correct', 'Times Skipped',
            'Success Rate', 'Skip Rate', 'Difficulty Score',
            'Discrimination Index', 'Quality Score', 'Clarity Score',
            'Positive Feedback', 'Negative Feedback', 'Reported Issues'
        ])
        
        # Data
        analytics = QuestionAnalytics.objects.select_related('question').all()
        
        for a in analytics:
            writer.writerow([
                str(a.question.id),
                a.question.text[:100],
                a.question.category.name if a.question.category else '',
                a.times_used,
                a.times_answered,
                a.times_correct,
                a.times_skipped,
                f"{a.success_rate:.2f}%",
                f"{a.skip_rate:.2f}%",
                f"{a.difficulty_score:.2f}",
                f"{a.discrimination_index:.2f}",
                f"{a.quality_score:.2f}",
                f"{a.clarity_score:.2f}",
                a.positive_feedback_count,
                a.negative_feedback_count,
                a.reported_issues_count
            ])
        
        # Return CSV
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="analytics_export.csv"'
        
        return response

# ==================== PAGINATION ====================

class StandardResultsSetPagination(PageNumberPagination):
    """Standard pagination for list views."""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


# ==================== ACCESS LOGS ====================

class QuestionAccessLogViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for question access logs (read-only, admin only).
    
    This replaces all_access_logs(), question_access_log(), user_access_log().
    """
    serializer_class = QuestionAccessLogSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['user__username', 'action', 'ip_address']
    ordering = ['-timestamp']
    
    def get_queryset(self):
        """Get access logs - admin only."""
        if not self.request.user.is_staff:
            return QuestionAccessLog.objects.none()
        
        return QuestionAccessLog.objects.select_related(
            'question', 'user'
        ).all()
    
    @action(detail=False, methods=['get'], url_path='question/(?P<question_id>[^/.]+)')
    def by_question(self, request, question_id=None):
        """
        GET /access-logs/question/<question_id>/
        
        Get access logs for a specific question.
        """
        logs = self.get_queryset().filter(question_id=question_id)
        
        page = self.paginate_queryset(logs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(logs, many=True)
        return success_response(serializer.data)
    
    @action(detail=False, methods=['get'], url_path='user/(?P<user_id>[^/.]+)')
    def by_user(self, request, user_id=None):
        """
        GET /access-logs/user/<user_id>/
        
        Get access logs for a specific user.
        """
        logs = self.get_queryset().filter(user_id=user_id)
        
        page = self.paginate_queryset(logs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(logs, many=True)
        return success_response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        """
        GET /access-logs/summary/
        
        Get access log summary statistics.
        """
        logs = self.get_queryset()
        
        summary = {
            'total_logs': logs.count(),
            'by_action': dict(logs.values('action').annotate(
                count=Count('id')
            ).values_list('action', 'count')),
            'unique_users': logs.values('user').distinct().count(),
            'unique_questions': logs.values('question').distinct().count(),
            'recent_24h': logs.filter(
                timestamp__gte=timezone.now() - timedelta(hours=24)
            ).count()
        }
        
        return success_response(summary)


# ==================== COLLABORATION ====================

class QuestionCollaborationViewSet(viewsets.ModelViewSet):
    """
    ViewSet for question collaboration management.
    
    Manage multi-user editing permissions.
    """
    serializer_class = QuestionCollaborationSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Get collaborations for current user or all if staff."""
        if self.request.user.is_staff:
            return QuestionCollaboration.objects.select_related(
                'question', 'editor'
            ).all()
        
        return QuestionCollaboration.objects.filter(
            editor=self.request.user
        ).select_related('question', 'editor')
    
    @action(detail=False, methods=['get'])
    def my_permissions(self, request):
        """
        GET /collaborations/my-permissions/
        
        Get all questions user has collaboration permissions on.
        """
        collaborations = QuestionCollaboration.objects.filter(
            editor=request.user
        ).select_related('question')
        
        serializer = self.get_serializer(collaborations, many=True)
        
        return success_response({
            'collaborations': serializer.data,
            'total': collaborations.count()
        })


# ==================== ADVANCED SEARCH ====================

class AdvancedQuestionSearchAPIView(views.APIView):
    """
    POST /api/v1/quiz-core/questions/advanced-search/
    
    Advanced question search with multiple filters.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Advanced search with complex filters."""
        
        # Build query
        questions = Question.objects.select_related(
            'category', 'subcategory'
        ).prefetch_related('tags', 'analytics')
        
        # Text search
        search_text = request.data.get('search_text')
        if search_text:
            questions = questions.filter(
                Q(text__icontains=search_text) |
                Q(explanation__icontains=search_text)
            )
        
        # Type filter
        question_types = request.data.get('types', [])
        if question_types:
            questions = questions.filter(type__in=question_types)
        
        # Category filter
        category_ids = request.data.get('category_ids', [])
        if category_ids:
            questions = questions.filter(category_id__in=category_ids)
        
        # Subcategory filter
        subcategory_ids = request.data.get('subcategory_ids', [])
        if subcategory_ids:
            questions = questions.filter(subcategory_id__in=subcategory_ids)
        
        # Tag filter
        tag_ids = request.data.get('tag_ids', [])
        if tag_ids:
            questions = questions.filter(tags__id__in=tag_ids).distinct()
        
        # Difficulty filter
        difficulty_min = request.data.get('difficulty_min')
        difficulty_max = request.data.get('difficulty_max')
        if difficulty_min is not None or difficulty_max is not None:
            analytics_filter = Q()
            if difficulty_min is not None:
                analytics_filter &= Q(analytics__difficulty_score__gte=difficulty_min)
            if difficulty_max is not None:
                analytics_filter &= Q(analytics__difficulty_score__lte=difficulty_max)
            questions = questions.filter(analytics_filter)
        
        # Quality filter
        quality_min = request.data.get('quality_min')
        if quality_min is not None:
            questions = questions.filter(analytics__quality_score__gte=quality_min)
        
        # Has feedback filter
        has_issues = request.data.get('has_issues', False)
        if has_issues:
            questions = questions.filter(analytics__reported_issues_count__gt=0)
        
        # Usage filter
        min_usage = request.data.get('min_usage')
        if min_usage is not None:
            questions = questions.filter(analytics__times_used__gte=min_usage)
        
        # Date range
        created_after = request.data.get('created_after')
        created_before = request.data.get('created_before')
        if created_after:
            questions = questions.filter(created_at__gte=created_after)
        if created_before:
            questions = questions.filter(created_at__lte=created_before)
        
        # Sort
        sort_by = request.data.get('sort_by', '-created_at')
        questions = questions.order_by(sort_by)
        
        # Pagination
        page_size = request.data.get('page_size', 20)
        page = request.data.get('page', 1)
        
        start = (page - 1) * page_size
        end = start + page_size
        
        total_count = questions.count()
        results = questions[start:end]
        
        from quiz_core.serializers import QuestionListSerializer
        serializer = QuestionListSerializer(
            results,
            many=True,
            context={'request': request}
        )
        
        return success_response({
            'questions': serializer.data,
            'total': total_count,
            'page': page,
            'page_size': page_size,
            'total_pages': (total_count + page_size - 1) // page_size
        })


# ==================== ANSWER PATTERNS ====================

class AnswerPatternAPIView(views.APIView):
    """
    GET /api/v1/quiz-core/analytics/answer-patterns/<question_id>/
    
    Get answer pattern analysis for a question.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, question_id):
        """Get answer patterns."""
        
        try:
            question = Question.objects.get(id=question_id)
        except Question.DoesNotExist:
            return error_response(
                "Question not found",
                status_code=status.HTTP_404_NOT_FOUND
            )
        
        patterns = AnswerPattern.objects.filter(
            question=question
        ).select_related('choice')
        
        from quiz_core.serializers import AnswerPatternSerializer
        serializer = AnswerPatternSerializer(patterns, many=True)
        
        return success_response({
            'question_id': question_id,
            'patterns': serializer.data,
            'total_patterns': patterns.count()
        })


# ==================== BULK OPERATIONS ====================

class BulkQuestionOperationsAPIView(views.APIView):
    """
    POST /api/v1/quiz-core/questions/bulk-operations/
    
    Perform bulk operations on questions.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Perform bulk operation."""
        
        if not request.user.is_staff:
            return error_response(
                "Permission denied - admin only",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        operation = request.data.get('operation')
        question_ids = request.data.get('question_ids', [])
        
        if not operation or not question_ids:
            return error_response("operation and question_ids are required")
        
        questions = Question.objects.filter(id__in=question_ids)
        count = questions.count()
        
        if operation == 'delete':
            # Bulk delete
            questions.delete()
            return success_response(
                {'deleted': count},
                f"{count} questions deleted"
            )
        
        elif operation == 'change_category':
            # Bulk category change
            category_id = request.data.get('category_id')
            if not category_id:
                return error_response("category_id is required")
            
            try:
                category = Category.objects.get(id=category_id)
            except Category.DoesNotExist:
                return error_response("Category not found")
            
            questions.update(category=category)
            return success_response(
                {'updated': count},
                f"{count} questions updated"
            )
        
        elif operation == 'add_tag':
            # Bulk tag addition
            tag_id = request.data.get('tag_id')
            if not tag_id:
                return error_response("tag_id is required")
            
            try:
                tag = Tag.objects.get(id=tag_id)
            except Tag.DoesNotExist:
                return error_response("Tag not found")
            
            for question in questions:
                question.tags.add(tag)
            
            return success_response(
                {'updated': count},
                f"Tag added to {count} questions"
            )
        
        elif operation == 'remove_tag':
            # Bulk tag removal
            tag_id = request.data.get('tag_id')
            if not tag_id:
                return error_response("tag_id is required")
            
            try:
                tag = Tag.objects.get(id=tag_id)
            except Tag.DoesNotExist:
                return error_response("Tag not found")
            
            for question in questions:
                question.tags.remove(tag)
            
            return success_response(
                {'updated': count},
                f"Tag removed from {count} questions"
            )
        
        elif operation == 'recalculate_analytics':
            # Bulk analytics recalculation
            updated = 0
            for question in questions:
                try:
                    analytics = question.analytics
                    analytics.update_difficulty()
                    updated += 1
                except QuestionAnalytics.DoesNotExist:
                    QuestionAnalytics.objects.create(question=question)
                    updated += 1
            
            return success_response(
                {'updated': updated},
                f"Analytics recalculated for {updated} questions"
            )
        
        else:
            return error_response(f"Unknown operation: {operation}")


# ==================== STATISTICS & INSIGHTS ====================

class QuestionStatisticsAPIView(views.APIView):
    """
    GET /api/v1/quiz-core/statistics/
    
    Get comprehensive question statistics and insights.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get comprehensive statistics."""
        
        # Check cache first
        cache_key = 'quiz_core_statistics'
        cached_data = cache.get(cache_key)
        
        if cached_data and not request.query_params.get('refresh'):
            return success_response(cached_data)
        
        # Calculate statistics
        total_questions = Question.objects.count()
        
        # By type
        by_type = dict(Question.objects.values('type').annotate(
            count=Count('id')
        ).values_list('type', 'count'))
        
        # By category
        by_category = list(Question.objects.values(
            'category__name'
        ).annotate(
            count=Count('id')
        ).order_by('-count')[:10].values(
            'category__name', 'count'
        ))
        
        # By difficulty
        difficulty_dist = QuestionDifficulty.objects.values(
            'calculated_level'
        ).annotate(count=Count('id'))
        
        by_difficulty = {
            item['calculated_level']: item['count']
            for item in difficulty_dist
        }
        
        # Quality metrics
        analytics_agg = QuestionAnalytics.objects.aggregate(
            avg_quality=Avg('quality_score'),
            avg_difficulty=Avg('difficulty_score'),
            avg_discrimination=Avg('discrimination_index'),
            total_uses=Sum('times_used'),
            total_attempts=Sum('times_answered'),
            total_correct=Sum('times_correct')
        )
        
        # Questions needing attention
        needs_review = QuestionAnalytics.objects.filter(
            Q(quality_score__lt=0.5) |
            Q(reported_issues_count__gt=0) |
            Q(negative_feedback_count__gt=5)
        ).count()
        
        high_quality = QuestionAnalytics.objects.filter(
            quality_score__gte=0.8
        ).count()
        
        # Recent activity
        recent_created = Question.objects.filter(
            created_at__gte=timezone.now() - timedelta(days=7)
        ).count()
        
        recent_updated = Question.objects.filter(
            updated_at__gte=timezone.now() - timedelta(days=7)
        ).count()
        
        statistics = {
            'overview': {
                'total_questions': total_questions,
                'needs_review': needs_review,
                'high_quality': high_quality,
                'recent_created': recent_created,
                'recent_updated': recent_updated
            },
            'by_type': by_type,
            'by_category': by_category,
            'by_difficulty': by_difficulty,
            'quality_metrics': {
                'avg_quality_score': round(analytics_agg['avg_quality'] or 0, 2),
                'avg_difficulty_score': round(analytics_agg['avg_difficulty'] or 0.5, 2),
                'avg_discrimination_index': round(analytics_agg['avg_discrimination'] or 0, 2),
                'total_uses': analytics_agg['total_uses'] or 0,
                'total_attempts': analytics_agg['total_attempts'] or 0,
                'overall_success_rate': round(
                    (analytics_agg['total_correct'] / analytics_agg['total_attempts'] * 100)
                    if analytics_agg['total_attempts'] else 0,
                    1
                )
            },
            'generated_at': timezone.now().isoformat()
        }
        
        # Cache for 10 minutes
        cache.set(cache_key, statistics, 600)
        
        return success_response(statistics)


# ==================== QUESTION SUGGESTIONS ====================

class QuestionSuggestionsAPIView(views.APIView):
    """
    GET /api/v1/quiz-core/questions/suggestions/
    
    Get AI-powered question suggestions based on context.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get question suggestions."""
        
        category_id = request.query_params.get('category_id')
        difficulty = request.query_params.get('difficulty')
        limit = int(request.query_params.get('limit', 5))
        
        # Build query
        questions = Question.objects.select_related(
            'category', 'subcategory'
        ).prefetch_related('tags')
        
        # Filter by category if provided
        if category_id:
            questions = questions.filter(category_id=category_id)
        
        # Filter by difficulty if provided
        if difficulty:
            difficulty_map = {
                'beginner': (0.0, 0.3),
                'intermediate': (0.3, 0.6),
                'advanced': (0.6, 0.8),
                'expert': (0.8, 1.0)
            }
            
            if difficulty in difficulty_map:
                min_diff, max_diff = difficulty_map[difficulty]
                questions = questions.filter(
                    analytics__difficulty_score__gte=min_diff,
                    analytics__difficulty_score__lt=max_diff
                )
        
        # Get high quality questions
        questions = questions.filter(
            analytics__quality_score__gte=0.7
        ).order_by('-analytics__quality_score')[:limit]
        
        from quiz_core.serializers import QuestionListSerializer
        serializer = QuestionListSerializer(
            questions,
            many=True,
            context={'request': request}
        )
        
        return success_response({
            'suggestions': serializer.data,
            'count': questions.count()
        })


# ==================== HEALTH CHECK ====================

class HealthCheckAPIView(views.APIView):
    """
    GET /api/v1/quiz-core/health/
    
    System health check endpoint.
    """
    permission_classes = [AllowAny]
    
    def get(self, request):
        """Check system health."""
        
        try:
            # Check database
            question_count = Question.objects.count()
            
            # Check cache
            cache.set('health_check', 'ok', 10)
            cache_ok = cache.get('health_check') == 'ok'
            
            health = {
                'status': 'healthy',
                'database': 'ok',
                'cache': 'ok' if cache_ok else 'degraded',
                'question_count': question_count,
                'timestamp': timezone.now().isoformat()
            }
            
            return success_response(health)
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return error_response(
                "System unhealthy",
                errors={'exception': str(e)},
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        

class CategoryListAPIView(generics.ListAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

class SubCategoryListAPIView(generics.ListAPIView):
    serializer_class = SubCategorySerializer

    def get_queryset(self):
        category_id = self.kwargs.get('category_id')
        return SubCategory.objects.filter(category_id=category_id).order_by('order')