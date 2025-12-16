# exam_management/api_views.py
"""
Exam Management API Views - Enterprise LMS
Complete REST API implementation
"""

from rest_framework import viewsets, views, status, filters, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAdminUser
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend

from django.shortcuts import get_object_or_404
from django.db.models import Q, Count, Avg, Sum, F, Max, Min
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.db import transaction
from django.core.cache import cache

from .models import (
    ExamCategory, Exam, ExamSection, ExamQuestion,
    ExamEnrollment, ExamAttempt, ExamAnswer,
    ExamCertificate, ExamAnalytics, ExamFeedback
)

from django.http import HttpResponse

from .serializers import (
    ExamCategorySerializer, ExamListSerializer, ExamDetailSerializer,
    ExamCreateSerializer, ExamUpdateSerializer,
    ExamSectionSerializer, ExamSectionDetailSerializer,
    ExamSectionCreateSerializer, ExamQuestionSerializer,SubmitAnswerSerializer,BulkSubmitAnswersSerializer,
    ExamQuestionCreateSerializer, BulkAddQuestionsSerializer,ExamAnswerWithSolutionSerializer, QuestionPerformanceSerializer,
    ExamEnrollmentSerializer, ExamAttemptSerializer,EnrollInExamSerializer,ExamAttemptListSerializer, StudentPerformanceSerializer,
    ExamAnswerSerializer, ExamCertificateSerializer, ExamAttemptDetailSerializer, StartExamAttemptSerializer, ExamComparisonSerializer,
    ExamAnalyticsSerializer, ExamFeedbackSerializer,UserMinimalSerializer, SubmitExamSerializer,PauseResumeExamSerializer, ExamSettingsSerializer, ExamQuickStatsSerializer
)

from quiz_core.models import Question


from .serializers import (
    VerifyCertificateSerializer,
    SubmitFeedbackSerializer, ExamReportSerializer,
    StudentReportSerializer, LeaderboardSerializer,
    ExamStatisticsSerializer, DashboardStatsSerializer, ManualGradingSerializer, BulkGradingSerializer, DialectSerializer
)

import logging
import csv
import io
from datetime import timedelta


# views.py

from .models import DictionaryEntry
from .serializers import DictionaryEntrySerializer


from quiz_core.models import Question

logger = logging.getLogger(__name__)
User = get_user_model()


# ==================== PAGINATION ====================

class StandardPagination(PageNumberPagination):
    """Standard pagination."""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


# ==================== UTILITY FUNCTIONS ====================

def success_response(data=None, message="Success", status_code=status.HTTP_200_OK):
    """Standard success response."""
    response_data = {'success': True, 'message': message}
    if data is not None:
        response_data['data'] = data
    return Response(response_data, status=status_code)


def error_response(message="Error", errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    """Standard error response."""
    response_data = {'success': False, 'message': message}
    if errors:
        response_data['errors'] = errors
    return Response(response_data, status=status_code)


# ==================== CATEGORIES ====================

class ExamCategoryViewSet(viewsets.ModelViewSet):
    """
    ViewSet for exam categories.
    
    Provides CRUD operations for exam categories.
    """
    queryset = ExamCategory.objects.filter(is_active=True)
    serializer_class = ExamCategorySerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'description']
    ordering = ['order', 'name']
    
    def get_permissions(self):
        """Allow anyone to list/retrieve, but only admins to modify."""
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        return [IsAdminUser()]


# ==================== EXAMS CRUD ====================

class ExamViewSet(viewsets.ModelViewSet):
    """
    ViewSet for exam management.
    
    Provides comprehensive exam CRUD with filtering and analytics.
    """
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['category', 'exam_type', 'difficulty', 'status']
    search_fields = ['title', 'description', 'tags']
    ordering_fields = ['created_at', 'title', 'start_date', 'avg_score']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Get exams based on user role."""
        user = self.request.user
        
        if user.is_staff:
            # Admins see all exams
            return Exam.objects.select_related('category', 'created_by').all()
        else:
            # Students see published/active exams they're enrolled in or public exams
            return Exam.objects.filter(
                Q(status__in=['published', 'active']) &
                (Q(is_public=True) | Q(enrollments__student=user))
            ).select_related('category', 'created_by').distinct()
    
    def get_serializer_class(self):
        """Return appropriate serializer."""
        if self.action == 'list':
            return ExamListSerializer
        elif self.action == 'create':
            return ExamCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return ExamUpdateSerializer
        return ExamDetailSerializer
    
    def get_permissions(self):
        """Set permissions based on action."""
        if self.action in ['list', 'retrieve']:
            return [IsAuthenticated()]
        return [IsAdminUser()]
    
    def create(self, request, *args, **kwargs):
        """Create exam with validation."""
        serializer = self.get_serializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Exam creation failed",
                errors=serializer.errors
            )
        
        exam = serializer.save()
        
        # Create analytics object
        ExamAnalytics.objects.create(exam=exam)
        
        detail_serializer = ExamDetailSerializer(exam, context={'request': request})
        
        return success_response(
            detail_serializer.data,
            "Exam created successfully",
            status_code=status.HTTP_201_CREATED
        )
    
    def update(self, request, *args, **kwargs):
        """Update exam."""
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
                "Exam update failed",
                errors=serializer.errors
            )
        
        exam = serializer.save()
        
        # Update published date if status changed to published
        if exam.status == 'published' and not exam.published_at:
            exam.published_at = timezone.now()
            exam.save()
        
        detail_serializer = ExamDetailSerializer(exam, context={'request': request})
        
        return success_response(
            detail_serializer.data,
            "Exam updated successfully"
        )
    
    @action(detail=True, methods=['post'])
    def publish(self, request, pk=None):
        """
        POST /exams/<id>/publish/
        
        Publish an exam.
        """
        exam = self.get_object()
        
        if exam.status == 'published':
            return error_response("Exam is already published")
        
        if exam.total_questions == 0:
            return error_response("Cannot publish exam without questions")
        
        exam.status = 'published'
        exam.published_at = timezone.now()
        exam.save()
        
        serializer = ExamDetailSerializer(exam, context={'request': request})
        
        return success_response(
            serializer.data,
            "Exam published successfully"
        )
    
    @action(detail=True, methods=['post'])
    def unpublish(self, request, pk=None):
        """
        POST /exams/<id>/unpublish/
        
        Unpublish an exam.
        """
        exam = self.get_object()
        
        if exam.status != 'published':
            return error_response("Exam is not published")
        
        # Check if there are active attempts
        active_attempts = ExamAttempt.objects.filter(
            exam=exam,
            status__in=['in_progress', 'paused']
        ).exists()
        
        if active_attempts:
            return error_response(
                "Cannot unpublish exam with active attempts"
            )
        
        exam.status = 'draft'
        exam.save()
        
        serializer = ExamDetailSerializer(exam, context={'request': request})
        
        return success_response(
            serializer.data,
            "Exam unpublished successfully"
        )
    
    @action(detail=True, methods=['post'])
    def duplicate(self, request, pk=None):
        """
        POST /exams/<id>/duplicate/
        
        Duplicate an exam with all questions.
        """
        original = self.get_object()
        
        with transaction.atomic():
            # Create duplicate exam
            duplicate = Exam.objects.create(
                title=f"{original.title} (Copy)",
                slug=f"{original.slug}-copy-{timezone.now().timestamp()}",
                description=original.description,
                category=original.category,
                exam_type=original.exam_type,
                difficulty=original.difficulty,
                status='draft',
                duration_minutes=original.duration_minutes,
                time_limit_per_question=original.time_limit_per_question,
                total_marks=original.total_marks,
                passing_marks=original.passing_marks,
                negative_marking=original.negative_marking,
                negative_marks_percentage=original.negative_marks_percentage,
                is_public=False,
                requires_enrollment=original.requires_enrollment,
                max_attempts=original.max_attempts,
                allow_resume=original.allow_resume,
                shuffle_questions=original.shuffle_questions,
                shuffle_choices=original.shuffle_choices,
                questions_per_page=original.questions_per_page,
                show_results_immediately=original.show_results_immediately,
                show_correct_answers=original.show_correct_answers,
                show_detailed_feedback=original.show_detailed_feedback,
                issue_certificate=original.issue_certificate,
                certificate_template=original.certificate_template,
                enable_proctoring=original.enable_proctoring,
                require_webcam=original.require_webcam,
                prevent_tab_switching=original.prevent_tab_switching,
                created_by=request.user,
                instructions=original.instructions,
                tags=original.tags
            )
            
            # Copy sections
            for section in original.sections.all():
                new_section = ExamSection.objects.create(
                    exam=duplicate,
                    title=section.title,
                    description=section.description,
                    order=section.order,
                    marks=section.marks,
                    time_limit_minutes=section.time_limit_minutes,
                    shuffle_questions=section.shuffle_questions
                )
                
                # Copy questions in this section
                for exam_question in section.questions.all():
                    ExamQuestion.objects.create(
                        exam=duplicate,
                        section=new_section,
                        question=exam_question.question,
                        order=exam_question.order,
                        marks=exam_question.marks,
                        is_mandatory=exam_question.is_mandatory
                    )
            
            # Copy questions not in sections
            for exam_question in original.exam_questions.filter(section__isnull=True):
                ExamQuestion.objects.create(
                    exam=duplicate,
                    section=None,
                    question=exam_question.question,
                    order=exam_question.order,
                    marks=exam_question.marks,
                    is_mandatory=exam_question.is_mandatory
                )
            
            # Update question count
            duplicate.total_questions = duplicate.exam_questions.count()
            duplicate.save()
            
            # Create analytics
            ExamAnalytics.objects.create(exam=duplicate)
        
        serializer = ExamDetailSerializer(duplicate, context={'request': request})
        
        return success_response(
            serializer.data,
            "Exam duplicated successfully",
            status_code=status.HTTP_201_CREATED
        )
    
    @action(detail=True, methods=['get'])
    def preview(self, request, pk=None):
        """
        GET /exams/<id>/preview/
        
        Preview exam (instructor view).
        """
        exam = self.get_object()
        
        serializer = ExamDetailSerializer(exam, context={'request': request})
        
        return success_response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def statistics(self, request, pk=None):
        """
        GET /exams/<id>/statistics/
        
        Get exam statistics.
        """
        exam = self.get_object()
        
        # Get or update analytics
        try:
            analytics = exam.analytics
            
            # Recalculate if older than 1 hour
            if (timezone.now() - analytics.last_calculated).seconds > 3600:
                self._update_exam_analytics(analytics)
        except ExamAnalytics.DoesNotExist:
            analytics = ExamAnalytics.objects.create(exam=exam)
            self._update_exam_analytics(analytics)
        
        from exam_management.serializers import ExamAnalyticsSerializer
        serializer = ExamAnalyticsSerializer(analytics)
        
        return success_response(serializer.data)
    
    def _update_exam_analytics(self, analytics):
        """Update exam analytics."""
        exam = analytics.exam
        
        # Count enrollments and attempts
        analytics.total_enrollments = exam.enrollments.count()
        analytics.total_attempts = exam.attempts.filter(status='completed').count()
        
        if analytics.total_attempts > 0:
            # Calculate completion rate
            started = exam.attempts.filter(status__in=['completed', 'in_progress']).count()
            analytics.completion_rate = (
                analytics.total_attempts / started * 100
            ) if started > 0 else 0
            
            # Score metrics
            completed_attempts = exam.attempts.filter(status='completed')
            
            scores = list(completed_attempts.values_list('score_percentage', flat=True))
            scores.sort()
            
            analytics.avg_score = sum(scores) / len(scores)
            analytics.median_score = scores[len(scores) // 2] if scores else 0
            analytics.highest_score = max(scores) if scores else 0
            analytics.lowest_score = min(scores) if scores else 0
            
            # Pass rate
            passed = completed_attempts.filter(passed=True).count()
            analytics.pass_rate = (passed / analytics.total_attempts * 100)
            
            # Time metrics
            times = list(completed_attempts.values_list('time_spent_seconds', flat=True))
            times.sort()
            
            analytics.avg_time_minutes = sum(times) / len(times) // 60 if times else 0
            analytics.median_time_minutes = times[len(times) // 2] // 60 if times else 0
            
            # Question analytics
            hardest = []
            easiest = []
            
            for eq in exam.exam_questions.all():
                if eq.times_answered > 10:  # Minimum sample size
                    success_rate = eq.times_correct / eq.times_answered
                    
                    if success_rate < 0.4:  # Less than 40% success
                        hardest.append(str(eq.question.id))
                    elif success_rate > 0.8:  # More than 80% success
                        easiest.append(str(eq.question.id))
            
            analytics.hardest_questions = hardest[:10]
            analytics.easiest_questions = easiest[:10]
        
        analytics.save()


# ==================== SECTIONS ====================

class ExamSectionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for exam sections.
    
    Manage sections within exams.
    """
    permission_classes = [IsAdminUser]
    
    def get_queryset(self):
        """Get sections for an exam."""
        exam_id = self.request.query_params.get('exam_id')
        if exam_id:
            return ExamSection.objects.filter(exam_id=exam_id).order_by('order')
        return ExamSection.objects.all()
    
    def get_serializer_class(self):
        """Return appropriate serializer."""
        if self.action == 'create':
            return ExamSectionCreateSerializer
        elif self.action == 'retrieve':
            return ExamSectionDetailSerializer
        return ExamSectionSerializer
    
    def create(self, request, *args, **kwargs):
        """Create section."""
        serializer = self.get_serializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Section creation failed",
                errors=serializer.errors
            )
        
        section = serializer.save()
        
        detail_serializer = ExamSectionDetailSerializer(section)
        
        return success_response(
            detail_serializer.data,
            "Section created successfully",
            status_code=status.HTTP_201_CREATED
        )
    
    @action(detail=True, methods=['post'])
    def reorder(self, request, pk=None):
        """
        POST /sections/<id>/reorder/
        
        Reorder section.
        """
        section = self.get_object()
        new_order = request.data.get('order')
        
        if new_order is None:
            return error_response("Order is required")
        
        section.order = new_order
        section.save()
        
        serializer = ExamSectionSerializer(section)
        
        return success_response(
            serializer.data,
            "Section reordered successfully"
        )


# ==================== QUESTIONS ====================

class ExamQuestionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for exam questions.
    
    Manage questions within exams.
    """
    serializer_class = ExamQuestionSerializer
    permission_classes = [IsAdminUser]
    
    def get_queryset(self):
        """Get questions for an exam."""
        exam_id = self.request.query_params.get('exam_id')
        section_id = self.request.query_params.get('section_id')
        
        qs = ExamQuestion.objects.select_related('question', 'exam', 'section')
        
        if exam_id:
            qs = qs.filter(exam_id=exam_id)
        if section_id:
            qs = qs.filter(section_id=section_id)
        
        return qs.order_by('section__order', 'order')
    
    def get_serializer_class(self):
        """Return appropriate serializer."""
        if self.action == 'create':
            return ExamQuestionCreateSerializer
        return ExamQuestionSerializer
    
    def create(self, request, *args, **kwargs):
        """Add question to exam."""
        serializer = self.get_serializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Question addition failed",
                errors=serializer.errors
            )
        
        exam_question = serializer.save()
        
        response_serializer = ExamQuestionSerializer(exam_question)
        
        return success_response(
            response_serializer.data,
            "Question added to exam successfully",
            status_code=status.HTTP_201_CREATED
        )
    
    @action(detail=False, methods=['post'])
    def bulk_add(self, request):
        """
        POST /exam-questions/bulk-add/
        
        Add multiple questions to exam at once.
        """
        serializer = BulkAddQuestionsSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Bulk add failed",
                errors=serializer.errors
            )
        
        exam_id = request.data.get('exam_id')
        question_ids = serializer.validated_data['question_ids']
        section_id = serializer.validated_data.get('section_id')
        marks_per_question = serializer.validated_data['marks_per_question']
        is_mandatory = serializer.validated_data['is_mandatory']
        
        try:
            exam = Exam.objects.get(id=exam_id)
        except Exam.DoesNotExist:
            return error_response("Exam not found")
        
        section = None
        if section_id:
            try:
                section = ExamSection.objects.get(id=section_id)
            except ExamSection.DoesNotExist:
                return error_response("Section not found")
        
        added = 0
        errors_list = []
        
        with transaction.atomic():
            # Get current max order
            max_order = exam.exam_questions.aggregate(
                Max('order')
            )['order__max'] or 0
            
            for question_id in question_ids:
                try:
                    question = Question.objects.get(id=question_id)
                    
                    # Check if already exists
                    if ExamQuestion.objects.filter(
                        exam=exam,
                        question=question
                    ).exists():
                        errors_list.append(f"Question {question_id} already in exam")
                        continue
                    
                    max_order += 1
                    
                    ExamQuestion.objects.create(
                        exam=exam,
                        section=section,
                        question=question,
                        order=max_order,
                        marks=marks_per_question,
                        is_mandatory=is_mandatory
                    )
                    
                    added += 1
                    
                except Question.DoesNotExist:
                    errors_list.append(f"Question {question_id} not found")
            
            # Update exam total questions
            exam.total_questions = exam.exam_questions.count()
            exam.save()
        
        return success_response(
            {
                'added': added,
                'errors': errors_list if errors_list else None
            },
            f"{added} questions added successfully"
        )
    


# ==================== CERTIFICATES ====================

class ExamCertificateViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for exam certificates.
    
    View and download certificates.
    """
    serializer_class = ExamCertificateSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Get certificates based on user role."""
        user = self.request.user
        
        if user.is_staff:
            return ExamCertificate.objects.select_related(
                'student', 'exam', 'attempt'
            ).all()
        else:
            return ExamCertificate.objects.filter(
                student=user,
                is_valid=True
            ).select_related('exam', 'attempt')
    
    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        """
        GET /certificates/<id>/download/
        
        Download certificate PDF.
        """
        certificate = self.get_object()
        
        if certificate.student != request.user and not request.user.is_staff:
            return error_response(
                "Permission denied",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        if not certificate.is_valid:
            return error_response("Certificate has been revoked")
        
        # TODO: Generate/return PDF certificate
        # For now, return certificate data
        serializer = self.get_serializer(certificate)
        return success_response(serializer.data)
    
    @action(detail=False, methods=['post'], permission_classes=[AllowAny])
    def verify(self, request):
        """
        POST /certificates/verify/
        
        Verify a certificate.
        """
        serializer = VerifyCertificateSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Verification failed",
                errors=serializer.errors
            )
        
        cert_number = serializer.validated_data['certificate_number']
        verification_code = serializer.validated_data['verification_code']
        
        try:
            certificate = ExamCertificate.objects.get(
                certificate_number=cert_number,
                verification_code=verification_code
            )
            
            if not certificate.is_valid:
                return success_response({
                    'valid': False,
                    'message': 'Certificate has been revoked',
                    'revoked_at': certificate.revoked_at,
                    'revocation_reason': certificate.revocation_reason
                })
            
            response_serializer = ExamCertificateSerializer(certificate)
            
            return success_response({
                'valid': True,
                'certificate': response_serializer.data
            })
            
        except ExamCertificate.DoesNotExist:
            return success_response({
                'valid': False,
                'message': 'Certificate not found'
            })


# ==================== ANALYTICS ====================

class ExamAnalyticsAPIView(views.APIView):
    """
    Comprehensive exam analytics.
    """
    permission_classes = [IsAdminUser]
    
    def get(self, request, exam_id):
        """
        GET /api/v1/exams/<exam_id>/analytics/
        
        Get detailed analytics for an exam.
        """
        try:
            exam = Exam.objects.get(id=exam_id)
        except Exam.DoesNotExist:
            return error_response("Exam not found", status_code=status.HTTP_404_NOT_FOUND)
        
        # Get or create analytics
        analytics, created = ExamAnalytics.objects.get_or_create(exam=exam)
        
        # Force recalculation if requested
        if request.query_params.get('refresh', '').lower() == 'true':
            self._recalculate_analytics(analytics)
        
        serializer = ExamAnalyticsSerializer(analytics)
        
        return success_response(serializer.data)
    
    def _recalculate_analytics(self, analytics):
        """Recalculate exam analytics."""
        # Implementation from ExamViewSet._update_exam_analytics
        exam = analytics.exam
        
        analytics.total_enrollments = exam.enrollments.count()
        analytics.total_attempts = exam.attempts.filter(status='completed').count()
        
        if analytics.total_attempts > 0:
            completed = exam.attempts.filter(status='completed')
            
            scores = list(completed.values_list('score_percentage', flat=True))
            scores.sort()
            
            analytics.avg_score = sum(scores) / len(scores) if scores else 0
            analytics.median_score = scores[len(scores) // 2] if scores else 0
            analytics.highest_score = max(scores) if scores else 0
            analytics.lowest_score = min(scores) if scores else 0
            
            passed = completed.filter(passed=True).count()
            analytics.pass_rate = (passed / analytics.total_attempts * 100)
            
            times = list(completed.values_list('time_spent_seconds', flat=True))
            analytics.avg_time_minutes = sum(times) / len(times) // 60 if times else 0
        
        analytics.save()


# ==================== FEEDBACK ====================

class ExamFeedbackViewSet(viewsets.ModelViewSet):
    """
    ViewSet for exam feedback.
    
    Collect and view student feedback.
    """
    serializer_class = ExamFeedbackSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Get feedback based on user role."""
        user = self.request.user
        
        if user.is_staff:
            return ExamFeedback.objects.select_related(
                'student', 'exam', 'attempt'
            ).all()
        else:
            return ExamFeedback.objects.filter(
                student=user
            ).select_related('exam')
    
    @action(detail=False, methods=['post'])
    def submit(self, request):
        """
        POST /feedback/submit/
        
        Submit feedback for an exam.
        """
        serializer = SubmitFeedbackSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Feedback submission failed",
                errors=serializer.errors
            )
        
        attempt_id = serializer.validated_data['attempt_id']
        
        try:
            attempt = ExamAttempt.objects.get(
                id=attempt_id,
                student=request.user,
                status='completed'
            )
        except ExamAttempt.DoesNotExist:
            return error_response("Attempt not found or not completed")
        
        # Check if feedback already exists
        if hasattr(attempt, 'student_feedback'):
            return error_response("Feedback already submitted for this attempt")
        
        # Create feedback
        feedback = ExamFeedback.objects.create(
            attempt=attempt,
            exam=attempt.exam,
            student=request.user,
            difficulty_rating=serializer.validated_data['difficulty_rating'],
            clarity_rating=serializer.validated_data['clarity_rating'],
            relevance_rating=serializer.validated_data['relevance_rating'],
            overall_rating=serializer.validated_data['overall_rating'],
            comments=serializer.validated_data.get('comments', ''),
            suggestions=serializer.validated_data.get('suggestions', ''),
            would_recommend=serializer.validated_data.get('would_recommend', True)
        )
        
        response_serializer = ExamFeedbackSerializer(feedback)
        
        return success_response(
            response_serializer.data,
            "Feedback submitted successfully",
            status_code=status.HTTP_201_CREATED
        )


# ==================== REPORTS ====================

class ExamReportAPIView(views.APIView):
    """
    Comprehensive exam reports.
    """
    permission_classes = [IsAdminUser]
    
    def get(self, request, exam_id):
        """
        GET /api/v1/exams/<exam_id>/report/
        
        Get comprehensive exam report.
        """
        try:
            exam = Exam.objects.get(id=exam_id)
        except Exam.DoesNotExist:
            return error_response("Exam not found", status_code=status.HTTP_404_NOT_FOUND)
        
        # Gather report data
        enrollments = exam.enrollments.count()
        attempts = exam.attempts.all()
        completed = attempts.filter(status='completed')
        
        # Top performers
        top_performers = completed.order_by('-score_percentage')[:10]
        top_performers_data = [{
            'student': a.student.username,
            'score': float(a.score_percentage),
            'time_taken': a.time_spent_seconds // 60,
            'attempt_date': a.submitted_at
        } for a in top_performers]
        
        # Difficult questions
        difficult_questions = exam.exam_questions.filter(
            times_answered__gte=10
        ).order_by('difficulty_score')[:10]
        
        difficult_questions_data = [{
            'question_id': str(q.question.id),
            'question_text': q.question.text[:100],
            'success_rate': round(q.times_correct / q.times_answered * 100, 2) if q.times_answered > 0 else 0,
            'times_answered': q.times_answered
        } for q in difficult_questions]
        
        report = {
            'exam_id': str(exam.id),
            'exam_title': exam.title,
            'total_enrollments': enrollments,
            'total_attempts': attempts.count(),
            'completed_attempts': completed.count(),
            'avg_score': float(completed.aggregate(Avg('score_percentage'))['score_percentage__avg'] or 0),
            'pass_rate': float(exam.pass_rate),
            'avg_time_minutes': int(completed.aggregate(Avg('time_spent_seconds'))['time_spent_seconds__avg'] or 0) // 60,
            'top_performers': top_performers_data,
            'difficult_questions': difficult_questions_data
        }
        
        serializer = ExamReportSerializer(report)
        
        return success_response(serializer.data)


class StudentReportAPIView(views.APIView):
    """
    Individual student performance report.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """
        GET /api/v1/exams/student-report/
        
        Get performance report for current student.
        """
        student = request.user
        
        # Get all attempts
        attempts = ExamAttempt.objects.filter(
            student=student,
            status='completed'
        ).select_related('exam')
        
        total_exams = attempts.values('exam').distinct().count()
        exams_passed = attempts.filter(passed=True).values('exam').distinct().count()
        
        avg_score = attempts.aggregate(Avg('score_percentage'))['score_percentage__avg'] or 0
        total_time = attempts.aggregate(Sum('time_spent_seconds'))['time_spent_seconds__sum'] or 0
        
        # Recent attempts
        recent = attempts.order_by('-submitted_at')[:10]
        recent_data = [{
            'exam_title': a.exam.title,
            'score': float(a.score_percentage),
            'passed': a.passed,
            'date': a.submitted_at
        } for a in recent]
        
        report = {
            'student_id': str(student.id),
            'student_name': student.username,
            'total_exams_attempted': total_exams,
            'exams_passed': exams_passed,
            'avg_score': float(avg_score),
            'total_study_time_hours': float(total_time / 3600),
            'strongest_categories': [],  # TODO: Implement
            'weakest_categories': [],    # TODO: Implement
            'recent_attempts': recent_data
        }
        
        serializer = StudentReportSerializer(report)
        
        return success_response(serializer.data)


# ==================== LEADERBOARD ====================

class LeaderboardAPIView(views.APIView):
    """
    Exam leaderboard.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, exam_id):
        """
        GET /api/v1/exams/<exam_id>/leaderboard/
        
        Get leaderboard for an exam.
        """
        try:
            exam = Exam.objects.get(id=exam_id)
        except Exam.DoesNotExist:
            return error_response("Exam not found", status_code=status.HTTP_404_NOT_FOUND)
        
        # Get top attempts
        attempts = ExamAttempt.objects.filter(
            exam=exam,
            status='completed'
        ).select_related('student').order_by(
            '-score_percentage',
            'time_spent_seconds'
        )[:50]
        
        leaderboard = []
        for rank, attempt in enumerate(attempts, 1):
            leaderboard.append({
                'rank': rank,
                'student_id': str(attempt.student.id),
                'student_name': attempt.student.username,
                'score': float(attempt.score_percentage),
                'time_taken_minutes': attempt.time_spent_seconds // 60,
                'attempt_date': attempt.submitted_at
            })
        
        serializer = LeaderboardSerializer(leaderboard, many=True)
        
        return success_response({
            'leaderboard': serializer.data,
            'total_participants': ExamAttempt.objects.filter(
                exam=exam,
                status='completed'
            ).values('student').distinct().count()
        })


# ==================== STATISTICS ====================

class ExamStatisticsAPIView(views.APIView):
    """
    Overall exam statistics.
    """
    permission_classes = [IsAdminUser]
    
    def get(self, request):
        """
        GET /api/v1/exams/statistics/
        
        Get overall exam statistics.
        """
        # Check cache
        cache_key = 'exam_statistics'
        cached = cache.get(cache_key)
        
        if cached and not request.query_params.get('refresh'):
            return success_response(cached)
        
        # Calculate statistics
        total_exams = Exam.objects.count()
        published = Exam.objects.filter(status='published').count()
        active = Exam.objects.filter(
            status='published',
            start_date__lte=timezone.now(),
            end_date__gte=timezone.now()
        ).count()
        
        total_students = ExamEnrollment.objects.values('student').distinct().count()
        total_attempts = ExamAttempt.objects.filter(status='completed').count()
        
        avg_pass_rate = Exam.objects.aggregate(Avg('pass_rate'))['pass_rate__avg'] or 0
        
        # Popular categories
        popular = Exam.objects.values(
            'category__name'
        ).annotate(
            count=Count('id')
        ).order_by('-count')[:5]
        
        popular_categories = [
            {'category': p['category__name'], 'count': p['count']}
            for p in popular
        ]
        
        # Recent activity
        recent = ExamAttempt.objects.filter(
            status='completed',
            submitted_at__gte=timezone.now() - timedelta(days=7)
        ).count()
        
        stats = {
            'total_exams': total_exams,
            'published_exams': published,
            'active_exams': active,
            'total_students': total_students,
            'total_attempts': total_attempts,
            'avg_pass_rate': float(avg_pass_rate),
            'popular_categories': popular_categories,
            'recent_activity': [{'attempts_last_7_days': recent}]
        }
        
        serializer = ExamStatisticsSerializer(stats)
        
        # Cache for 10 minutes
        cache.set(cache_key, serializer.data, 600)
        
        return success_response(serializer.data)


class DashboardStatsAPIView(views.APIView):
    """
    Dashboard statistics for instructors.
    """
    permission_classes = [IsAdminUser]
    
    def get(self, request):
        """
        GET /api/v1/exams/dashboard-stats/
        
        Get dashboard statistics.
        """
        user = request.user
        
        # Exams created by user
        user_exams = Exam.objects.filter(created_by=user)
        total_created = user_exams.count()
        
        # Enrollments in user's exams
        total_enrollments = ExamEnrollment.objects.filter(
            exam__created_by=user
        ).count()
        
        # Attempts today
        today_start = timezone.now().replace(hour=0, minute=0, second=0)
        attempts_today = ExamAttempt.objects.filter(
            exam__created_by=user,
            started_at__gte=today_start
        ).count()
        
        # Average score
        avg_score = ExamAttempt.objects.filter(
            exam__created_by=user,
            status='completed'
        ).aggregate(Avg('score_percentage'))['score_percentage__avg'] or 0
        
        # Pending gradings
        from exam_management.models import ExamAnswer
        pending = ExamAnswer.objects.filter(
            manually_graded=False,
            exam_question__question__type='essay',
            attempt__exam__created_by=user,
            attempt__status='completed'
        ).exclude(answer_text='').count()
        
        # Recent feedback
        recent_feedback = ExamFeedback.objects.filter(
            exam__created_by=user
        ).order_by('-created_at')[:5]
        
        feedback_data = [{
            'exam': f.exam.title,
            'student': f.student.username,
            'rating': f.overall_rating,
            'comments': f.comments[:100] if f.comments else '',
            'date': f.created_at
        } for f in recent_feedback]
        
        stats = {
            'total_exams_created': total_created,
            'total_enrollments': total_enrollments,
            'total_attempts_today': attempts_today,
            'avg_exam_score': float(avg_score),
            'pending_gradings': pending,
            'recent_feedback': feedback_data
        }
        
        serializer = DashboardStatsSerializer(stats)
        
        return success_response(serializer.data)


# ==================== EXPORT ====================

class ExportExamDataAPIView(views.APIView):
    """
    Export exam data to CSV.
    """
    permission_classes = [IsAdminUser]
    
    def get(self, request, exam_id):
        """
        GET /api/v1/exams/<exam_id>/export/
        
        Export exam attempts to CSV.
        """
        try:
            exam = Exam.objects.get(id=exam_id)
        except Exam.DoesNotExist:
            return error_response("Exam not found", status_code=status.HTTP_404_NOT_FOUND)
        
        # Create CSV
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Header
        writer.writerow([
            'Student ID', 'Student Name', 'Attempt Number', 'Status',
            'Started At', 'Submitted At', 'Time Taken (minutes)',
            'Score (%)', 'Passed', 'Total Questions', 'Answered',
            'Correct', 'Wrong', 'Skipped'
        ])
        
        # Data
        attempts = ExamAttempt.objects.filter(
            exam=exam
        ).select_related('student')
        
        for attempt in attempts:
            writer.writerow([
                str(attempt.student.id),
                attempt.student.username,
                attempt.attempt_number,
                attempt.status,
                attempt.started_at,
                attempt.submitted_at,
                attempt.time_spent_seconds // 60,
                float(attempt.score_percentage),
                attempt.passed,
                attempt.total_questions,
                attempt.answered_questions,
                attempt.correct_answers,
                attempt.wrong_answers,
                attempt.skipped_questions
            ])
        
        # Return CSV
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="exam_{exam.slug}_attempts.csv"'
        
        return response


# ==================== HEALTH CHECK ====================

class HealthCheckAPIView(views.APIView):
    """
    System health check.
    """
    permission_classes = [AllowAny]
    
    def get(self, request):
        """
        GET /api/v1/exams/health/
        
        Check system health.
        """
        try:
            # Check database
            exam_count = Exam.objects.count()
            
            # Check cache
            cache.set('health_check', 'ok', 10)
            cache_ok = cache.get('health_check') == 'ok'
            
            health = {
                'status': 'healthy',
                'database': 'ok',
                'cache': 'ok' if cache_ok else 'degraded',
                'exam_count': exam_count,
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
        

class ExamEnrollmentViewSet(viewsets.ModelViewSet):
    """
    ViewSet for exam enrollments.
    
    Manage student enrollments in exams.
    """
    serializer_class = ExamEnrollmentSerializer
    permission_classes = [IsAdminUser]
    
    def get_queryset(self):
        """Get enrollments."""
        exam_id = self.request.query_params.get('exam_id')
        if exam_id:
            return ExamEnrollment.objects.filter(exam_id=exam_id).select_related('student', 'exam')
        return ExamEnrollment.objects.all().select_related('student', 'exam')
    

class ExamAttemptViewSet(viewsets.ModelViewSet):
    """
    ViewSet for exam attempts.
    
    Manage exam attempts.
    """
    serializer_class = ExamAttemptSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Get attempts based on user role."""
        user = self.request.user
        
        if user.is_staff:
            return ExamAttempt.objects.select_related('student', 'exam').all()
        else:
            return ExamAttempt.objects.filter(
                student=user
            ).select_related('exam')
        

class ExamAnswerAPIView(views.APIView):
    """
    API view for exam answers.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, attempt_id):
        """
        GET /api/v1/exam-answers/<attempt_id>/
        
        Get answers for a specific exam attempt.
        """
        try:
            attempt = ExamAttempt.objects.get(id=attempt_id, student=request.user)
        except ExamAttempt.DoesNotExist:
            return error_response("Attempt not found", status_code=status.HTTP_404_NOT_FOUND)
        
        answers = attempt.answers.select_related('exam_question', 'question').all()
        
        data = []
        for answer in answers:
            data.append({
                'question_id': str(answer.exam_question.question.id),
                'question_text': answer.exam_question.question.text,
                'given_answer': answer.answer_text,
                'is_correct': answer.is_correct,
                'marks_obtained': float(answer.marks_obtained)
            })
        
        return success_response({
            'attempt_id': str(attempt.id),
            'exam_title': attempt.exam.title,
            'answers': data
        })
    def post(self, request, attempt_id):
        """
        POST /api/v1/exam-answers/<attempt_id>/
        Submit or update answers for a specific exam attempt.
        """
        try:
            attempt = ExamAttempt.objects.get(id=attempt_id, student=request.user)
        except ExamAttempt.DoesNotExist:
            return error_response("Attempt not found", status_code=status.HTTP_404_NOT_FOUND)
        
        answers_data = request.data.get('answers', [])
        
        if not isinstance(answers_data, list) or not answers_data:
            return error_response("Answers data must be a non-empty list")
        
        updated = 0
        created = 0
        errors_list = []
        
        with transaction.atomic():
            for ans in answers_data:
                question_id = ans.get('question_id')
                answer_text = ans.get('answer_text', '')
                
                if not question_id:
                    errors_list.append("Question ID is required for each answer")
                    continue
                
                try:
                    exam_question = ExamQuestion.objects.get(
                        exam=attempt.exam,
                        question_id=question_id
                    )
                    
                    exam_answer, created_flag = attempt.answers.update_or_create(
                        exam_question=exam_question,
                        defaults={'answer_text': answer_text}
                    )
                    
                    if created_flag:
                        created += 1
                    else:
                        updated += 1
                    
                except ExamQuestion.DoesNotExist:
                    errors_list.append(f"Question {question_id} not part of this exam")
        
        return success_response({
            'created': created,
            'updated': updated,
            'errors': errors_list if errors_list else None
        }, "Answers processed successfully")


class ManualGradingAPIView(views.APIView):
    """
    API view for manual grading of exam answers.
    """
    permission_classes = [IsAdminUser]
    
    def post(self, request, answer_id):
        """
        POST /api/v1/manual-grading/<answer_id>/
        
        Manually grade an exam answer.
        """
        try:
            answer = ExamAnswer.objects.select_related(
                'exam_question', 'attempt', 'attempt__exam'
            ).get(id=answer_id)
        except ExamAnswer.DoesNotExist:
            return error_response("Answer not found", status_code=status.HTTP_404_NOT_FOUND)
        
        marks_obtained = request.data.get('marks_obtained')
        
        if marks_obtained is None:
            return error_response("Marks obtained is required")
        
        try:
            marks_obtained = float(marks_obtained)
        except ValueError:
            return error_response("Marks obtained must be a number")
        
        max_marks = answer.exam_question.marks
        
        if marks_obtained < 0 or marks_obtained > max_marks:
            return error_response(f"Marks must be between 0 and {max_marks}")
        
        # Update answer
        answer.marks_obtained = marks_obtained
        answer.manually_graded = True
        answer.save()
        
        # Recalculate attempt score
        attempt = answer.attempt
        total_marks = attempt.answers.aggregate(
            total=Sum('marks_obtained')
        )['total'] or 0
        
        attempt.score_percentage = (total_marks / attempt.exam.total_marks) * 100 if attempt.exam.total_marks > 0 else 0
        attempt.save()
        
        return success_response({
            'answer_id': str(answer.id),
            'marks_obtained': float(answer.marks_obtained),
            'attempt_score_percentage': float(attempt.score_percentage)
        }, "Answer graded successfully")
    def put(self, request, answer_id):
        """ 
        PUT /api/v1/manual-grading/<answer_id>/
        Update manual grading of an exam answer.
        """
        try:
            answer = ExamAnswer.objects.select_related(
                'exam_question', 'attempt', 'attempt__exam'
            ).get(id=answer_id)
        except ExamAnswer.DoesNotExist:
            return error_response("Answer not found", status_code=status.HTTP_404_NOT_FOUND)
        
        marks_obtained = request.data.get('marks_obtained')
        
        if marks_obtained is None:
            return error_response("Marks obtained is required")
        
        try:
            marks_obtained = float(marks_obtained)
        except ValueError:
            return error_response("Marks obtained must be a number")
        
        max_marks = answer.exam_question.marks
        
        if marks_obtained < 0 or marks_obtained > max_marks:
            return error_response(f"Marks must be between 0 and {max_marks}")
        
        # Update answer
        answer.marks_obtained = marks_obtained
        answer.save()
        
        # Recalculate attempt score
        attempt = answer.attempt
        total_marks = attempt.answers.aggregate(
            total=Sum('marks_obtained')
        )['total'] or 0
        
        attempt.score_percentage = (total_marks / attempt.exam.total_marks) * 100 if attempt.exam.total_marks > 0 else 0
        attempt.save()
        
        return success_response({
            'answer_id': str(answer.id),
            'marks_obtained': float(answer.marks_obtained),
            'attempt_score_percentage': float(attempt.score_percentage)
        }, "Answer grading updated successfully")
    



# ==================== PAGINATION ====================

class StandardPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


# ==================== UTILITY FUNCTIONS ====================

def success_response(data=None, message="Success", status_code=status.HTTP_200_OK):
    response_data = {'success': True, 'message': message}
    if data is not None:
        response_data['data'] = data
    return Response(response_data, status=status_code)


def error_response(message="Error", errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    response_data = {'success': False, 'message': message}
    if errors:
        response_data['errors'] = errors
    return Response(response_data, status=status_code)


# ==================== EXAM LIST & DETAIL ====================

class ExamListView(generics.ListAPIView):
    """GET /exams/ - List all available exams"""
    serializer_class = ExamListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['category', 'exam_type', 'difficulty', 'status']
    search_fields = ['title', 'description']
    ordering_fields = ['created_at', 'title', 'start_date']
    
    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Exam.objects.all().select_related('category', 'created_by')
        return Exam.objects.filter(
            Q(status__in=['published', 'active']) &
            (Q(is_public=True) | Q(enrollments__student=user))
        ).select_related('category', 'created_by').distinct()


class ExamDetailView(generics.RetrieveAPIView):
    """GET /exams/<uuid:pk>/ - Get exam details"""
    serializer_class = ExamDetailSerializer
    permission_classes = [IsAuthenticated]
    queryset = Exam.objects.all()


# ==================== EXAM LIFECYCLE ====================

class StartExamView(views.APIView):
    """POST /exams/<uuid:exam_id>/start/ - Start a new exam attempt"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, exam_id):
        try:
            exam = Exam.objects.get(id=exam_id)
        except Exam.DoesNotExist:
            return error_response("Exam not found", status_code=status.HTTP_404_NOT_FOUND)
        
        # Check if exam is available
        if not exam.is_available():
            return error_response("Exam is not currently available")
        
        # Get or create enrollment
        enrollment, created = ExamEnrollment.objects.get_or_create(
            exam=exam,
            student=request.user,
            defaults={'status': 'enrolled'}
        )
        
        # Check if can attempt
        if not enrollment.can_attempt():
            return error_response(f"Maximum attempts ({exam.max_attempts}) reached")
        
        # Check for existing in-progress attempt
        existing = ExamAttempt.objects.filter(
            enrollment=enrollment,
            status__in=['in_progress', 'paused']
        ).first()
        
        if existing:
            serializer = ExamAttemptSerializer(existing)
            return success_response(serializer.data, "Resume existing attempt")
        
        # Create new attempt
        with transaction.atomic():
            attempt = ExamAttempt.objects.create(
                enrollment=enrollment,
                exam=exam,
                student=request.user,
                attempt_number=enrollment.attempts_used + 1,
                status='in_progress',
                started_at=timezone.now(),
                total_questions=exam.total_questions
            )
            
            enrollment.attempts_used += 1
            enrollment.status = 'in_progress'
            if not enrollment.started_at:
                enrollment.started_at = timezone.now()
            enrollment.save()
        
        serializer = ExamAttemptSerializer(attempt)
        return success_response(
            serializer.data,
            "Exam started successfully",
            status_code=status.HTTP_201_CREATED
        )


class SubmitExamView(views.APIView):
    """POST /exams/<uuid:exam_id>/submit/ - Submit exam attempt"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, exam_id):
        attempt_id = request.data.get('attempt_id')
        
        if not attempt_id:
            return error_response("attempt_id is required")
        
        try:
            attempt = ExamAttempt.objects.get(
                id=attempt_id,
                exam_id=exam_id,
                student=request.user,
                status__in=['in_progress', 'paused']
            )
        except ExamAttempt.DoesNotExist:
            return error_response("Attempt not found or already submitted")
        
        with transaction.atomic():
            attempt.status = 'submitted'
            attempt.submitted_at = timezone.now()
            
            if attempt.started_at:
                attempt.time_spent_seconds = int(
                    (attempt.submitted_at - attempt.started_at).total_seconds()
                )
            
            # Calculate score
            attempt.calculate_score()
            
            # Update enrollment
            enrollment = attempt.enrollment
            enrollment.status = 'completed'
            enrollment.completed_at = timezone.now()
            
            if not enrollment.best_score or attempt.score_percentage > enrollment.best_score:
                enrollment.best_score = attempt.score_percentage
            
            enrollment.save()
            
            # Generate certificate if passed
            if attempt.passed and attempt.exam.issue_certificate:
                from exam_management.models import ExamCertificate
                import secrets
                
                ExamCertificate.objects.create(
                    attempt=attempt,
                    student=request.user,
                    exam=attempt.exam,
                    certificate_number=f"CERT-{secrets.token_hex(5).upper()}",
                    verification_code=secrets.token_hex(4).upper()
                )
        
        serializer = ExamAttemptSerializer(attempt)
        return success_response(serializer.data, "Exam submitted successfully")


class ExamPreviewView(views.APIView):
    """GET /exams/<uuid:exam_id>/preview/ - Preview exam (instructors only)"""
    permission_classes = [IsAdminUser]
    
    def get(self, request, exam_id):
        exam = get_object_or_404(Exam, id=exam_id)
        serializer = ExamDetailSerializer(exam, context={'request': request})
        return success_response(serializer.data)


class ExamQuestionsView(views.APIView):
    """GET /exams/<uuid:exam_id>/questions/ - Get exam questions for an attempt"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, exam_id):
        attempt_id = request.query_params.get('attempt_id')
        
        if not attempt_id:
            return error_response("attempt_id query parameter is required")
        
        try:
            attempt = ExamAttempt.objects.get(
                id=attempt_id,
                exam_id=exam_id,
                student=request.user
            )
        except ExamAttempt.DoesNotExist:
            return error_response("Attempt not found")
        
        questions = ExamQuestion.objects.filter(
            exam_id=exam_id
        ).select_related('question', 'section').order_by('section__order', 'order')
        
        serializer = ExamQuestionSerializer(questions, many=True)
        return success_response(serializer.data)


# ==================== EXAM DISCOVERY ====================

class AvailableExamsView(generics.ListAPIView):
    """GET /exams/available/ - List available exams"""
    serializer_class = ExamListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    
    def get_queryset(self):
        now = timezone.now()
        return Exam.objects.filter(
            status='published',
            start_date__lte=now,
            end_date__gte=now
        ).select_related('category')


class UpcomingExamsView(generics.ListAPIView):
    """GET /exams/upcoming/ - List upcoming exams"""
    serializer_class = ExamListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    
    def get_queryset(self):
        return Exam.objects.filter(
            status='published',
            start_date__gt=timezone.now()
        ).select_related('category').order_by('start_date')


class CompletedExamsView(generics.ListAPIView):
    """GET /exams/completed/ - List user's completed exams"""
    serializer_class = ExamListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    
    def get_queryset(self):
        return Exam.objects.filter(
            enrollments__student=self.request.user,
            enrollments__status='completed'
        ).select_related('category').distinct()


class InProgressExamsView(generics.ListAPIView):
    """GET /exams/in-progress/ - List user's in-progress exams"""
    serializer_class = ExamListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    
    def get_queryset(self):
        return Exam.objects.filter(
            enrollments__student=self.request.user,
            enrollments__status='in_progress'
        ).select_related('category').distinct()


# ==================== EXAM CATEGORIES ====================

class FeaturedExamsView(generics.ListAPIView):
    """GET /exams/featured/ - List featured exams"""
    serializer_class = ExamListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    
    def get_queryset(self):
        # Featured = high enrollment or high pass rate
        return Exam.objects.filter(
            status='published'
        ).annotate(
            enrollment_count=Count('enrollments')
        ).order_by('-enrollment_count', '-pass_rate')[:20]


class PopularExamsView(generics.ListAPIView):
    """GET /exams/popular/ - List popular exams"""
    serializer_class = ExamListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    
    def get_queryset(self):
        return Exam.objects.filter(
            status='published'
        ).order_by('-total_attempts')[:20]


class ExamsByCategoryView(generics.ListAPIView):
    """GET /exams/by-category/<uuid:category_id>/ - List exams by category"""
    serializer_class = ExamListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    
    def get_queryset(self):
        category_id = self.kwargs.get('category_id')
        return Exam.objects.filter(
            category_id=category_id,
            status='published'
        ).select_related('category')


class ExamsByDifficultyView(generics.ListAPIView):
    """GET /exams/by-difficulty/<str:difficulty>/ - List exams by difficulty"""
    serializer_class = ExamListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    
    def get_queryset(self):
        difficulty = self.kwargs.get('difficulty')
        return Exam.objects.filter(
            difficulty=difficulty,
            status='published'
        ).select_related('category')


# ==================== EXAM ANALYTICS ====================

class ExamAnalyticsView(views.APIView):
    """GET /exams/<uuid:exam_id>/analytics/ - Get exam analytics"""
    permission_classes = [IsAdminUser]
    
    def get(self, request, exam_id):
        exam = get_object_or_404(Exam, id=exam_id)
        analytics, _ = ExamAnalytics.objects.get_or_create(exam=exam)
        serializer = ExamAnalyticsSerializer(analytics)
        return success_response(serializer.data)


class ExamStatisticsView(views.APIView):
    """GET /exams/<uuid:exam_id>/statistics/ - Get exam statistics"""
    permission_classes = [IsAdminUser]
    
    def get(self, request, exam_id):
        exam = get_object_or_404(Exam, id=exam_id)
        
        stats = {
            'total_enrollments': exam.enrollments.count(),
            'total_attempts': exam.attempts.count(),
            'completed_attempts': exam.attempts.filter(status='completed').count(),
            'avg_score': float(exam.avg_score),
            'pass_rate': float(exam.pass_rate),
            'total_questions': exam.total_questions
        }
        
        return success_response(stats)


# ==================== PLACEHOLDERS FOR REMAINING ENDPOINTS ====================
# These need to be implemented based on your requirements

class MyAttemptsView(generics.ListAPIView):
    """GET /attempts/ - List user's attempts"""
    serializer_class = ExamAttemptSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    
    def get_queryset(self):
        return ExamAttempt.objects.filter(
            student=self.request.user
        ).select_related('exam').order_by('-created_at')


class AttemptDetailView(generics.RetrieveAPIView):
    """GET /attempts/<uuid:pk>/ - Get attempt details"""
    serializer_class = ExamAttemptSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return ExamAttempt.objects.filter(student=self.request.user)


class ResumeAttemptView(views.APIView):
    """POST /attempts/<uuid:attempt_id>/resume/ - Resume paused attempt"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, attempt_id):
        try:
            attempt = ExamAttempt.objects.get(
                id=attempt_id,
                student=request.user,
                status='paused'
            )
        except ExamAttempt.DoesNotExist:
            return error_response("Paused attempt not found")
        
        attempt.status = 'in_progress'
        attempt.save()
        
        serializer = ExamAttemptSerializer(attempt)
        return success_response(serializer.data, "Attempt resumed")


class PauseAttemptView(views.APIView):
    """POST /attempts/<uuid:attempt_id>/pause/ - Pause attempt"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, attempt_id):
        try:
            attempt = ExamAttempt.objects.get(
                id=attempt_id,
                student=request.user,
                status='in_progress'
            )
        except ExamAttempt.DoesNotExist:
            return error_response("In-progress attempt not found")
        
        if not attempt.exam.allow_resume:
            return error_response("This exam does not allow pausing")
        
        attempt.status = 'paused'
        attempt.paused_at = timezone.now()
        attempt.save()
        
        serializer = ExamAttemptSerializer(attempt)
        return success_response(serializer.data, "Attempt paused")


class AbandonAttemptView(views.APIView):
    """POST /attempts/<uuid:attempt_id>/abandon/ - Abandon attempt"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, attempt_id):
        try:
            attempt = ExamAttempt.objects.get(
                id=attempt_id,
                student=request.user,
                status__in=['in_progress', 'paused']
            )
        except ExamAttempt.DoesNotExist:
            return error_response("Attempt not found")
        
        attempt.status = 'abandoned'
        attempt.save()
        
        return success_response(None, "Attempt abandoned")


class SubmitAnswersView(views.APIView):
    """POST /attempts/<uuid:attempt_id>/answers/ - Submit multiple answers"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, attempt_id):
        # Implementation similar to ExamAnswerAPIView
        return error_response("Not implemented yet", status_code=status.HTTP_501_NOT_IMPLEMENTED)


class SubmitSingleAnswerView(views.APIView):
    """POST /attempts/<uuid:attempt_id>/answer/<uuid:question_id>/ - Submit single answer"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, attempt_id, question_id):
        return error_response("Not implemented yet", status_code=status.HTTP_501_NOT_IMPLEMENTED)


class SaveProgressView(views.APIView):
    """POST /attempts/<uuid:attempt_id>/save-progress/ - Save progress"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, attempt_id):
        return error_response("Not implemented yet", status_code=status.HTTP_501_NOT_IMPLEMENTED)


class ReviewAttemptView(views.APIView):
    """GET /attempts/<uuid:attempt_id>/review/ - Review attempt"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, attempt_id):
        return error_response("Not implemented yet", status_code=status.HTTP_501_NOT_IMPLEMENTED)


class AttemptFeedbackView(views.APIView):
    """GET /attempts/<uuid:attempt_id>/feedback/ - Get attempt feedback"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, attempt_id):
        return error_response("Not implemented yet", status_code=status.HTTP_501_NOT_IMPLEMENTED)


# ==================== STUB VIEWS (Implement as needed) ====================

class MyResultsView(generics.ListAPIView):
    serializer_class = ExamAttemptSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return ExamAttempt.objects.filter(
            student=self.request.user,
            status='completed'
        ).select_related('exam')


class ResultDetailView(generics.RetrieveAPIView):
    serializer_class = ExamAttemptSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return ExamAttempt.objects.filter(
            student=self.request.user,
            status='completed'
        )


class ReviewResultView(views.APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request, result_id):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)


class GenerateCertificateView(views.APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request, result_id):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)


class ShareResultView(views.APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request, result_id):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)


class ExportResultView(views.APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request, result_id):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)


class ResultAnalyticsView(views.APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)


class PerformanceTrendsView(views.APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)


# Continue with stubs for all remaining endpoints...
# (QuestionPools, Questions, Leaderboards, Certificates, Scheduling, etc.)

class QuestionPoolListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    def list(self, request):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class QuestionPoolDetailView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    def retrieve(self, request, pk):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class PoolQuestionsView(views.APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request, pool_id):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class AddQuestionsToPoolView(views.APIView):
    permission_classes = [IsAdminUser]
    def post(self, request, pool_id):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class RemoveQuestionsFromPoolView(views.APIView):
    permission_classes = [IsAdminUser]
    def post(self, request, pool_id):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class QuestionListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    def list(self, request):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class QuestionDetailView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    def retrieve(self, request, pk):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class RandomQuestionsView(views.APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class QuestionsByCategoryView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    def list(self, request, category_id):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class QuestionsByTypeView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    def list(self, request, question_type):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class QuestionsByDifficultyView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    def list(self, request, difficulty):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class ExamLeaderboardView(views.APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class ExamSpecificLeaderboardView(views.APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request, exam_id):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class CategoryLeaderboardView(views.APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request, category_id):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class MyCertificatesView(generics.ListAPIView):
    serializer_class = ExamCertificateSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return ExamCertificate.objects.filter(student=self.request.user)

class CertificateDetailView(generics.RetrieveAPIView):
    serializer_class = ExamCertificateSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return ExamCertificate.objects.filter(student=self.request.user)

class DownloadCertificateView(views.APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request, certificate_id):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class VerifyCertificateView(views.APIView):
    permission_classes = [AllowAny]
    def post(self, request, certificate_id):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

# Continue pattern for all remaining endpoints...
# (Scheduling, Analytics, Recommendations, Search, Bulk Operations, Feedback, Management)

class MyScheduledExamsView(views.APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class ScheduleExamView(views.APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request, exam_id):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class CancelScheduledExamView(views.APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request, schedule_id):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class RescheduleExamView(views.APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request, schedule_id):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class ExamAnalyticsDashboardView(views.APIView):
    permission_classes = [IsAdminUser]
    def get(self, request):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class AnalyticsOverviewView(views.APIView):
    permission_classes = [IsAdminUser]
    def get(self, request):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class PerformanceAnalyticsView(views.APIView):
    permission_classes = [IsAdminUser]
    def get(self, request):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class TimeAnalysisView(views.APIView):
    permission_classes = [IsAdminUser]
    def get(self, request):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class QuestionAnalysisView(views.APIView):
    permission_classes = [IsAdminUser]
    def get(self, request):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class DifficultyAnalysisView(views.APIView):
    permission_classes = [IsAdminUser]
    def get(self, request):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class ExamRecommendationsView(views.APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class NextExamRecommendationView(views.APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class WeakAreasView(views.APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class PracticeRecommendationsView(views.APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class ExamSearchView(views.APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class QuestionSearchView(views.APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class BulkImportQuestionsView(views.APIView):
    permission_classes = [IsAdminUser]
    def post(self, request):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class BulkExportQuestionsView(views.APIView):
    permission_classes = [IsAdminUser]
    def get(self, request):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)

class BulkUpdateQuestionsView(views.APIView):
    permission_classes = [IsAdminUser]
    def get(self, request):
        return error_response("Not implemented", status_code=status.HTTP_501_NOT_IMPLEMENTED)
    
class ExamFeedbackView(views.APIView):
    pass
class QuestionFeedbackView(views.APIView):
    pass

class PublishExamView(views.APIView):
    pass

class ArchiveExamView(views.APIView):
    pass

class DuplicateExamView(views.APIView):
    pass
class ValidateQuestionsView(views.APIView):
    pass

class DictionaryEntryListCreateView(generics.ListCreateAPIView):
    queryset = DictionaryEntry.objects.all()
    serializer_class = DictionaryEntrySerializer
    filterset_fields = ["dialect", "part_of_speech"]
    search_fields = ["term_latin", "term_tifinagh", "translation_en", "translation_fr"]
    ordering_fields = ["term_latin", "dialect", "part_of_speech"]


class DictionaryEntryDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = DictionaryEntry.objects.all()
    serializer_class = DictionaryEntrySerializer
