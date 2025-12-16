# exam_management/models.py
"""
Exam Management Models - Enterprise LMS
Complete exam lifecycle management with advanced features
"""

from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from django.urls import reverse
import uuid
from datetime import timedelta
from django.conf import settings
from django.utils.translation import gettext_lazy as _
import uuid
import json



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
    negative_marking = models.BooleanField(
        default=False,
        help_text="Enable negative marking for wrong answers"
    )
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
        validators=[MinValueValidator(1)],
        help_text="Maximum attempts allowed per user"
    )
    allow_resume = models.BooleanField(
        default=True,
        help_text="Allow users to pause and resume exam"
    )
    
    # Question Management
    shuffle_questions = models.BooleanField(
        default=True,
        help_text="Randomize question order for each attempt"
    )
    shuffle_choices = models.BooleanField(
        default=True,
        help_text="Randomize choice order in MCQs"
    )
    questions_per_page = models.IntegerField(
        default=1,
        validators=[MinValueValidator(1)]
    )
    
    # Results & Feedback
    show_results_immediately = models.BooleanField(default=True)
    show_correct_answers = models.BooleanField(default=True)
    show_detailed_feedback = models.BooleanField(default=True)
    results_available_after = models.DateTimeField(
        null=True, 
        blank=True,
        help_text="Date when results become available"
    )
    
    # Certificate
    issue_certificate = models.BooleanField(default=False)
    certificate_template = models.CharField(max_length=100, blank=True)
    
    # Proctoring
    enable_proctoring = models.BooleanField(
        default=False,
        help_text="Enable online proctoring features"
    )
    require_webcam = models.BooleanField(default=False)
    prevent_tab_switching = models.BooleanField(default=False)
    
    # Metadata
    created_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True,
        related_name='created_exams'
    )
    instructions = models.TextField(
        blank=True,
        help_text="Instructions shown before exam starts"
    )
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
    
    def get_absolute_url(self):
        return reverse('exam_detail', kwargs={'slug': self.slug})
    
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
    
    def update_statistics(self):
        """Update exam statistics."""
        attempts = self.attempts.filter(status='completed')
        self.total_attempts = attempts.count()
        
        if self.total_attempts > 0:
            self.avg_score = attempts.aggregate(
                models.Avg('score_percentage')
            )['score_percentage__avg'] or 0
            
            passed = attempts.filter(passed=True).count()
            self.pass_rate = (passed / self.total_attempts * 100) if self.total_attempts > 0 else 0
        
        self.save()


class ExamSection(models.Model):
    """Sections within an exam for organization."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='sections')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    order = models.IntegerField(default=0)
    
    # Section-specific settings
    marks = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        help_text="Total marks for this section"
    )
    time_limit_minutes = models.IntegerField(
        null=True, 
        blank=True,
        help_text="Optional time limit for this section"
    )
    
    # Configuration
    shuffle_questions = models.BooleanField(
        default=False,
        help_text="Override exam shuffle setting for this section"
    )
    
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
    
    # Question can come from question bank
    question = models.ForeignKey(
        'quiz_core.Question',
        on_delete=models.CASCADE,
        related_name='exam_instances'
    )
    
    # Question-specific settings for this exam
    order = models.IntegerField(default=0)
    marks = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        help_text="Marks for this question in this exam"
    )
    is_mandatory = models.BooleanField(default=True)
    
    # Analytics
    times_answered = models.IntegerField(default=0)
    times_correct = models.IntegerField(default=0)
    difficulty_score = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        default=0.5,
        validators=[MinValueValidator(0), MaxValueValidator(1)]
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
    
    # Enrollment details
    enrolled_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Attempts tracking
    attempts_used = models.IntegerField(default=0)
    best_score = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        null=True, 
        blank=True
    )
    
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
    enrollment = models.ForeignKey(
        ExamEnrollment, 
        on_delete=models.CASCADE, 
        related_name='attempts'
    )
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='attempts')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='exam_attempts')
    
    # Attempt details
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
    
    score_obtained = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=0
    )
    score_percentage = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        default=0
    )
    passed = models.BooleanField(default=False)
    
    # Proctoring data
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
                # Apply negative marking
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
    attempt = models.ForeignKey(
        ExamAttempt, 
        on_delete=models.CASCADE, 
        related_name='answers'
    )
    exam_question = models.ForeignKey(
        ExamQuestion, 
        on_delete=models.CASCADE,
        related_name='student_answers'
    )
    
    # Answer data
    answer_text = models.TextField(blank=True)  # For essay/short answer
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
        related_name='exam_answersgraded'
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

# class ExamCertificate(models.Model):
#     """Certificates issued for passing exams."""
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     attempt = models.OneToOneField(
#         ExamAttempt,
#         on_delete=models.CASCADE,
#         related_name='certificate'
#     )
#     student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='certificates_list')
#     exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='certificates')
    
#     # Certificate details
#     certificate_number = models.CharField(max_length=100, unique=True)
#     issued_date = models.DateTimeField(auto_now_add=True)
#     expiry_date = models.DateTimeField(null=True, blank=True)
    
#     # Certificate file
#     certificate_file = models.FileField(
#         upload_to='certificates/%Y/%m/',
#         null=True,
#         blank=True
#     )
    
#     # Verification
#     verification_code = models.CharField(max_length=100, unique=True)
#     is_valid = models.BooleanField(default=True)
#     revoked_at = models.DateTimeField(null=True, blank=True)
#     revocation_reason = models.TextField(blank=True)
    
#     class Meta:
#         ordering = ['-issued_date']
#         indexes = [
#             models.Index(fields=['student', '-issued_date']),
#             models.Index(fields=['certificate_number']),
#             models.Index(fields=['verification_code']),
#         ]
    
#     def __str__(self):
#         return f"Certificate {self.certificate_number} - {self.student.username}"


# ==================== ANALYTICS & REPORTING ====================

# class ExamAnalytics(models.Model):
#     """Comprehensive analytics for exams."""
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     exam = models.OneToOneField(Exam, on_delete=models.CASCADE, related_name='analytics')
    
#     # Participation metrics
#     total_enrollments = models.IntegerField(default=0)
#     total_attempts = models.IntegerField(default=0)
#     completion_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
#     # Score metrics
#     avg_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
#     median_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
#     highest_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
#     lowest_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
#     pass_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
#     # Time metrics
#     avg_time_minutes = models.IntegerField(default=0)
#     median_time_minutes = models.IntegerField(default=0)
    
#     # Question analytics
#     hardest_questions = models.JSONField(default=list)  # List of question IDs with low success rate
#     easiest_questions = models.JSONField(default=list)  # List of question IDs with high success rate
    
#     last_calculated = models.DateTimeField(auto_now=True)
    
#     class Meta:
#         verbose_name_plural = "Exam Analytics"
    
#     def __str__(self):
#         return f"Analytics for {self.exam.title}"


# ==================== FEEDBACK & REVIEWS ====================

class UserAnswer(models.Model):
    """Student's answer to an exam question."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    attempt = models.ForeignKey(
        ExamAttempt, 
        on_delete=models.CASCADE, 
        related_name='attempt_answers_list'
    )
    exam_question = models.ForeignKey(
        ExamQuestion, 
        on_delete=models.CASCADE,
        related_name='student_answers_list'
    )
    
    # Answer data
    answer_text = models.TextField(blank=True)  # For essay/short answer
    selected_choice = models.ForeignKey(
        'quiz_core.Choice',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='exam_selections_list'
    )
    selected_choices = models.ManyToManyField(
        'quiz_core.Choice',
        blank=True,
        related_name='exam_multi_selections_list'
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
        related_name='graded_by_answers'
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
    def __str__(self):
        return f"Answer for {self.exam_question}"



# ==================== EXAM CONFIGURATION & SETTINGS ====================

# class ExamSettings(models.Model):
#     """
#     Advanced configuration for exams.
#     Time limits, passing scores, retake policies, etc.
#     """
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     exam = models.OneToOneField(
#         Exam,
#         on_delete=models.CASCADE,
#         related_name='settings'
#     )
    
#     # Time Management
#     time_limit_minutes = models.PositiveIntegerField(
#         _("Time Limit (minutes)"),
#         null=True,
#         blank=True,
#         help_text="Leave blank for no time limit"
#     )
#     extra_time_percent = models.PositiveSmallIntegerField(
#         _("Extra Time (%)"),
#         default=0,
#         validators=[MinValueValidator(0), MaxValueValidator(100)],
#         help_text="Extra time for students with accommodations"
#     )
    
#     # Scoring
#     passing_score = models.PositiveSmallIntegerField(
#         _("Passing Score (%)"),
#         default=60,
#         validators=[MinValueValidator(0), MaxValueValidator(100)]
#     )
#     allow_partial_credit = models.BooleanField(_("Allow Partial Credit"), default=False)
    
#     # Retake Policy
#     max_attempts = models.PositiveSmallIntegerField(
#         _("Max Attempts"),
#         default=1,
#         help_text="0 = unlimited"
#     )
#     retake_delay_hours = models.PositiveIntegerField(
#         _("Retake Delay (hours)"),
#         default=0,
#         help_text="Hours to wait before retaking"
#     )
#     show_correct_answers = models.BooleanField(
#         _("Show Correct Answers"),
#         default=True,
#         help_text="Show correct answers after completion"
#     )
#     show_correct_after_minutes = models.PositiveIntegerField(
#         _("Show Correct After (minutes)"),
#         default=0,
#         help_text="Minutes to wait before showing correct answers. 0 = immediately"
#     )
    
#     # Scheduling
#     start_time = models.DateTimeField(_("Start Time"), null=True, blank=True)
#     end_time = models.DateTimeField(_("End Time"), null=True, blank=True)
    
#     # Display Options
#     show_results_immediately = models.BooleanField(_("Show Results Immediately"), default=True)
#     show_score_breakdown = models.BooleanField(_("Show Score Breakdown"), default=True)
#     show_question_feedback = models.BooleanField(_("Show Question Feedback"), default=True)
    
#     # Proctoring
#     require_webcam = models.BooleanField(_("Require Webcam"), default=False)
#     lock_browser = models.BooleanField(_("Lock Browser"), default=False)
#     detect_tab_switches = models.BooleanField(_("Detect Tab Switches"), default=False)
#     prevent_copy_paste = models.BooleanField(_("Prevent Copy/Paste"), default=False)
    
#     # Randomization
#     randomize_questions = models.BooleanField(_("Randomize Questions"), default=False)
#     randomize_choices = models.BooleanField(_("Randomize Choices"), default=False)
    
#     created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
#     updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    
#     class Meta:
#         verbose_name = _("Exam Settings")
#         verbose_name_plural = _("Exam Settings")
    
#     def __str__(self):
#         return f"Settings for: {self.exam.name}"
    
#     def is_available(self):
#         """Check if exam is currently available."""
#         now = timezone.now()
#         if self.start_time and now < self.start_time:
#             return False
#         if self.end_time and now > self.end_time:
#             return False
#         return True
    
#     def can_retake(self, user):
#         """Check if user can retake the exam."""
#         attempts = ExamAttempt.objects.filter(exam=self.exam, user=user).count()
        
#         if self.max_attempts == 0:  # Unlimited
#             return True
        
#         if attempts >= self.max_attempts:
#             return False
        
#         # Check retake delay
#         if self.retake_delay_hours > 0:
#             last_attempt = ExamAttempt.objects.filter(
#                 exam=self.exam, user=user
#             ).order_by('-completed_at').first()
            
#             if last_attempt and last_attempt.completed_at:
#                 time_since = timezone.now() - last_attempt.completed_at
#                 required_delay = timedelta(hours=self.retake_delay_hours)
#                 if time_since < required_delay:
#                     return False
        
#         return True


# class ExamInvitation(models.Model):
#     """
#     Invite specific users to take exams.
#     For scheduled, targeted assessments.
#     """
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     exam = models.ForeignKey(
#         Exam,
#         on_delete=models.CASCADE,
#         related_name='invitations'
#     )
#     user = models.ForeignKey(
#         settings.AUTH_USER_MODEL,
#         on_delete=models.CASCADE,
#         related_name='exam_invitations'
#     )
#     invited_by = models.ForeignKey(
#         settings.AUTH_USER_MODEL,
#         on_delete=models.SET_NULL,
#         null=True,
#         related_name='sent_exam_invitations'
#     )
    
#     invited_at = models.DateTimeField(_("Invited At"), auto_now_add=True)
#     expires_at = models.DateTimeField(_("Expires At"), null=True, blank=True)
    
#     accepted = models.BooleanField(_("Accepted"), default=False)
#     accepted_at = models.DateTimeField(_("Accepted At"), null=True, blank=True)
    
#     completed = models.BooleanField(_("Completed"), default=False)
#     completed_at = models.DateTimeField(_("Completed At"), null=True, blank=True)
    
#     notes = models.TextField(_("Notes"), blank=True)
    
#     class Meta:
#         verbose_name = _("Exam Invitation")
#         verbose_name_plural = _("Exam Invitations")
#         unique_together = ['exam', 'user']
#         indexes = [
#             models.Index(fields=['exam', 'user']),
#             models.Index(fields=['expires_at']),
#         ]
    
#     def __str__(self):
#         return f"Invitation for {self.user.username} - {self.exam.name}"
    
#     def is_valid(self):
#         """Check if invitation is still valid."""
#         if self.completed:
#             return False
#         if self.expires_at and timezone.now() > self.expires_at:
#             return False
#         return True


# ==================== ANALYTICS & PERFORMANCE ====================

# class ExamAnalytics(models.Model):
#     """
#     Comprehensive analytics for each exam.
#     """
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     exam = models.OneToOneField(
#         Exam,
#         on_delete=models.CASCADE,
#         related_name='analytics'
#     )
    
#     # Attempt Statistics
#     total_attempts = models.PositiveIntegerField(default=0)
#     completed_attempts = models.PositiveIntegerField(default=0)
#     unique_test_takers = models.PositiveIntegerField(default=0)
    
#     # Score Statistics
#     average_score = models.FloatField(default=0.0)
#     median_score = models.FloatField(default=0.0)
#     highest_score = models.FloatField(default=0.0)
#     lowest_score = models.FloatField(default=0.0)
#     pass_rate = models.FloatField(default=0.0)
    
#     # Time Statistics
#     average_time_minutes = models.FloatField(default=0.0)
#     median_time_minutes = models.FloatField(default=0.0)
    
#     # Question Statistics
#     easiest_question_id = models.UUIDField(null=True, blank=True)
#     hardest_question_id = models.UUIDField(null=True, blank=True)
    
#     # Performance Distribution
#     score_distribution = models.JSONField(
#         default=dict,
#         blank=True,
#         help_text="Distribution of scores in ranges"
#     )
    
#     last_calculated = models.DateTimeField(_("Last Calculated"), auto_now=True)
#     created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    
#     class Meta:
#         verbose_name = _("Exam Analytics")
#         verbose_name_plural = _("Exam Analytics")
    
#     def __str__(self):
#         return f"Analytics for: {self.exam.name}"


# class UserExamPerformance(models.Model):
#     """
#     Track individual user performance across all their exam attempts.
#     """
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     user = models.ForeignKey(
#         settings.AUTH_USER_MODEL,
#         on_delete=models.CASCADE,
#         related_name='exam_performance'
#     )
#     exam = models.ForeignKey(
#         Exam,
#         on_delete=models.CASCADE,
#         related_name='user_performances'
#     )
    
#     # Best Performance
#     best_score = models.FloatField(default=0.0)
#     best_attempt = models.ForeignKey(
#         ExamAttempt,
#         on_delete=models.SET_NULL,
#         null=True,
#         blank=True,
#         related_name='+'
#     )
    
#     # Aggregate Statistics
#     attempts_count = models.PositiveIntegerField(default=0)
#     average_score = models.FloatField(default=0.0)
#     improvement_rate = models.FloatField(default=0.0, help_text="Score improvement per attempt")
    
#     # Time Statistics
#     average_time_minutes = models.FloatField(default=0.0)
#     total_study_time_minutes = models.FloatField(default=0.0)
    
#     # Category Performance (JSON)
#     category_scores = models.JSONField(
#         default=dict,
#         blank=True,
#         help_text="Scores by category"
#     )
    
#     # Status
#     passed = models.BooleanField(default=False)
#     passed_at = models.DateTimeField(null=True, blank=True)
    
#     last_attempt_at = models.DateTimeField(null=True, blank=True)
#     created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
#     updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    
#     class Meta:
#         verbose_name = _("User Exam Performance")
#         verbose_name_plural = _("User Exam Performances")
#         unique_together = ['user', 'exam']
#         indexes = [
#             models.Index(fields=['user', 'exam']),
#             models.Index(fields=['best_score']),
#         ]
    
#     def __str__(self):
#         return f"{self.user.username} - {self.exam.name}"


# # ==================== GRADING & RUBRICS ====================

# class GradingRubric(models.Model):
#     """
#     Grading criteria for essay questions and manual grading.
#     """
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     exam = models.ForeignKey(
#         Exam,
#         on_delete=models.CASCADE,
#         related_name='grading_rubrics'
#     )
#     question = models.ForeignKey(
#         'quiz_core.Question',
#         on_delete=models.CASCADE,
#         related_name='grading_rubrics'
#     )
    
#     name = models.CharField(_("Name"), max_length=200)
#     description = models.TextField(_("Description"), blank=True)
    
#     # Criteria (JSON array of objects)
#     criteria = models.JSONField(
#         default=list,
#         help_text="List of grading criteria with points"
#     )
    
#     max_points = models.PositiveSmallIntegerField(_("Max Points"), default=10)
    
#     created_by = models.ForeignKey(
#         settings.AUTH_USER_MODEL,
#         on_delete=models.SET_NULL,
#         null=True,
#         related_name='created_rubrics'
#     )
    
#     created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
#     updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    
#     class Meta:
#         verbose_name = _("Grading Rubric")
#         verbose_name_plural = _("Grading Rubrics")
#         unique_together = ['exam', 'question']
    
#     def __str__(self):
#         return f"{self.name} - {self.question.text[:50]}"


# class ManualGrade(models.Model):
#     """
#     Manual grades for essay questions and subjective answers.
#     """
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     user_answer = models.OneToOneField(
#         UserAnswer,
#         on_delete=models.CASCADE,
#         related_name='manual_grade'
#     )
    
#     graded_by = models.ForeignKey(
#         settings.AUTH_USER_MODEL,
#         on_delete=models.SET_NULL,
#         null=True,
#         related_name='manual_graded_answers'
#     )
    
#     points_awarded = models.FloatField(_("Points Awarded"))
#     max_points = models.FloatField(_("Max Points"))
    
#     feedback = models.TextField(_("Feedback"), blank=True)
#     rubric_scores = models.JSONField(
#         default=dict,
#         blank=True,
#         help_text="Scores for each rubric criterion"
#     )
    
#     graded_at = models.DateTimeField(_("Graded At"), auto_now_add=True)
#     updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    
#     class Meta:
#         verbose_name = _("Manual Grade")
#         verbose_name_plural = _("Manual Grades")
    
#     def __str__(self):
#         return f"Grade for {self.user_answer.user.username}"
    
#     @property
#     def percentage(self):
#         """Calculate percentage score."""
#         if self.max_points == 0:
#             return 0.0
#         return (self.points_awarded / self.max_points) * 100


# # ==================== PROCTORING & SECURITY ====================

# class ExamSession(models.Model):
#     """
#     Track individual exam session with security monitoring.
#     """
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     attempt = models.OneToOneField(
#         ExamAttempt,
#         on_delete=models.CASCADE,
#         related_name='session'
#     )
    
#     # Session Info
#     session_key = models.CharField(_("Session Key"), max_length=100, unique=True)
#     ip_address = models.GenericIPAddressField(_("IP Address"))
#     user_agent = models.TextField(_("User Agent"))
    
#     # Device Info
#     device_type = models.CharField(_("Device Type"), max_length=50, blank=True)
#     browser = models.CharField(_("Browser"), max_length=100, blank=True)
#     os = models.CharField(_("Operating System"), max_length=100, blank=True)
    
#     # Security Flags
#     tab_switches = models.PositiveIntegerField(_("Tab Switches"), default=0)
#     copy_attempts = models.PositiveIntegerField(_("Copy Attempts"), default=0)
#     paste_attempts = models.PositiveIntegerField(_("Paste Attempts"), default=0)
#     fullscreen_exits = models.PositiveIntegerField(_("Fullscreen Exits"), default=0)
    
#     # Timestamps
#     started_at = models.DateTimeField(_("Started At"), auto_now_add=True)
#     last_activity = models.DateTimeField(_("Last Activity"), auto_now=True)
#     ended_at = models.DateTimeField(_("Ended At"), null=True, blank=True)
    
#     # Flags
#     is_suspicious = models.BooleanField(_("Is Suspicious"), default=False)
#     is_flagged = models.BooleanField(_("Is Flagged"), default=False)
    
#     class Meta:
#         verbose_name = _("Exam Session")
#         verbose_name_plural = _("Exam Sessions")
#         indexes = [
#             models.Index(fields=['attempt']),
#             models.Index(fields=['session_key']),
#         ]
    
#     def __str__(self):
#         return f"Session: {self.attempt.user.username} - {self.attempt.exam.name}"
    
#     def flag_suspicious(self):
#         """Mark session as suspicious."""
#         self.is_suspicious = True
#         self.is_flagged = True
#         self.save()


# class ProctorLog(models.Model):
#     """
#     Detailed log of proctoring events.
#     """
#     EVENT_TYPES = [
#         ('tab_switch', _('Tab Switch')),
#         ('copy', _('Copy Attempt')),
#         ('paste', _('Paste Attempt')),
#         ('fullscreen_exit', _('Fullscreen Exit')),
#         ('idle', _('Idle Time')),
#         ('suspicious', _('Suspicious Activity')),
#         ('other', _('Other')),
#     ]
    
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     session = models.ForeignKey(
#         ExamSession,
#         on_delete=models.CASCADE,
#         related_name='proctor_logs'
#     )
    
#     event_type = models.CharField(
#         _("Event Type"),
#         max_length=20,
#         choices=EVENT_TYPES
#     )
#     description = models.TextField(_("Description"), blank=True)
    
#     # Additional data (JSON)
#     metadata = models.JSONField(default=dict, blank=True)
    
#     timestamp = models.DateTimeField(_("Timestamp"), auto_now_add=True)
    
#     class Meta:
#         verbose_name = _("Proctor Log")
#         verbose_name_plural = _("Proctor Logs")
#         ordering = ['-timestamp']
#         indexes = [
#             models.Index(fields=['session', '-timestamp']),
#             models.Index(fields=['event_type']),
#         ]
    
#     def __str__(self):
#         return f"{self.get_event_type_display()} - {self.timestamp}"


# ==================== CERTIFICATES & ACHIEVEMENTS ====================

# class ExamCertificate(models.Model):
#     """
#     Auto-generated certificates for passed exams.
#     """
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     attempt = models.OneToOneField(
#         ExamAttempt,
#         on_delete=models.CASCADE,
#         related_name='certificate'
#     )
    
#     certificate_number = models.CharField(
#         _("Certificate Number"),
#         max_length=50,
#         unique=True,
#         blank=True
#     )
    
#     # Certificate Data
#     user_name = models.CharField(_("User Name"), max_length=200)
#     exam_name = models.CharField(_("Exam Name"), max_length=255)
#     score = models.FloatField(_("Score"))
#     completion_date = models.DateField(_("Completion Date"))
    
#     # PDF Generation
#     pdf_file = models.FileField(
#         _("PDF File"),
#         upload_to='certificates/',
#         null=True,
#         blank=True
#     )
#     generated_at = models.DateTimeField(_("Generated At"), null=True, blank=True)
    
#     # Verification
#     verification_code = models.CharField(
#         _("Verification Code"),
#         max_length=20,
#         unique=True,
#         blank=True
#     )
    
#     # Validity
#     expires_at = models.DateField(_("Expires At"), null=True, blank=True)
#     is_revoked = models.BooleanField(_("Is Revoked"), default=False)
#     revoked_at = models.DateTimeField(_("Revoked At"), null=True, blank=True)
#     revoked_reason = models.TextField(_("Revoked Reason"), blank=True)
    
#     created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    
#     class Meta:
#         verbose_name = _("Exam Certificate")
#         verbose_name_plural = _("Exam Certificates")
#         indexes = [
#             models.Index(fields=['certificate_number']),
#             models.Index(fields=['verification_code']),
#         ]
    
#     def __str__(self):
#         return f"Certificate #{self.certificate_number} - {self.user_name}"
    
#     def save(self, *args, **kwargs):
#         if not self.certificate_number:
#             # Generate unique certificate number
#             import random
#             import string
#             self.certificate_number = 'CERT-' + ''.join(random.choices(string.ascii_uppercase + string.digits, k=10))
        
#         if not self.verification_code:
#             # Generate verification code
#             import random
#             import string
#             self.verification_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        
#         super().save(*args, **kwargs)


# ==================== FEEDBACK & IMPROVEMENT ====================

class ExamFeedback(models.Model):
    """
    Student feedback on exams.
    """
    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    attempt = models.OneToOneField(
        ExamAttempt,
        on_delete=models.CASCADE,
        related_name='student_feedback'
    )
    
    # Ratings
    difficulty_rating = models.PositiveSmallIntegerField(
        _("Difficulty Rating"),
        choices=RATING_CHOICES,
        help_text="1=Too Easy, 5=Too Hard"
    )
    quality_rating = models.PositiveSmallIntegerField(
        _("Quality Rating"),
        choices=RATING_CHOICES,
        help_text="1=Poor, 5=Excellent"
    )
    time_adequate = models.BooleanField(
        _("Time Was Adequate"),
        default=True
    )
    
    # Comments
    comments = models.TextField(_("Comments"), blank=True)
    suggested_improvements = models.TextField(
        _("Suggested Improvements"),
        blank=True
    )
    
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    
    class Meta:
        verbose_name = _("Exam Feedback")
        verbose_name_plural = _("Exam Feedback")
    
    def __str__(self):
        return f"Feedback from {self.attempt.user.username}"


# ==================== TIME MANAGEMENT ====================

class ExamTimer(models.Model):
    """
    Individual timer for each exam attempt.
    Tracks time spent and enforces limits.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    attempt = models.OneToOneField(
        ExamAttempt,
        on_delete=models.CASCADE,
        related_name='timer'
    )
    
    time_limit_minutes = models.PositiveIntegerField(
        _("Time Limit (minutes)"),
        null=True,
        blank=True
    )
    
    started_at = models.DateTimeField(_("Started At"))
    paused_at = models.DateTimeField(_("Paused At"), null=True, blank=True)
    resumed_at = models.DateTimeField(_("Resumed At"), null=True, blank=True)
    
    time_elapsed_seconds = models.PositiveIntegerField(
        _("Time Elapsed (seconds)"),
        default=0
    )
    time_paused_seconds = models.PositiveIntegerField(
        _("Time Paused (seconds)"),
        default=0
    )
    
    is_paused = models.BooleanField(_("Is Paused"), default=False)
    is_expired = models.BooleanField(_("Is Expired"), default=False)
    
    expires_at = models.DateTimeField(_("Expires At"), null=True, blank=True)
    
    class Meta:
        verbose_name = _("Exam Timer")
        verbose_name_plural = _("Exam Timers")
    
    def __str__(self):
        return f"Timer for {self.attempt.user.username}"
    
    @property
    def time_remaining_seconds(self):
        """Calculate time remaining."""
        if not self.time_limit_minutes:
            return None
        
        total_allowed = self.time_limit_minutes * 60
        return max(0, total_allowed - self.time_elapsed_seconds)
    
    @property
    def is_time_up(self):
        """Check if time is up."""
        if not self.time_limit_minutes:
            return False
        return self.time_remaining_seconds == 0



class Dialect(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class DictionaryEntry(models.Model):
    term_latin = models.CharField(max_length=255)
    term_tifinagh = models.CharField(max_length=255, blank=True, null=True)
    dialect = models.ForeignKey(Dialect, on_delete=models.CASCADE)
    part_of_speech = models.CharField(max_length=50)
    translation_en = models.CharField(max_length=255)
    translation_fr = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return self.term_latin




class ExamSettings(models.Model):
    """
    Advanced configuration for exams.
    Time limits, passing scores, retake policies, etc.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    exam = models.OneToOneField(
        Exam,
        on_delete=models.CASCADE,
        related_name='settings'
    )
    
    # Time Management
    time_limit_minutes = models.PositiveIntegerField(
        _("Time Limit (minutes)"),
        null=True,
        blank=True,
        help_text="Leave blank for no time limit"
    )
    extra_time_percent = models.PositiveSmallIntegerField(
        _("Extra Time (%)"),
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Extra time for students with accommodations"
    )
    
    # Scoring
    passing_score = models.PositiveSmallIntegerField(
        _("Passing Score (%)"),
        default=60,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    allow_partial_credit = models.BooleanField(_("Allow Partial Credit"), default=False)
    
    # Retake Policy
    max_attempts = models.PositiveSmallIntegerField(
        _("Max Attempts"),
        default=1,
        help_text="0 = unlimited"
    )
    retake_delay_hours = models.PositiveIntegerField(
        _("Retake Delay (hours)"),
        default=0,
        help_text="Hours to wait before retaking"
    )
    show_correct_answers = models.BooleanField(
        _("Show Correct Answers"),
        default=True,
        help_text="Show correct answers after completion"
    )
    show_correct_after_minutes = models.PositiveIntegerField(
        _("Show Correct After (minutes)"),
        default=0,
        help_text="Minutes to wait before showing correct answers. 0 = immediately"
    )
    
    # Scheduling
    start_time = models.DateTimeField(_("Start Time"), null=True, blank=True)
    end_time = models.DateTimeField(_("End Time"), null=True, blank=True)
    
    # Display Options
    show_results_immediately = models.BooleanField(_("Show Results Immediately"), default=True)
    show_score_breakdown = models.BooleanField(_("Show Score Breakdown"), default=True)
    show_question_feedback = models.BooleanField(_("Show Question Feedback"), default=True)
    
    # Proctoring
    require_webcam = models.BooleanField(_("Require Webcam"), default=False)
    lock_browser = models.BooleanField(_("Lock Browser"), default=False)
    detect_tab_switches = models.BooleanField(_("Detect Tab Switches"), default=False)
    prevent_copy_paste = models.BooleanField(_("Prevent Copy/Paste"), default=False)
    
    # Randomization
    randomize_questions = models.BooleanField(_("Randomize Questions"), default=False)
    randomize_choices = models.BooleanField(_("Randomize Choices"), default=False)
    
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    
    class Meta:
        verbose_name = _("Exam Settings")
        verbose_name_plural = _("Exam Settings")
    
    def __str__(self):
        return f"Settings for: {self.exam.name}"
    
    def is_available(self):
        """Check if exam is currently available."""
        now = timezone.now()
        if self.start_time and now < self.start_time:
            return False
        if self.end_time and now > self.end_time:
            return False
        return True
    
    def can_retake(self, user):
        """Check if user can retake the exam."""
        attempts = ExamAttempt.objects.filter(exam=self.exam, user=user).count()
        
        if self.max_attempts == 0:  # Unlimited
            return True
        
        if attempts >= self.max_attempts:
            return False
        
        # Check retake delay
        if self.retake_delay_hours > 0:
            last_attempt = ExamAttempt.objects.filter(
                exam=self.exam, user=user
            ).order_by('-completed_at').first()
            
            if last_attempt and last_attempt.completed_at:
                time_since = timezone.now() - last_attempt.completed_at
                required_delay = timedelta(hours=self.retake_delay_hours)
                if time_since < required_delay:
                    return False
        
        return True


class ExamInvitation(models.Model):
    """
    Invite specific users to take exams.
    For scheduled, targeted assessments.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    exam = models.ForeignKey(
        Exam,
        on_delete=models.CASCADE,
        related_name='invitations'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='exam_invitations'
    )
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='sent_exam_invitations'
    )
    
    invited_at = models.DateTimeField(_("Invited At"), auto_now_add=True)
    expires_at = models.DateTimeField(_("Expires At"), null=True, blank=True)
    
    accepted = models.BooleanField(_("Accepted"), default=False)
    accepted_at = models.DateTimeField(_("Accepted At"), null=True, blank=True)
    
    completed = models.BooleanField(_("Completed"), default=False)
    completed_at = models.DateTimeField(_("Completed At"), null=True, blank=True)
    
    notes = models.TextField(_("Notes"), blank=True)
    
    class Meta:
        verbose_name = _("Exam Invitation")
        verbose_name_plural = _("Exam Invitations")
        unique_together = ['exam', 'user']
        indexes = [
            models.Index(fields=['exam', 'user']),
            models.Index(fields=['expires_at']),
        ]
    
    def __str__(self):
        return f"Invitation for {self.user.username} - {self.exam.name}"
    
    def is_valid(self):
        """Check if invitation is still valid."""
        if self.completed:
            return False
        if self.expires_at and timezone.now() > self.expires_at:
            return False
        return True


# ==================== ANALYTICS & PERFORMANCE ====================

class ExamAnalytics(models.Model):
    """
    Comprehensive analytics for each exam.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    exam = models.OneToOneField(
        Exam,
        on_delete=models.CASCADE,
        related_name='analytics'
    )
    
    # Attempt Statistics
    total_attempts = models.PositiveIntegerField(default=0)
    completed_attempts = models.PositiveIntegerField(default=0)
    unique_test_takers = models.PositiveIntegerField(default=0)
    
    # Score Statistics
    average_score = models.FloatField(default=0.0)
    median_score = models.FloatField(default=0.0)
    highest_score = models.FloatField(default=0.0)
    lowest_score = models.FloatField(default=0.0)
    pass_rate = models.FloatField(default=0.0)
    
    # Time Statistics
    average_time_minutes = models.FloatField(default=0.0)
    median_time_minutes = models.FloatField(default=0.0)
    
    # Question Statistics
    easiest_question_id = models.UUIDField(null=True, blank=True)
    hardest_question_id = models.UUIDField(null=True, blank=True)
    
    # Performance Distribution
    score_distribution = models.JSONField(
        default=dict,
        blank=True,
        help_text="Distribution of scores in ranges"
    )
    
    last_calculated = models.DateTimeField(_("Last Calculated"), auto_now=True)
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    
    class Meta:
        verbose_name = _("Exam Analytics")
        verbose_name_plural = _("Exam Analytics")
    
    def __str__(self):
        return f"Analytics for: {self.exam.name}"


class UserExamPerformance(models.Model):
    """
    Track individual user performance across all their exam attempts.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='exam_performance'
    )
    exam = models.ForeignKey(
        Exam,
        on_delete=models.CASCADE,
        related_name='user_performances'
    )
    
    # Best Performance
    best_score = models.FloatField(default=0.0)
    best_attempt = models.ForeignKey(
        ExamAttempt,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+'
    )
    
    # Aggregate Statistics
    attempts_count = models.PositiveIntegerField(default=0)
    average_score = models.FloatField(default=0.0)
    improvement_rate = models.FloatField(default=0.0, help_text="Score improvement per attempt")
    
    # Time Statistics
    average_time_minutes = models.FloatField(default=0.0)
    total_study_time_minutes = models.FloatField(default=0.0)
    
    # Category Performance (JSON)
    category_scores = models.JSONField(
        default=dict,
        blank=True,
        help_text="Scores by category"
    )
    
    # Status
    passed = models.BooleanField(default=False)
    passed_at = models.DateTimeField(null=True, blank=True)
    
    last_attempt_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    
    class Meta:
        verbose_name = _("User Exam Performance")
        verbose_name_plural = _("User Exam Performances")
        unique_together = ['user', 'exam']
        indexes = [
            models.Index(fields=['user', 'exam']),
            models.Index(fields=['best_score']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.exam.name}"


# ==================== GRADING & RUBRICS ====================

class GradingRubric(models.Model):
    """
    Grading criteria for essay questions and manual grading.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    exam = models.ForeignKey(
        Exam,
        on_delete=models.CASCADE,
        related_name='grading_rubrics'
    )
    question = models.ForeignKey(
        'quiz_core.Question',
        on_delete=models.CASCADE,
        related_name='grading_rubrics'
    )
    
    name = models.CharField(_("Name"), max_length=200)
    description = models.TextField(_("Description"), blank=True)
    
    # Criteria (JSON array of objects)
    criteria = models.JSONField(
        default=list,
        help_text="List of grading criteria with points"
    )
    
    max_points = models.PositiveSmallIntegerField(_("Max Points"), default=10)
    
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_rubrics'
    )
    
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    
    class Meta:
        verbose_name = _("Grading Rubric")
        verbose_name_plural = _("Grading Rubrics")
        unique_together = ['exam', 'question']
    
    def __str__(self):
        return f"{self.name} - {self.question.text[:50]}"


class ManualGrade(models.Model):
    """
    Manual grades for essay questions and subjective answers.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_answer = models.OneToOneField(
        UserAnswer,
        on_delete=models.CASCADE,
        related_name='manual_grade'
    )
    
    graded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='graded_answers'
    )
    
    points_awarded = models.FloatField(_("Points Awarded"))
    max_points = models.FloatField(_("Max Points"))
    
    feedback = models.TextField(_("Feedback"), blank=True)
    rubric_scores = models.JSONField(
        default=dict,
        blank=True,
        help_text="Scores for each rubric criterion"
    )
    
    graded_at = models.DateTimeField(_("Graded At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    
    class Meta:
        verbose_name = _("Manual Grade")
        verbose_name_plural = _("Manual Grades")
    
    def __str__(self):
        return f"Grade for {self.user_answer.user.username}"
    
    @property
    def percentage(self):
        """Calculate percentage score."""
        if self.max_points == 0:
            return 0.0
        return (self.points_awarded / self.max_points) * 100


# ==================== PROCTORING & SECURITY ====================

class ExamSession(models.Model):
    """
    Track individual exam session with security monitoring.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    attempt = models.OneToOneField(
        ExamAttempt,
        on_delete=models.CASCADE,
        related_name='session'
    )
    
    # Session Info
    session_key = models.CharField(_("Session Key"), max_length=100, unique=True)
    ip_address = models.GenericIPAddressField(_("IP Address"))
    user_agent = models.TextField(_("User Agent"))
    
    # Device Info
    device_type = models.CharField(_("Device Type"), max_length=50, blank=True)
    browser = models.CharField(_("Browser"), max_length=100, blank=True)
    os = models.CharField(_("Operating System"), max_length=100, blank=True)
    
    # Security Flags
    tab_switches = models.PositiveIntegerField(_("Tab Switches"), default=0)
    copy_attempts = models.PositiveIntegerField(_("Copy Attempts"), default=0)
    paste_attempts = models.PositiveIntegerField(_("Paste Attempts"), default=0)
    fullscreen_exits = models.PositiveIntegerField(_("Fullscreen Exits"), default=0)
    
    # Timestamps
    started_at = models.DateTimeField(_("Started At"), auto_now_add=True)
    last_activity = models.DateTimeField(_("Last Activity"), auto_now=True)
    ended_at = models.DateTimeField(_("Ended At"), null=True, blank=True)
    
    # Flags
    is_suspicious = models.BooleanField(_("Is Suspicious"), default=False)
    is_flagged = models.BooleanField(_("Is Flagged"), default=False)
    
    class Meta:
        verbose_name = _("Exam Session")
        verbose_name_plural = _("Exam Sessions")
        indexes = [
            models.Index(fields=['attempt']),
            models.Index(fields=['session_key']),
        ]
    
    def __str__(self):
        return f"Session: {self.attempt.user.username} - {self.attempt.exam.name}"
    
    def flag_suspicious(self):
        """Mark session as suspicious."""
        self.is_suspicious = True
        self.is_flagged = True
        self.save()


class ProctorLog(models.Model):
    """
    Detailed log of proctoring events.
    """
    EVENT_TYPES = [
        ('tab_switch', _('Tab Switch')),
        ('copy', _('Copy Attempt')),
        ('paste', _('Paste Attempt')),
        ('fullscreen_exit', _('Fullscreen Exit')),
        ('idle', _('Idle Time')),
        ('suspicious', _('Suspicious Activity')),
        ('other', _('Other')),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(
        ExamSession,
        on_delete=models.CASCADE,
        related_name='proctor_logs'
    )
    
    event_type = models.CharField(
        _("Event Type"),
        max_length=20,
        choices=EVENT_TYPES
    )
    description = models.TextField(_("Description"), blank=True)
    
    # Additional data (JSON)
    metadata = models.JSONField(default=dict, blank=True)
    
    timestamp = models.DateTimeField(_("Timestamp"), auto_now_add=True)
    
    class Meta:
        verbose_name = _("Proctor Log")
        verbose_name_plural = _("Proctor Logs")
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['session', '-timestamp']),
            models.Index(fields=['event_type']),
        ]
    
    def __str__(self):
        return f"{self.get_event_type_display()} - {self.timestamp}"


# ==================== CERTIFICATES & ACHIEVEMENTS ====================

class ExamCertificate(models.Model):
    """
    Auto-generated certificates for passed exams.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    attempt = models.OneToOneField(
        ExamAttempt,
        on_delete=models.CASCADE,
        related_name='certificate'
    )
    
    certificate_number = models.CharField(
        _("Certificate Number"),
        max_length=50,
        unique=True,
        blank=True
    )
    
    # Certificate Data
    user_name = models.CharField(_("User Name"), max_length=200)
    exam_name = models.CharField(_("Exam Name"), max_length=255)
    score = models.FloatField(_("Score"))
    completion_date = models.DateField(_("Completion Date"))
    
    # PDF Generation
    pdf_file = models.FileField(
        _("PDF File"),
        upload_to='certificates/',
        null=True,
        blank=True
    )
    generated_at = models.DateTimeField(_("Generated At"), null=True, blank=True)
    
    # Verification
    verification_code = models.CharField(
        _("Verification Code"),
        max_length=20,
        unique=True,
        blank=True
    )
    
    # Validity
    expires_at = models.DateField(_("Expires At"), null=True, blank=True)
    is_revoked = models.BooleanField(_("Is Revoked"), default=False)
    revoked_at = models.DateTimeField(_("Revoked At"), null=True, blank=True)
    revoked_reason = models.TextField(_("Revoked Reason"), blank=True)
    
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    
    class Meta:
        verbose_name = _("Exam Certificate")
        verbose_name_plural = _("Exam Certificates")
        indexes = [
            models.Index(fields=['certificate_number']),
            models.Index(fields=['verification_code']),
        ]
    
    def __str__(self):
        return f"Certificate #{self.certificate_number} - {self.user_name}"
    
    def save(self, *args, **kwargs):
        if not self.certificate_number:
            # Generate unique certificate number
            import random
            import string
            self.certificate_number = 'CERT-' + ''.join(random.choices(string.ascii_uppercase + string.digits, k=10))
        
        if not self.verification_code:
            # Generate verification code
            import random
            import string
            self.verification_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        
        super().save(*args, **kwargs)



class SharedExam(models.Model):
    pass