# exam_management/models.py
"""
FIXED Exam Management Models - Enterprise LMS
==============================================
Complete exam lifecycle management with proper relationships
"""

from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from django.urls import reverse
import uuid
from datetime import timedelta

User = get_user_model()


# ==================== CORE MODELS ====================

class ExamCategory(models.Model):
    """Categories for organizing exams."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, unique=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True)
    order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Exam Categories"
        ordering = ['order', 'name']
        indexes = [
            models.Index(fields=['is_active', 'order']),
        ]
    
    def __str__(self):
        return self.name


class Exam(models.Model):
    """Main exam model with comprehensive settings."""
    
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('published', 'Published'),
        ('scheduled', 'Scheduled'),
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('archived', 'Archived'),
    ]
    
    DIFFICULTY_CHOICES = [
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'),
        ('expert', 'Expert'),
    ]
    
    TYPE_CHOICES = [
        ('practice', 'Practice Exam'),
        ('quiz', 'Quiz'),
        ('assessment', 'Assessment'),
        ('certification', 'Certification Exam'),
        ('placement', 'Placement Test'),
        ('midterm', 'Midterm Exam'),
        ('final', 'Final Exam'),
    ]
    
    # Basic Information
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=300)
    slug = models.SlugField(max_length=350, unique=True, blank=True)
    description = models.TextField()
    category = models.ForeignKey(
        ExamCategory, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='exams'
    )
    
    # Exam Configuration
    exam_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='practice')
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default='intermediate')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    
    # Timing
    duration_minutes = models.IntegerField(
        validators=[MinValueValidator(1)],
        help_text="Total time allowed in minutes"
    )
    time_limit_per_question = models.IntegerField(
        null=True, 
        blank=True,
        help_text="Optional time limit per question in seconds"
    )
    
    # Scoring
    total_marks = models.DecimalField(max_digits=10, decimal_places=2, default=100)
    passing_marks = models.DecimalField(max_digits=10, decimal_places=2)
    negative_marking = models.BooleanField(default=False)
    negative_marks_percentage = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    
    # Scheduling
    start_date = models.DateTimeField(null=True, blank=True)
    end_date = models.DateTimeField(null=True, blank=True)
    
    # Access Control
    is_public = models.BooleanField(default=False)
    requires_enrollment = models.BooleanField(default=True)
    max_attempts = models.IntegerField(
        default=1,
        validators=[MinValueValidator(1)]
    )
    allow_resume = models.BooleanField(default=True)
    
    # Question Management
    shuffle_questions = models.BooleanField(default=True)
    shuffle_choices = models.BooleanField(default=True)
    questions_per_page = models.IntegerField(
        default=1,
        validators=[MinValueValidator(1)]
    )
    
    # Results & Feedback
    show_results_immediately = models.BooleanField(default=True)
    show_correct_answers = models.BooleanField(default=True)
    show_detailed_feedback = models.BooleanField(default=True)
    results_available_after = models.DateTimeField(null=True, blank=True)
    
    # Certificate
    issue_certificate = models.BooleanField(default=False)
    certificate_template = models.CharField(max_length=100, blank=True)
    
    # Proctoring
    enable_proctoring = models.BooleanField(default=False)
    require_webcam = models.BooleanField(default=False)
    prevent_tab_switching = models.BooleanField(default=False)
    
    # Metadata
    created_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True,
        related_name='created_exams'
    )
    instructions = models.TextField(blank=True)
    tags = models.CharField(max_length=500, blank=True)
    
    # Statistics
    total_questions = models.IntegerField(default=0)
    total_attempts = models.IntegerField(default=0)
    avg_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    pass_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['category', 'status']),
            models.Index(fields=['exam_type', 'difficulty']),
            models.Index(fields=['start_date', 'end_date']),
        ]
    
    def __str__(self):
        return self.title
    
    def is_available(self):
        """Check if exam is currently available."""
        now = timezone.now()
        if self.status != 'published':
            return False
        if self.start_date and now < self.start_date:
            return False
        if self.end_date and now > self.end_date:
            return False
        return True
    
    def time_remaining(self):
        """Get time remaining until exam ends."""
        if not self.end_date:
            return None
        return self.end_date - timezone.now()


class ExamSection(models.Model):
    """Sections within an exam for organization."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='sections')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    order = models.IntegerField(default=0)
    marks = models.DecimalField(max_digits=10, decimal_places=2)
    time_limit_minutes = models.IntegerField(null=True, blank=True)
    shuffle_questions = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['exam', 'order']
        unique_together = ['exam', 'order']
    
    def __str__(self):
        return f"{self.exam.title} - {self.title}"


class ExamQuestion(models.Model):
    """Questions assigned to an exam."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='exam_questions')
    section = models.ForeignKey(
        ExamSection, 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        related_name='questions'
    )
    question = models.ForeignKey(
        'quiz_core.Question',
        on_delete=models.CASCADE,
        related_name='exam_instances'
    )
    
    order = models.IntegerField(default=0)
    marks = models.DecimalField(max_digits=10, decimal_places=2)
    is_mandatory = models.BooleanField(default=True)
    
    # Analytics
    times_answered = models.IntegerField(default=0)
    times_correct = models.IntegerField(default=0)
    difficulty_score = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        default=0.5
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['exam', 'section', 'order']
        unique_together = ['exam', 'question']
        indexes = [
            models.Index(fields=['exam', 'section', 'order']),
        ]
    
    def __str__(self):
        return f"{self.exam.title} - Q{self.order}"


# ==================== ENROLLMENT & ATTEMPTS ====================

class ExamEnrollment(models.Model):
    """Student enrollment in exams."""
    
    STATUS_CHOICES = [
        ('enrolled', 'Enrolled'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('dropped', 'Dropped'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='enrollments')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='exam_enrollments')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='enrolled')
    
    enrolled_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    attempts_used = models.IntegerField(default=0)
    best_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    class Meta:
        unique_together = ['exam', 'student']
        ordering = ['-enrolled_at']
        indexes = [
            models.Index(fields=['student', 'status']),
            models.Index(fields=['exam', 'status']),
        ]
    
    def __str__(self):
        return f"{self.student.username} - {self.exam.title}"
    
    def can_attempt(self):
        """Check if student can make another attempt."""
        return self.attempts_used < self.exam.max_attempts


class ExamAttempt(models.Model):
    """Individual exam attempt by a student."""
    
    STATUS_CHOICES = [
        ('not_started', 'Not Started'),
        ('in_progress', 'In Progress'),
        ('paused', 'Paused'),
        ('submitted', 'Submitted'),
        ('completed', 'Completed'),
        ('abandoned', 'Abandoned'),
        ('invalid', 'Invalid'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enrollment = models.ForeignKey(ExamEnrollment, on_delete=models.CASCADE, related_name='attempts')
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='attempts')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='exam_attempts')
    
    attempt_number = models.IntegerField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='not_started')
    
    # Timing
    started_at = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    time_spent_seconds = models.IntegerField(default=0)
    paused_at = models.DateTimeField(null=True, blank=True)
    pause_duration_seconds = models.IntegerField(default=0)
    
    # Scoring
    total_questions = models.IntegerField(default=0)
    answered_questions = models.IntegerField(default=0)
    correct_answers = models.IntegerField(default=0)
    wrong_answers = models.IntegerField(default=0)
    skipped_questions = models.IntegerField(default=0)
    
    score_obtained = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    score_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    passed = models.BooleanField(default=False)
    
    # Proctoring
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    tab_switches = models.IntegerField(default=0)
    suspicious_activity = models.BooleanField(default=False)
    proctoring_notes = models.TextField(blank=True)
    
    # Feedback
    feedback = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_attempts'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        unique_together = ['enrollment', 'attempt_number']
        indexes = [
            models.Index(fields=['student', 'status']),
            models.Index(fields=['exam', 'status']),
            models.Index(fields=['-score_percentage']),
        ]
    
    def __str__(self):
        return f"{self.student.username} - {self.exam.title} (Attempt {self.attempt_number})"
    
    def calculate_score(self):
        """Calculate total score for the attempt."""
        answers = self.answers.all()
        
        total_score = 0
        correct = 0
        wrong = 0
        
        for answer in answers:
            if answer.is_correct:
                total_score += float(answer.marks_obtained)
                correct += 1
            elif answer.answer_text and self.exam.negative_marking:
                penalty = float(answer.exam_question.marks) * float(self.exam.negative_marks_percentage) / 100
                total_score -= penalty
                wrong += 1
        
        self.score_obtained = total_score
        self.score_percentage = (total_score / float(self.exam.total_marks) * 100) if self.exam.total_marks > 0 else 0
        self.correct_answers = correct
        self.wrong_answers = wrong
        self.passed = self.score_percentage >= float(self.exam.passing_marks)
        
        self.save()
    
    def time_remaining(self):
        """Calculate time remaining for this attempt."""
        if not self.started_at or self.status not in ['in_progress', 'paused']:
            return None
        
        elapsed = (timezone.now() - self.started_at).total_seconds() - self.pause_duration_seconds
        total_allowed = self.exam.duration_minutes * 60
        remaining = total_allowed - elapsed
        
        return max(0, remaining)


class ExamAnswer(models.Model):
    """Student's answer to an exam question."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    attempt = models.ForeignKey(ExamAttempt, on_delete=models.CASCADE, related_name='answers')
    exam_question = models.ForeignKey(ExamQuestion, on_delete=models.CASCADE, related_name='student_answers')
    
    # Answer data
    answer_text = models.TextField(blank=True)
    selected_choice = models.ForeignKey(
        'quiz_core.Choice',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='exam_selections'
    )
    selected_choices = models.ManyToManyField(
        'quiz_core.Choice',
        blank=True,
        related_name='exam_multi_selections'
    )
    
    # Scoring
    is_correct = models.BooleanField(default=False)
    marks_obtained = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    auto_graded = models.BooleanField(default=True)
    
    # Manual grading
    manually_graded = models.BooleanField(default=False)
    graded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='graded_answers'
    )
    grader_notes = models.TextField(blank=True)
    
    # Timing
    time_spent_seconds = models.IntegerField(default=0)
    answered_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['attempt', 'exam_question']
        indexes = [
            models.Index(fields=['attempt', 'is_correct']),
        ]
    
    def __str__(self):
        return f"Answer for {self.exam_question}"


# ==================== CERTIFICATES ====================

class ExamCertificate(models.Model):
    """Certificates issued for passing exams."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    attempt = models.OneToOneField(ExamAttempt, on_delete=models.CASCADE, related_name='certificate')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='exam_certificates')
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='certificates')
    
    certificate_number = models.CharField(max_length=100, unique=True)
    issued_date = models.DateTimeField(auto_now_add=True)
    expiry_date = models.DateTimeField(null=True, blank=True)
    
    certificate_file = models.FileField(upload_to='certificates/%Y/%m/', null=True, blank=True)
    
    verification_code = models.CharField(max_length=100, unique=True)
    is_valid = models.BooleanField(default=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    revocation_reason = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-issued_date']
        indexes = [
            models.Index(fields=['student', '-issued_date']),
            models.Index(fields=['certificate_number']),
            models.Index(fields=['verification_code']),
        ]
    
    def __str__(self):
        return f"Certificate {self.certificate_number} - {self.student.username}"


# ==================== ANALYTICS & REPORTING ====================

class ExamAnalytics(models.Model):
    """Comprehensive analytics for exams."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    exam = models.OneToOneField(Exam, on_delete=models.CASCADE, related_name='analytics')
    
    total_enrollments = models.IntegerField(default=0)
    total_attempts = models.IntegerField(default=0)
    completion_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    avg_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    median_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    highest_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    lowest_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    pass_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    avg_time_minutes = models.IntegerField(default=0)
    median_time_minutes = models.IntegerField(default=0)
    
    hardest_questions = models.JSONField(default=list)
    easiest_questions = models.JSONField(default=list)
    
    last_calculated = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Exam Analytics"
    
    def __str__(self):
        return f"Analytics for {self.exam.title}"


# ==================== FEEDBACK & REVIEWS ====================

# class ExamFeedback(models.Model):
#     """Student feedback on exams."""
    
#     RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]
    
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     attempt = models.OneToOneField(ExamAttempt, on_delete=models.CASCADE, related_name='student_feedback')
#     exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='feedback')
#     student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='exam_feedback')
    
#     difficulty_rating = models.IntegerField(choices=RATING_CHOICES)
#     clarity_rating = models.IntegerField(choices=RATING_CHOICES)
#     relevance_rating = models.IntegerField(choices=RATING_CHOICES)
#     overall_rating = models.IntegerField(choices=RATING_CHOICES)
    
#     comments = models.TextField(blank=True)
#     suggestions = models.TextField(blank=True)
#     would_recommend = models.BooleanField(default=True)
    
#     created_at = models.DateTimeField(auto_now_add=True)
    
#     class Meta:
#         ordering = ['-created_at']
    
#     def __str__(self):
#         return f"Feedback for {self.exam.title} by {self.student.username}"


# ==================== PLACEHOLDER MODELS ====================

class SharedExam(models.Model):
    """Placeholder for shared exams feature."""
    pass


class DictionaryEntry(models.Model):
    """Placeholder for dictionary feature."""
    pass


class Dialect(models.Model):
    """Placeholder for dialect feature."""
    pass
