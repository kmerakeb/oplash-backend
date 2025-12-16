# exam_management/serializers.py
"""
Exam Management Serializers - Enterprise LMS
Complete serializers for all exam-related operations
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta

from django.db import transaction, models
from .models import (
    ExamAttempt, ExamAnswer, ExamCertificate, ExamSection,ExamCategory,
    ExamAnalytics, ExamFeedback, Exam, ExamQuestion,
    ExamEnrollment, ExamSettings
)

from quiz_core.models import Question, Choice
from quiz_core.serializers import QuestionListSerializer, ChoiceSerializer

from .models import DictionaryEntry, Dialect

User = get_user_model()


# ==================== USER SERIALIZER ====================

class UserMinimalSerializer(serializers.ModelSerializer):
    """Minimal user info for nested serialization."""
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']
        read_only_fields = fields
        ref_name = "ExamManagementUserMinimal"


# ==================== CATEGORY SERIALIZERS ====================

class ExamCategorySerializer(serializers.ModelSerializer):
    """Serializer for exam categories."""
    exam_count = serializers.SerializerMethodField()
    
    class Meta:
        model = ExamCategory
        fields = [
            'id', 'name', 'description', 'icon', 'order',
            'is_active', 'exam_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']
    
    def get_exam_count(self, obj):
        return obj.exams.filter(status='published').count()


# ==================== EXAM SERIALIZERS ====================

class ExamListSerializer(serializers.ModelSerializer):
    """Serializer for listing exams."""
    category_name = serializers.CharField(source='category.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.username', read_only=True)
    is_available = serializers.SerializerMethodField()
    user_enrollment_status = serializers.SerializerMethodField()
    
    class Meta:
        model = Exam
        fields = [
            'id', 'title', 'slug', 'description', 'category', 'category_name',
            'exam_type', 'difficulty', 'status', 'duration_minutes',
            'total_marks', 'passing_marks', 'total_questions',
            'total_attempts', 'avg_score', 'pass_rate',
            'start_date', 'end_date', 'is_public', 'max_attempts',
            'created_by', 'created_by_name', 'is_available',
            'user_enrollment_status', 'created_at', 'published_at'
        ]
        read_only_fields = [
            'total_questions', 'total_attempts', 'avg_score', 'pass_rate',
            'created_at', 'published_at'
        ]
    
    def get_is_available(self, obj):
        return obj.is_available()
    
    def get_user_enrollment_status(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return None
        
        try:
            enrollment = ExamEnrollment.objects.get(
                exam=obj,
                student=request.user
            )
            return {
                'status': enrollment.status,
                'attempts_used': enrollment.attempts_used,
                'best_score': float(enrollment.best_score) if enrollment.best_score else None
            }
        except ExamEnrollment.DoesNotExist:
            return None


class ExamDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for a single exam."""
    category = ExamCategorySerializer(read_only=True)
    created_by = UserMinimalSerializer(read_only=True)
    sections = serializers.SerializerMethodField()
    is_available = serializers.SerializerMethodField()
    time_remaining = serializers.SerializerMethodField()
    user_can_attempt = serializers.SerializerMethodField()
    user_enrollment = serializers.SerializerMethodField()
    
    class Meta:
        model = Exam
        fields = '__all__'
        read_only_fields = [
            'total_questions', 'total_attempts', 'avg_score', 'pass_rate',
            'created_at', 'updated_at', 'published_at'
        ]
    
    def get_sections(self, obj):
        sections = obj.sections.prefetch_related('questions').all()
        return ExamSectionDetailSerializer(sections, many=True).data
    
    def get_is_available(self, obj):
        return obj.is_available()
    
    def get_time_remaining(self, obj):
        remaining = obj.time_remaining()
        if remaining:
            return int(remaining.total_seconds())
        return None
    
    def get_user_can_attempt(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        
        try:
            enrollment = ExamEnrollment.objects.get(
                exam=obj,
                student=request.user
            )
            return enrollment.can_attempt()
        except ExamEnrollment.DoesNotExist:
            return obj.is_public or not obj.requires_enrollment
    
    def get_user_enrollment(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return None
        
        try:
            enrollment = ExamEnrollment.objects.get(
                exam=obj,
                student=request.user
            )
            return {
                'id': str(enrollment.id),
                'status': enrollment.status,
                'enrolled_at': enrollment.enrolled_at,
                'attempts_used': enrollment.attempts_used,
                'best_score': float(enrollment.best_score) if enrollment.best_score else None,
                'can_attempt': enrollment.can_attempt()
            }
        except ExamEnrollment.DoesNotExist:
            return None


class ExamCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating exams."""
    
    class Meta:
        model = Exam
        fields = [
            'title', 'slug', 'description', 'category', 'exam_type',
            'difficulty', 'status', 'duration_minutes', 'time_limit_per_question',
            'total_marks', 'passing_marks', 'negative_marking',
            'negative_marks_percentage', 'start_date', 'end_date',
            'is_public', 'requires_enrollment', 'max_attempts',
            'allow_resume', 'shuffle_questions', 'shuffle_choices',
            'questions_per_page', 'show_results_immediately',
            'show_correct_answers', 'show_detailed_feedback',
            'results_available_after', 'issue_certificate',
            'certificate_template', 'enable_proctoring', 'require_webcam',
            'prevent_tab_switching', 'instructions', 'tags'
        ]
    
    def validate(self, data):
        # Validate passing marks
        if data.get('passing_marks', 0) > data.get('total_marks', 0):
            raise serializers.ValidationError(
                "Passing marks cannot exceed total marks"
            )
        
        # Validate dates
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        
        if start_date and end_date and end_date <= start_date:
            raise serializers.ValidationError(
                "End date must be after start date"
            )
        
        # Validate negative marking
        if data.get('negative_marking') and data.get('negative_marks_percentage', 0) == 0:
            raise serializers.ValidationError(
                "Negative marks percentage must be set when negative marking is enabled"
            )
        
        return data
    
    def create(self, validated_data):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            validated_data['created_by'] = request.user
        
        return super().create(validated_data)


class ExamUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating exams."""
    
    class Meta:
        model = Exam
        fields = [
            'title', 'description', 'category', 'exam_type', 'difficulty',
            'status', 'duration_minutes', 'time_limit_per_question',
            'total_marks', 'passing_marks', 'negative_marking',
            'negative_marks_percentage', 'start_date', 'end_date',
            'is_public', 'requires_enrollment', 'max_attempts',
            'allow_resume', 'shuffle_questions', 'shuffle_choices',
            'questions_per_page', 'show_results_immediately',
            'show_correct_answers', 'show_detailed_feedback',
            'results_available_after', 'issue_certificate',
            'certificate_template', 'enable_proctoring', 'require_webcam',
            'prevent_tab_switching', 'instructions', 'tags'
        ]
    
    def validate(self, data):
        # Validate passing marks
        total_marks = data.get('total_marks', self.instance.total_marks)
        passing_marks = data.get('passing_marks', self.instance.passing_marks)
        
        if passing_marks > total_marks:
            raise serializers.ValidationError(
                "Passing marks cannot exceed total marks"
            )
        
        # Validate dates
        start_date = data.get('start_date', self.instance.start_date)
        end_date = data.get('end_date', self.instance.end_date)
        
        if start_date and end_date and end_date <= start_date:
            raise serializers.ValidationError(
                "End date must be after start date"
            )
        
        # Don't allow status change to published if no questions
        if data.get('status') == 'published' and self.instance.total_questions == 0:
            raise serializers.ValidationError(
                "Cannot publish exam without questions"
            )
        
        return data


# ==================== SECTION SERIALIZERS ====================

class ExamSectionSerializer(serializers.ModelSerializer):
    """Serializer for exam sections."""
    question_count = serializers.SerializerMethodField()
    
    class Meta:
        model = ExamSection
        fields = [
            'id', 'exam', 'title', 'description', 'order',
            'marks', 'time_limit_minutes', 'shuffle_questions',
            'question_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']
    
    def get_question_count(self, obj):
        return obj.questions.count()


class ExamSectionDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer with questions."""
    questions = serializers.SerializerMethodField()
    
    class Meta:
        model = ExamSection
        fields = [
            'id', 'title', 'description', 'order', 'marks',
            'time_limit_minutes', 'shuffle_questions', 'questions'
        ]
    
    def get_questions(self, obj):
        questions = obj.questions.select_related('question').all()
        return ExamQuestionSerializer(questions, many=True).data


class ExamSectionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating sections."""
    
    class Meta:
        model = ExamSection
        fields = [
            'exam', 'title', 'description', 'order', 'marks',
            'time_limit_minutes', 'shuffle_questions'
        ]
    
    def validate(self, data):
        # Ensure section marks don't exceed exam total marks
        exam = data.get('exam')
        if exam:
            total_section_marks = ExamSection.objects.filter(
                exam=exam
            ).aggregate(total=models.Sum('marks'))['total'] or 0
            
            if total_section_marks + data.get('marks', 0) > exam.total_marks:
                raise serializers.ValidationError(
                    "Total section marks cannot exceed exam total marks"
                )
        
        return data


# ==================== QUESTION SERIALIZERS ====================

class ExamQuestionSerializer(serializers.ModelSerializer):
    """Serializer for questions in an exam."""
    question_detail = QuestionListSerializer(source='question', read_only=True)
    success_rate = serializers.SerializerMethodField()
    
    class Meta:
        model = ExamQuestion
        fields = [
            'id', 'exam', 'section', 'question', 'order', 'marks',
            'is_mandatory', 'times_answered', 'times_correct',
            'difficulty_score', 'success_rate', 'question_detail'
        ]
        read_only_fields = [
            'times_answered', 'times_correct', 'difficulty_score'
        ]
    
    def get_success_rate(self, obj):
        if obj.times_answered > 0:
            return round(obj.times_correct / obj.times_answered * 100, 2)
        return 0


class ExamQuestionCreateSerializer(serializers.ModelSerializer):
    """Serializer for adding questions to exam."""
    
    class Meta:
        model = ExamQuestion
        fields = ['exam', 'section', 'question', 'order', 'marks', 'is_mandatory']
    
    def validate(self, data):
        # Check if question already exists in exam
        exam = data.get('exam')
        question = data.get('question')
        
        if ExamQuestion.objects.filter(exam=exam, question=question).exists():
            raise serializers.ValidationError(
                "This question is already in the exam"
            )
        
        return data
    
    def create(self, validated_data):
        exam_question = super().create(validated_data)
        
        # Update exam total questions count
        exam = exam_question.exam
        exam.total_questions = exam.exam_questions.count()
        exam.save()
        
        return exam_question


class BulkAddQuestionsSerializer(serializers.Serializer):
    """Serializer for bulk adding questions."""
    question_ids = serializers.ListField(
        child=serializers.UUIDField(),
        min_length=1
    )
    section_id = serializers.UUIDField(required=False, allow_null=True)
    marks_per_question = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=0
    )
    is_mandatory = serializers.BooleanField(default=True)


# ==================== ENROLLMENT SERIALIZERS ====================

class ExamEnrollmentSerializer(serializers.ModelSerializer):
    """Serializer for exam enrollments."""
    exam_title = serializers.CharField(source='exam.title', read_only=True)
    student_name = serializers.CharField(source='student.username', read_only=True)
    can_attempt = serializers.SerializerMethodField()
    
    class Meta:
        model = ExamEnrollment
        fields = [
            'id', 'exam', 'exam_title', 'student', 'student_name',
            'status', 'enrolled_at', 'started_at', 'completed_at',
            'attempts_used', 'best_score', 'can_attempt'
        ]
        read_only_fields = [
            'enrolled_at', 'started_at', 'completed_at',
            'attempts_used', 'best_score'
        ]
    
    def get_can_attempt(self, obj):
        return obj.can_attempt()


class EnrollInExamSerializer(serializers.Serializer):
    """Serializer for enrolling in an exam."""
    exam_id = serializers.UUIDField()
    
    def validate_exam_id(self, value):
        try:
            exam = Exam.objects.get(id=value)
        except Exam.DoesNotExist:
            raise serializers.ValidationError("Exam not found")
        
        # Check if exam requires enrollment
        if not exam.requires_enrollment and not exam.is_public:
            raise serializers.ValidationError(
                "This exam does not allow enrollment"
            )
        
        # Check if exam is available
        if not exam.is_available():
            raise serializers.ValidationError("This exam is not currently available")
        
        return value


# ==================== ATTEMPT SERIALIZERS ====================

class ExamAttemptListSerializer(serializers.ModelSerializer):
    """Serializer for listing exam attempts."""
    exam_title = serializers.CharField(source='exam.title', read_only=True)
    student_name = serializers.CharField(source='student.username', read_only=True)
    time_remaining = serializers.SerializerMethodField()
    progress_percentage = serializers.SerializerMethodField()
    
    class Meta:
        model = ExamAttempt
        fields = [
            'id', 'exam', 'exam_title', 'student', 'student_name',
            'attempt_number', 'status', 'started_at', 'submitted_at',
            'time_spent_seconds', 'total_questions', 'answered_questions',
            'correct_answers', 'wrong_answers', 'skipped_questions',
            'score_obtained', 'score_percentage', 'passed',
            'time_remaining', 'progress_percentage', 'created_at'
        ]
        read_only_fields = fields
    
    def get_time_remaining(self, obj):
        remaining = obj.time_remaining()
        return int(remaining) if remaining else None
    
    def get_progress_percentage(self, obj):
        if obj.total_questions > 0:
            return round(obj.answered_questions / obj.total_questions * 100, 2)
        return 0


class ExamAttemptDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for an exam attempt."""
    exam = serializers.SerializerMethodField()
    student = UserMinimalSerializer(read_only=True)
    answers = serializers.SerializerMethodField()
    time_remaining = serializers.SerializerMethodField()
    progress = serializers.SerializerMethodField()
    
    class Meta:
        model = ExamAttempt
        fields = [
            'id', 'exam', 'student', 'attempt_number', 'status',
            'started_at', 'submitted_at', 'time_spent_seconds',
            'paused_at', 'pause_duration_seconds',
            'total_questions', 'answered_questions', 'correct_answers',
            'wrong_answers', 'skipped_questions', 'score_obtained',
            'score_percentage', 'passed', 'answers', 'time_remaining',
            'progress', 'feedback', 'reviewed_by', 'reviewed_at',
            'tab_switches', 'suspicious_activity', 'proctoring_notes',
            'created_at', 'updated_at'
        ]
        read_only_fields = fields
    
    def get_exam(self, obj):
        from exam_management.serializers import ExamListSerializer
        return ExamListSerializer(obj.exam).data
    
    def get_answers(self, obj):
        # Only show answers if exam allows it or attempt is completed
        if obj.status == 'completed' and obj.exam.show_correct_answers:
            return ExamAnswerWithSolutionSerializer(
                obj.answers.all(),
                many=True
            ).data
        elif obj.status in ['in_progress', 'paused']:
            return ExamAnswerSerializer(obj.answers.all(), many=True).data
        return []
    
    def get_time_remaining(self, obj):
        remaining = obj.time_remaining()
        return int(remaining) if remaining else None
    
    def get_progress(self, obj):
        return {
            'total_questions': obj.total_questions,
            'answered': obj.answered_questions,
            'correct': obj.correct_answers if obj.status == 'completed' else None,
            'wrong': obj.wrong_answers if obj.status == 'completed' else None,
            'skipped': obj.skipped_questions,
            'percentage': round(obj.answered_questions / obj.total_questions * 100, 2) if obj.total_questions > 0 else 0
        }


class StartExamAttemptSerializer(serializers.Serializer):
    """Serializer for starting an exam attempt."""
    enrollment_id = serializers.UUIDField()
    
    def validate_enrollment_id(self, value):
        try:
            enrollment = ExamEnrollment.objects.get(id=value)
        except ExamEnrollment.DoesNotExist:
            raise serializers.ValidationError("Enrollment not found")
        
        request = self.context.get('request')
        if enrollment.student != request.user:
            raise serializers.ValidationError("This enrollment does not belong to you")
        
        # Check if can attempt
        if not enrollment.can_attempt():
            raise serializers.ValidationError(
                f"Maximum attempts ({enrollment.exam.max_attempts}) reached"
            )
        
        # Check if exam is available
        if not enrollment.exam.is_available():
            raise serializers.ValidationError("Exam is not currently available")
        
        # Check for existing in-progress attempt
        if ExamAttempt.objects.filter(
            enrollment=enrollment,
            status__in=['in_progress', 'paused']
        ).exists():
            raise serializers.ValidationError(
                "You have an existing attempt in progress"
            )
        
        return value


class SubmitExamSerializer(serializers.Serializer):
    """Serializer for submitting an exam."""
    attempt_id = serializers.UUIDField()
    force_submit = serializers.BooleanField(default=False)


class PauseResumeExamSerializer(serializers.Serializer):
    """Serializer for pausing/resuming exam."""
    attempt_id = serializers.UUIDField()


# ==================== ANSWER SERIALIZERS ====================

class ExamAnswerSerializer(serializers.ModelSerializer):
    """Serializer for exam answers (without showing correct answer)."""
    question_text = serializers.CharField(source='exam_question.question.text', read_only=True)
    
    class Meta:
        model = ExamAnswer
        fields = [
            'id', 'exam_question', 'question_text', 'answer_text',
            'selected_choice', 'time_spent_seconds', 'answered_at'
        ]
        read_only_fields = ['answered_at']


class ExamAnswerWithSolutionSerializer(serializers.ModelSerializer):
    """Serializer showing answers with correct solutions."""
    question_detail = serializers.SerializerMethodField()
    selected_choice_detail = ChoiceSerializer(source='selected_choice', read_only=True)
    correct_choice = serializers.SerializerMethodField()
    explanation = serializers.CharField(
        source='exam_question.question.explanation',
        read_only=True
    )
    
    class Meta:
        model = ExamAnswer
        fields = [
            'id', 'exam_question', 'question_detail', 'answer_text',
            'selected_choice', 'selected_choice_detail', 'correct_choice',
            'is_correct', 'marks_obtained', 'time_spent_seconds',
            'explanation', 'manually_graded', 'grader_notes'
        ]
        read_only_fields = fields
    
    def get_question_detail(self, obj):
        from quiz_core.serializers import QuestionDetailSerializer
        return QuestionDetailSerializer(obj.exam_question.question).data
    
    def get_correct_choice(self, obj):
        correct = obj.exam_question.question.choices.filter(is_correct=True).first()
        if correct:
            return ChoiceSerializer(correct).data
        return None


class SubmitAnswerSerializer(serializers.Serializer):
    """Serializer for submitting an answer."""
    attempt_id = serializers.UUIDField()
    question_id = serializers.UUIDField()
    answer_text = serializers.CharField(required=False, allow_blank=True)
    selected_choice_id = serializers.UUIDField(required=False, allow_null=True)
    selected_choice_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
        allow_empty=True
    )
    time_spent_seconds = serializers.IntegerField(default=0)
    
    def validate(self, data):
        # At least one answer type must be provided
        if not any([
            data.get('answer_text'),
            data.get('selected_choice_id'),
            data.get('selected_choice_ids')
        ]):
            raise serializers.ValidationError(
                "At least one answer must be provided"
            )
        
        return data


class BulkSubmitAnswersSerializer(serializers.Serializer):
    """Serializer for submitting multiple answers at once."""
    attempt_id = serializers.UUIDField()
    answers = serializers.ListField(
        child=serializers.DictField(),
        min_length=1
    )


# ==================== CERTIFICATE SERIALIZERS ====================

class ExamCertificateSerializer(serializers.ModelSerializer):
    """Serializer for exam certificates."""
    student = UserMinimalSerializer(read_only=True)
    exam_title = serializers.CharField(source='exam.title', read_only=True)
    score_percentage = serializers.DecimalField(
        source='attempt.score_percentage',
        max_digits=5,
        decimal_places=2,
        read_only=True
    )
    
    class Meta:
        model = ExamCertificate
        fields = [
            'id', 'student', 'exam', 'exam_title', 'certificate_number',
            'issued_date', 'expiry_date', 'certificate_file',
            'verification_code', 'is_valid', 'score_percentage',
            'revoked_at', 'revocation_reason'
        ]
        read_only_fields = [
            'certificate_number', 'issued_date', 'verification_code',
            'is_valid'
        ]


class VerifyCertificateSerializer(serializers.Serializer):
    """Serializer for certificate verification."""
    certificate_number = serializers.CharField(max_length=100)
    verification_code = serializers.CharField(max_length=100)


# ==================== ANALYTICS SERIALIZERS ====================

class ExamAnalyticsSerializer(serializers.ModelSerializer):
    """Serializer for exam analytics."""
    exam_title = serializers.CharField(source='exam.title', read_only=True)
    
    class Meta:
        model = ExamAnalytics
        fields = [
            'id', 'exam', 'exam_title', 'total_enrollments', 'total_attempts',
            'completion_rate', 'avg_score', 'median_score', 'highest_score',
            'lowest_score', 'pass_rate', 'avg_time_minutes',
            'median_time_minutes', 'hardest_questions', 'easiest_questions',
            'last_calculated'
        ]
        read_only_fields = fields


class QuestionPerformanceSerializer(serializers.Serializer):
    """Serializer for individual question performance."""
    question_id = serializers.UUIDField()
    question_text = serializers.CharField()
    times_answered = serializers.IntegerField()
    times_correct = serializers.IntegerField()
    success_rate = serializers.FloatField()
    avg_time_seconds = serializers.FloatField()


class StudentPerformanceSerializer(serializers.Serializer):
    """Serializer for student performance summary."""
    student_id = serializers.UUIDField()
    student_name = serializers.CharField()
    total_attempts = serializers.IntegerField()
    avg_score = serializers.FloatField()
    best_score = serializers.FloatField()
    total_time_minutes = serializers.IntegerField()
    passed_exams = serializers.IntegerField()


class ExamComparisonSerializer(serializers.Serializer):
    """Serializer for comparing student performance with peers."""
    your_score = serializers.FloatField()
    avg_score = serializers.FloatField()
    median_score = serializers.FloatField()
    highest_score = serializers.FloatField()
    your_rank = serializers.IntegerField()
    total_students = serializers.IntegerField()
    percentile = serializers.FloatField()


# ==================== FEEDBACK SERIALIZERS ====================

class ExamFeedbackSerializer(serializers.ModelSerializer):
    """Serializer for exam feedback."""
    student = UserMinimalSerializer(read_only=True)
    exam_title = serializers.CharField(source='exam.title', read_only=True)
    
    class Meta:
        model = ExamFeedback
        fields = [
            'id', 'exam', 'exam_title', 'student', 'difficulty_rating',
            'clarity_rating', 'relevance_rating', 'overall_rating',
            'comments', 'suggestions', 'would_recommend', 'created_at'
        ]
        read_only_fields = ['created_at']


class SubmitFeedbackSerializer(serializers.Serializer):
    """Serializer for submitting feedback."""
    attempt_id = serializers.UUIDField()
    difficulty_rating = serializers.IntegerField(min_value=1, max_value=5)
    clarity_rating = serializers.IntegerField(min_value=1, max_value=5)
    relevance_rating = serializers.IntegerField(min_value=1, max_value=5)
    overall_rating = serializers.IntegerField(min_value=1, max_value=5)
    comments = serializers.CharField(required=False, allow_blank=True)
    suggestions = serializers.CharField(required=False, allow_blank=True)
    would_recommend = serializers.BooleanField(default=True)


# ==================== REPORT SERIALIZERS ====================

class ExamReportSerializer(serializers.Serializer):
    """Comprehensive exam report."""
    exam_id = serializers.UUIDField()
    exam_title = serializers.CharField()
    total_enrollments = serializers.IntegerField()
    total_attempts = serializers.IntegerField()
    completed_attempts = serializers.IntegerField()
    avg_score = serializers.FloatField()
    pass_rate = serializers.FloatField()
    avg_time_minutes = serializers.IntegerField()
    top_performers = serializers.ListField()
    difficult_questions = serializers.ListField()


class StudentReportSerializer(serializers.Serializer):
    """Individual student performance report."""
    student_id = serializers.UUIDField()
    student_name = serializers.CharField()
    total_exams_attempted = serializers.IntegerField()
    exams_passed = serializers.IntegerField()
    avg_score = serializers.FloatField()
    total_study_time_hours = serializers.FloatField()
    strongest_categories = serializers.ListField()
    weakest_categories = serializers.ListField()
    recent_attempts = serializers.ListField()


class LeaderboardSerializer(serializers.Serializer):
    """Leaderboard serializer."""
    rank = serializers.IntegerField()
    student_id = serializers.UUIDField()
    student_name = serializers.CharField()
    score = serializers.FloatField()
    time_taken_minutes = serializers.IntegerField()
    attempt_date = serializers.DateTimeField()


# ==================== GRADING SERIALIZERS ====================

class ManualGradingSerializer(serializers.Serializer):
    """Serializer for manual grading of essay questions."""
    answer_id = serializers.UUIDField()
    marks_obtained = serializers.DecimalField(max_digits=10, decimal_places=2)
    grader_notes = serializers.CharField(required=False, allow_blank=True)
    
    def validate_marks_obtained(self, value):
        if value < 0:
            raise serializers.ValidationError("Marks cannot be negative")
        return value


class BulkGradingSerializer(serializers.Serializer):
    """Serializer for bulk grading."""
    gradings = serializers.ListField(
        child=serializers.DictField(),
        min_length=1
    )


# ==================== STATISTICS SERIALIZERS ====================

class ExamStatisticsSerializer(serializers.Serializer):
    """Overall exam statistics."""
    total_exams = serializers.IntegerField()
    published_exams = serializers.IntegerField()
    active_exams = serializers.IntegerField()
    total_students = serializers.IntegerField()
    total_attempts = serializers.IntegerField()
    avg_pass_rate = serializers.FloatField()
    popular_categories = serializers.ListField()
    recent_activity = serializers.ListField()


class DashboardStatsSerializer(serializers.Serializer):
    """Dashboard statistics for instructors."""
    total_exams_created = serializers.IntegerField()
    total_enrollments = serializers.IntegerField()
    total_attempts_today = serializers.IntegerField()
    avg_exam_score = serializers.FloatField()
    pending_gradings = serializers.IntegerField()
    recent_feedback = serializers.ListField()


# ==================== UTILITY SERIALIZERS ====================

class UserMinimalSerializer(serializers.ModelSerializer):
    """Minimal user serializer."""
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']
        read_only_fields = fields


class ExamQuickStatsSerializer(serializers.Serializer):
    """Quick stats for an exam."""
    total_questions = serializers.IntegerField()
    total_marks = serializers.FloatField()
    duration_minutes = serializers.IntegerField()
    passing_marks = serializers.FloatField()
    attempts_used = serializers.IntegerField()
    max_attempts = serializers.IntegerField()
    best_score = serializers.FloatField()


class AttemptSummarySerializer(serializers.Serializer):
    """Summary of an attempt for quick view."""
    attempt_id = serializers.UUIDField()
    attempt_number = serializers.IntegerField()
    score_percentage = serializers.FloatField()
    passed = serializers.BooleanField()
    time_taken_minutes = serializers.IntegerField()
    submitted_at = serializers.DateTimeField()

class ExamAttemptSerializer(serializers.ModelSerializer):
    """Serializer for exam attempts."""
    exam_title = serializers.CharField(source='exam.title', read_only=True)
    student_name = serializers.CharField(source='student.username', read_only=True)
    
    class Meta:
        model = ExamAttempt
        fields = [
            'id', 'exam', 'exam_title', 'student', 'student_name',
            'attempt_number', 'status', 'started_at', 'submitted_at',
            'time_spent_seconds', 'total_questions', 'answered_questions',
            'correct_answers', 'wrong_answers', 'skipped_questions',
            'score_obtained', 'score_percentage', 'passed',
            'created_at'
        ]
        read_only_fields = fields


class ExamSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExamSettings
        fields = '__all__'

class ExamAnalyticsSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExamAnalytics
        fields = '__all__'





class DialectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Dialect
        fields = "__all__"


class DictionaryEntrySerializer(serializers.ModelSerializer):
    dialect = DialectSerializer(read_only=True)
    dialect_id = serializers.PrimaryKeyRelatedField(
        queryset=Dialect.objects.all(),
        source="dialect",
        write_only=True
    )

    class Meta:
        model = DictionaryEntry
        fields = [
            "id",
            "term_latin",
            "term_tifinagh",
            "dialect",
            "dialect_id",
            "part_of_speech",
            "translation_en",
            "translation_fr",
        ]
