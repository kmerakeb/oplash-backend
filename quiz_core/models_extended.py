# # quiz_core/models_extended.py
# """
# Extended Models for Quiz Core - Enterprise Edition
# ==================================================
# Advanced models for analytics, collaboration, and quality management.

# These models extend the base quiz_core.models with enterprise features:
# - Question analytics and performance tracking
# - Collaborative review system
# - Quality assurance and feedback
# - Question versioning and history
# - Access control and audit logging
# """

# from django.db import models
# from django.conf import settings
# from django.core.validators import MinValueValidator, MaxValueValidator
# from django.utils.translation import gettext_lazy as _
# from django.utils import timezone
# import uuid
# import json

# from .models import Question, Choice, Category


# # ==================== ANALYTICS MODELS ====================

# class QuestionAnalytics(models.Model):
#     """
#     Comprehensive analytics for each question.
#     Tracks usage, performance, and quality metrics.
#     """
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     question = models.OneToOneField(
#         Question,
#         on_delete=models.CASCADE,
#         related_name='analytics'
#     )
    
#     # Usage Statistics
#     times_used = models.PositiveIntegerField(_("Times Used"), default=0)
#     times_answered = models.PositiveIntegerField(_("Times Answered"), default=0)
#     times_correct = models.PositiveIntegerField(_("Times Correct"), default=0)
#     times_skipped = models.PositiveIntegerField(_("Times Skipped"), default=0)
    
#     # Performance Metrics (0-1 scale)
#     difficulty_score = models.FloatField(
#         _("Difficulty Score"),
#         default=0.5,
#         validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
#         help_text="0 = easy, 1 = difficult"
#     )
#     discrimination_index = models.FloatField(
#         _("Discrimination Index"),
#         default=0.0,
#         validators=[MinValueValidator(-1.0), MaxValueValidator(1.0)],
#         help_text="How well question differentiates high/low performers"
#     )
    
#     # Time Statistics
#     avg_time_seconds = models.FloatField(_("Average Time (seconds)"), default=0.0)
#     median_time_seconds = models.FloatField(_("Median Time (seconds)"), default=0.0)
    
#     # Quality Metrics
#     quality_score = models.FloatField(
#         _("Quality Score"),
#         default=0.5,
#         validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
#         help_text="Overall question quality (0-1)"
#     )
#     clarity_score = models.FloatField(
#         _("Clarity Score"),
#         default=0.5,
#         validators=[MinValueValidator(0.0), MaxValueValidator(1.0)]
#     )
    
#     # Feedback Counts
#     positive_feedback_count = models.PositiveIntegerField(default=0)
#     negative_feedback_count = models.PositiveIntegerField(default=0)
#     reported_issues_count = models.PositiveIntegerField(default=0)
    
#     # Timestamps
#     last_calculated = models.DateTimeField(_("Last Calculated"), auto_now=True)
#     created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    
#     class Meta:
#         verbose_name = _("Question Analytics")
#         verbose_name_plural = _("Question Analytics")
#         indexes = [
#             models.Index(fields=['difficulty_score']),
#             models.Index(fields=['quality_score']),
#             models.Index(fields=['times_used']),
#         ]
    
#     def __str__(self):
#         return f"Analytics for: {self.question.text[:50]}"
    
#     @property
#     def success_rate(self):
#         """Calculate percentage of correct answers."""
#         if self.times_answered == 0:
#             return 0.0
#         return (self.times_correct / self.times_answered) * 100
    
#     @property
#     def skip_rate(self):
#         """Calculate percentage of times skipped."""
#         total = self.times_answered + self.times_skipped
#         if total == 0:
#             return 0.0
#         return (self.times_skipped / total) * 100
    
#     def update_difficulty(self):
#         """Recalculate difficulty score based on success rate."""
#         if self.times_answered >= 10:  # Need minimum attempts
#             # Difficulty = 1 - success_rate (inverted)
#             self.difficulty_score = 1 - (self.success_rate / 100)
#             self.save()


# class CategoryAnalytics(models.Model):
#     """Analytics aggregated at category level."""
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     category = models.OneToOneField(
#         Category,
#         on_delete=models.CASCADE,
#         related_name='analytics'
#     )
    
#     # Statistics
#     total_questions = models.PositiveIntegerField(default=0)
#     total_attempts = models.PositiveIntegerField(default=0)
#     avg_success_rate = models.FloatField(default=0.0)
#     avg_difficulty = models.FloatField(default=0.5)
    
#     # Popularity
#     views_count = models.PositiveIntegerField(default=0)
#     unique_users = models.PositiveIntegerField(default=0)
    
#     # Quality
#     avg_quality_score = models.FloatField(default=0.5)
#     questions_need_review = models.PositiveIntegerField(default=0)
    
#     last_calculated = models.DateTimeField(auto_now=True)
    
#     class Meta:
#         verbose_name = _("Category Analytics")
#         verbose_name_plural = _("Category Analytics")
    
#     def __str__(self):
#         return f"Analytics for: {self.category.name}"


# class AnswerPattern(models.Model):
#     """Track which choices are selected and their patterns."""
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     question = models.ForeignKey(
#         Question,
#         on_delete=models.CASCADE,
#         related_name='answer_patterns'
#     )
#     choice = models.ForeignKey(
#         Choice,
#         on_delete=models.CASCADE,
#         related_name='selection_patterns'
#     )
    
#     # Pattern Data
#     selection_count = models.PositiveIntegerField(default=0)
#     percentage = models.FloatField(default=0.0)
    
#     # Analysis
#     is_distractor_effective = models.BooleanField(default=True)
#     pattern_notes = models.TextField(blank=True)
    
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)
    
#     class Meta:
#         verbose_name = _("Answer Pattern")
#         verbose_name_plural = _("Answer Patterns")
#         unique_together = ['question', 'choice']
    
#     def __str__(self):
#         return f"{self.choice.text} - {self.percentage}%"


# # ==================== VERSIONING ====================

# class QuestionVersion(models.Model):
#     """Track all changes to questions for audit and rollback."""
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     question = models.ForeignKey(
#         Question,
#         on_delete=models.CASCADE,
#         related_name='versions'
#     )
    
#     version_number = models.PositiveIntegerField(_("Version Number"))
    
#     # Snapshot Data (JSON)
#     question_data = models.JSONField(_("Question Data"))
#     choices_data = models.JSONField(_("Choices Data"))
    
#     # Change Tracking
#     changed_by = models.ForeignKey(
#         settings.AUTH_USER_MODEL,
#         on_delete=models.SET_NULL,
#         null=True,
#         related_name='question_versions_created'
#     )
#     change_reason = models.TextField(_("Change Reason"), blank=True)
#     change_type = models.CharField(
#         _("Change Type"),
#         max_length=20,
#         choices=[
#             ('created', 'Created'),
#             ('updated', 'Updated'),
#             ('choices', 'Choices Modified'),
#             ('metadata', 'Metadata Updated'),
#         ],
#         default='updated'
#     )
    
#     created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    
#     class Meta:
#         verbose_name = _("Question Version")
#         verbose_name_plural = _("Question Versions")
#         ordering = ['-version_number']
#         indexes = [
#             models.Index(fields=['question', '-version_number']),
#         ]
    
#     def __str__(self):
#         return f"v{self.version_number} - {self.question.text[:50]}"


# # ==================== COLLABORATION & REVIEW ====================

# class QuestionReview(models.Model):
#     """Peer review system for question quality."""
#     STATUS_CHOICES = [
#         ('pending', _('Pending Review')),
#         ('approved', _('Approved')),
#         ('rejected', _('Rejected')),
#         ('needs_revision', _('Needs Revision')),
#     ]
    
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     question = models.ForeignKey(
#         Question,
#         on_delete=models.CASCADE,
#         related_name='reviews_list'
#     )
#     reviewer = models.ForeignKey(
#         settings.AUTH_USER_MODEL,
#         on_delete=models.CASCADE,
#         related_name='question_reviews'
#     )
    
#     status = models.CharField(
#         _("Status"),
#         max_length=20,
#         choices=STATUS_CHOICES,
#         default='pending'
#     )
    
#     # Review Scores (1-5)
#     clarity_rating = models.PositiveSmallIntegerField(
#         _("Clarity"),
#         validators=[MinValueValidator(1), MaxValueValidator(5)],
#         null=True,
#         blank=True
#     )
#     difficulty_rating = models.PositiveSmallIntegerField(
#         _("Difficulty"),
#         validators=[MinValueValidator(1), MaxValueValidator(5)],
#         null=True,
#         blank=True
#     )
#     relevance_rating = models.PositiveSmallIntegerField(
#         _("Relevance"),
#         validators=[MinValueValidator(1), MaxValueValidator(5)],
#         null=True,
#         blank=True
#     )
    
#     # Feedback
#     comments = models.TextField(_("Comments"), blank=True)
#     suggestions = models.TextField(_("Suggestions"), blank=True)
    
#     # Timestamps
#     created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
#     completed_at = models.DateTimeField(_("Completed At"), null=True, blank=True)
    
#     class Meta:
#         verbose_name = _("Question Review")
#         verbose_name_plural = _("Question Reviews")
#         unique_together = ['question', 'reviewer']
    
#     def __str__(self):
#         return f"Review by {self.reviewer.username} - {self.get_status_display()}"
    
#     @property
#     def overall_rating(self):
#         """Calculate average rating."""
#         ratings = [r for r in [self.clarity_rating, self.difficulty_rating, self.relevance_rating] if r]
#         return sum(ratings) / len(ratings) if ratings else 0


# class QuestionComment(models.Model):
#     """Discussion threads on questions."""
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     question = models.ForeignKey(
#         Question,
#         on_delete=models.CASCADE,
#         related_name='comments'
#     )
#     author = models.ForeignKey(
#         settings.AUTH_USER_MODEL,
#         on_delete=models.CASCADE,
#         related_name='question_comments'
#     )
#     parent = models.ForeignKey(
#         'self',
#         on_delete=models.CASCADE,
#         null=True,
#         blank=True,
#         related_name='replies'
#     )
    
#     content = models.TextField(_("Content"))
#     is_resolved = models.BooleanField(_("Resolved"), default=False)
    
#     # Reactions
#     upvotes = models.PositiveIntegerField(default=0)
#     downvotes = models.PositiveIntegerField(default=0)
    
#     created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
#     updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    
#     class Meta:
#         verbose_name = _("Question Comment")
#         verbose_name_plural = _("Question Comments")
#         ordering = ['created_at']
    
#     def __str__(self):
#         return f"Comment by {self.author.username} on {self.question.text[:30]}"


# class ReviewComment(models.Model):
#     """Comments on question reviews."""
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     review = models.ForeignKey(
#         QuestionReview,
#         on_delete=models.CASCADE,
#         related_name='comments_list'
#     )
#     author = models.ForeignKey(
#         settings.AUTH_USER_MODEL,
#         on_delete=models.CASCADE,
#         related_name='review_comments'
#     )
    
#     content = models.TextField(_("Content"))
#     is_resolved = models.BooleanField(_("Resolved"), default=False)
    
#     created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
#     updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    
#     class Meta:
#         verbose_name = _("Review Comment")
#         verbose_name_plural = _("Review Comments")
#         ordering = ['created_at']
    
#     def __str__(self):
#         return f"Comment by {self.author.username} on Review {self.review.id}"


# # ==================== QUALITY & FEEDBACK ====================

# class QuestionFeedback(models.Model):
#     """User feedback on questions."""
#     FEEDBACK_TYPES = [
#         ('typo', _('Typo/Grammar')),
#         ('unclear', _('Unclear Question')),
#         ('wrong_answer', _('Wrong Answer')),
#         ('outdated', _('Outdated Information')),
#         ('too_easy', _('Too Easy')),
#         ('too_hard', _('Too Hard')),
#         ('other', _('Other')),
#     ]
    
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     question = models.ForeignKey(
#         Question,
#         on_delete=models.CASCADE,
#         related_name='feedback'
#     )
#     user = models.ForeignKey(
#         settings.AUTH_USER_MODEL,
#         on_delete=models.SET_NULL,
#         null=True,
#         related_name='question_feedback'
#     )
    
#     feedback_type = models.CharField(
#         _("Feedback Type"),
#         max_length=20,
#         choices=FEEDBACK_TYPES
#     )
#     feedback_text = models.TextField(_("Description"), blank=True)
    
#     # Status
#     is_resolved = models.BooleanField(_("Resolved"), default=False)
#     resolved_by = models.ForeignKey(
#         settings.AUTH_USER_MODEL,
#         on_delete=models.SET_NULL,
#         null=True,
#         blank=True,
#         related_name='resolved_feedback'
#     )
#     resolution_notes = models.TextField(_("Resolution Notes"), blank=True)
    
#     created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
#     resolved_at = models.DateTimeField(_("Resolved At"), null=True, blank=True)
    
#     class Meta:
#         verbose_name = _("Question Feedback")
#         verbose_name_plural = _("Question Feedback")
#         indexes = [
#             models.Index(fields=['is_resolved', 'created_at']),
#         ]
    
#     def __str__(self):
#         return f"{self.get_feedback_type_display()} - {self.question.text[:30]}"


# class QuestionDifficulty(models.Model):
#     """AI-powered difficulty rating."""
#     DIFFICULTY_LEVELS = [
#         ('beginner', _('Beginner')),
#         ('intermediate', _('Intermediate')),
#         ('advanced', _('Advanced')),
#         ('expert', _('Expert')),
#     ]
    
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     question = models.OneToOneField(
#         Question,
#         on_delete=models.CASCADE,
#         related_name='difficulty'
#     )
    
#     # Calculated Difficulty
#     calculated_level = models.CharField(
#         _("Calculated Level"),
#         max_length=20,
#         choices=DIFFICULTY_LEVELS,
#         default='intermediate'
#     )
#     confidence_score = models.FloatField(
#         _("Confidence Score"),
#         default=0.5,
#         validators=[MinValueValidator(0.0), MaxValueValidator(1.0)]
#     )
    
#     # Factors
#     complexity_score = models.FloatField(default=0.5)
#     cognitive_load = models.FloatField(default=0.5)
#     prerequisite_knowledge = models.TextField(blank=True)
    
#     # AI Analysis
#     ai_analysis = models.JSONField(_("AI Analysis"), default=dict, blank=True)
#     analyzed_at = models.DateTimeField(_("Analyzed At"), auto_now=True)
    
#     created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    
#     class Meta:
#         verbose_name = _("Question Difficulty")
#         verbose_name_plural = _("Question Difficulties")
    
#     def __str__(self):
#         return f"{self.get_calculated_level_display()} - {self.question.text[:50]}"


# # ==================== ORGANIZATION ====================

# class QuestionPool(models.Model):
#     """Curated sets of questions."""
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     name = models.CharField(_("Name"), max_length=200)
#     description = models.TextField(_("Description"), blank=True)
    
#     questions = models.ManyToManyField(
#         Question,
#         related_name='pools',
#         through='QuestionPoolMembership'
#     )
    
#     # Metadata
#     created_by = models.ForeignKey(
#         settings.AUTH_USER_MODEL,
#         on_delete=models.CASCADE,
#         related_name='question_pools'
#     )
#     is_public = models.BooleanField(_("Public"), default=False)
#     is_active = models.BooleanField(_("Active"), default=True)
    
#     # Statistics
#     total_questions = models.PositiveIntegerField(default=0)
#     avg_difficulty = models.FloatField(default=0.5)
    
#     created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
#     updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    
#     class Meta:
#         verbose_name = _("Question Pool")
#         verbose_name_plural = _("Question Pools")
#         indexes = [
#             models.Index(fields=['is_public', 'is_active']),
#         ]
    
#     def __str__(self):
#         return self.name


# class QuestionPoolMembership(models.Model):
#     """Through model for Question-Pool relationship."""
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     pool = models.ForeignKey(QuestionPool, on_delete=models.CASCADE)
#     question = models.ForeignKey(Question, on_delete=models.CASCADE)
    
#     order = models.PositiveIntegerField(default=0)
#     added_by = models.ForeignKey(
#         settings.AUTH_USER_MODEL,
#         on_delete=models.SET_NULL,
#         null=True
#     )
#     added_at = models.DateTimeField(auto_now_add=True)
    
#     class Meta:
#         ordering = ['order']
#         unique_together = ['pool', 'question']


# # ==================== ACCESS CONTROL ====================

# class QuestionAccessLog(models.Model):
#     """Audit trail for question access."""
#     ACTION_CHOICES = [
#         ('view', _('Viewed')),
#         ('edit', _('Edited')),
#         ('delete', _('Deleted')),
#         ('export', _('Exported')),
#         ('duplicate', _('Duplicated')),
#         ('create', _('Created')),
#     ]
    
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     question = models.ForeignKey(
#         Question,
#         on_delete=models.CASCADE,
#         related_name='access_logs'
#     )
#     user = models.ForeignKey(
#         settings.AUTH_USER_MODEL,
#         on_delete=models.SET_NULL,
#         null=True
#     )
    
#     action = models.CharField(
#         _("Action"),
#         max_length=20,
#         choices=ACTION_CHOICES
#     )
#     ip_address = models.GenericIPAddressField(_("IP Address"), null=True)
#     user_agent = models.TextField(_("User Agent"), blank=True)
    
#     # Context
#     details = models.JSONField(_("Details"), default=dict, blank=True)
    
#     timestamp = models.DateTimeField(_("Timestamp"), auto_now_add=True)
    
#     class Meta:
#         verbose_name = _("Question Access Log")
#         verbose_name_plural = _("Question Access Logs")
#         indexes = [
#             models.Index(fields=['question', '-timestamp']),
#             models.Index(fields=['user', '-timestamp']),
#         ]
    
#     def __str__(self):
#         return f"{self.user.username if self.user else 'Anonymous'} - {self.get_action_display()}"


# class QuestionCollaboration(models.Model):
#     """Multi-user collaboration on questions."""
#     PERMISSION_LEVELS = [
#         ('view', _('View Only')),
#         ('edit', _('Can Edit')),
#         ('admin', _('Full Admin')),
#     ]
    
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     question = models.ForeignKey(
#         Question,
#         on_delete=models.CASCADE,
#         related_name='collaborations'
#     )
#     editor = models.ForeignKey(
#         settings.AUTH_USER_MODEL,
#         on_delete=models.CASCADE,
#         related_name='question_collaborations'
#     )
    
#     permission_level = models.CharField(
#         _("Permission Level"),
#         max_length=20,
#         choices=PERMISSION_LEVELS,
#         default='view'
#     )
    
#     can_edit = models.BooleanField(_("Can Edit"), default=False)
#     can_review = models.BooleanField(_("Can Review"), default=False)
#     can_delete = models.BooleanField(_("Can Delete"), default=False)
    
#     invited_at = models.DateTimeField(_("Invited At"), auto_now_add=True)
#     accepted_at = models.DateTimeField(_("Accepted At"), null=True, blank=True)
#     is_active = models.BooleanField(_("Is Active"), default=True)
    
#     class Meta:
#         verbose_name = _("Question Collaboration")
#         verbose_name_plural = _("Question Collaborations")
#         unique_together = ['question', 'editor']
    
#     def __str__(self):
#         return f"{self.editor.username} - {self.get_permission_level_display()}"


# # ==================== IMPORT/EXPORT ====================

# class BulkImportLog(models.Model):
#     """Track bulk question imports."""
#     STATUS_CHOICES = [
#         ('pending', _('Pending')),
#         ('processing', _('Processing')),
#         ('completed', _('Completed')),
#         ('failed', _('Failed')),
#         ('partial', _('Partially Completed')),
#     ]
    
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     uploaded_by = models.ForeignKey(
#         settings.AUTH_USER_MODEL,
#         on_delete=models.CASCADE,
#         related_name='bulk_imports'
#     )
    
#     file_name = models.CharField(_("File Name"), max_length=255)
#     file_path = models.FileField(_("File"), upload_to='imports/')
#     file_type = models.CharField(
#         _("File Type"),
#         max_length=20,
#         choices=[
#             ('csv', 'CSV'),
#             ('json', 'JSON'),
#             ('xlsx', 'Excel'),
#             ('xml', 'XML'),
#         ]
#     )
    
#     status = models.CharField(
#         _("Status"),
#         max_length=20,
#         choices=STATUS_CHOICES,
#         default='pending'
#     )
    
#     # Statistics
#     total_rows = models.PositiveIntegerField(default=0)
#     successful_imports = models.PositiveIntegerField(default=0)
#     failed_imports = models.PositiveIntegerField(default=0)
    
#     # Results
#     error_log = models.JSONField(_("Error Log"), default=list, blank=True)
#     import_summary = models.JSONField(_("Summary"), default=dict, blank=True)
    
#     started_at = models.DateTimeField(_("Started At"), auto_now_add=True)
#     completed_at = models.DateTimeField(_("Completed At"), null=True, blank=True)
    
#     class Meta:
#         verbose_name = _("Bulk Import Log")
#         verbose_name_plural = _("Bulk Import Logs")
#         ordering = ['-started_at']
    
#     def __str__(self):
#         return f"Import: {self.file_name} - {self.get_status_display()}"
