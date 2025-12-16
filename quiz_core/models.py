#quiz_core/models.py
from django.utils.translation import gettext_lazy as _
from django.db import models
from django.conf import settings
from multiselectfield import MultiSelectField
from ckeditor.fields import RichTextField
from ckeditor_uploader.fields import RichTextUploadingField
from .constants import QuestionTypeChoices
import uuid
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
import uuid
import json
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from .enums import NotificationType
from django.utils.text import slugify
from django.urls import reverse
from .utils import get_default_category

from django.contrib.auth import get_user_model
User = get_user_model()


class Tag(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("Name"),max_length=50)

    class Meta:
        verbose_name = _("Tag")
        verbose_name_plural = _("Tags")

    def __str__(self):
        return self.name

class Category(models.Model):
    """Top-level learning categories (e.g., Languages, Programming)"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, unique=True, db_index=True)
    slug = models.SlugField(max_length=255, unique=True, db_index=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=100, blank=True)  # Icon identifier
    order = models.PositiveIntegerField(default=0, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['order', 'name']
        indexes = [
            models.Index(fields=['is_active', 'order']),
        ]
    
    def __str__(self):
        return self.name

class SubCategory(models.Model):
    """Subcategories within categories (e.g., Spanish, Python Basics)"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    category = models.ForeignKey(
        Category, 
        on_delete=models.CASCADE, 
        related_name='subcategories'
    )
    name = models.CharField(max_length=255, db_index=True)
    slug = models.SlugField(max_length=255, db_index=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=100, blank=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Subcategories"
        unique_together = [['category', 'slug']]
        ordering = ['order', 'name']
        indexes = [
            models.Index(fields=['category', 'is_active', 'order']),
        ]
    
    def __str__(self):
        return f"{self.category.name} > {self.name}"


class Topic(models.Model):
    """Specific topics within subcategories (e.g., Verb Conjugation, Loops)"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    subcategory = models.ForeignKey(
        SubCategory,
        on_delete=models.CASCADE,
        related_name='topics'
    )
    name = models.CharField(max_length=255, db_index=True)
    slug = models.SlugField(max_length=255, db_index=True)
    description = models.TextField(blank=True)
    difficulty_level = models.CharField(
        max_length=20,
        choices=[
            ('beginner', 'Beginner'),
            ('intermediate', 'Intermediate'),
            ('advanced', 'Advanced'),
            ('expert', 'Expert'),
        ],
        default='beginner',
        db_index=True
    )
    estimated_duration_minutes = models.PositiveIntegerField(
        default=30,
        validators=[MinValueValidator(1)]
    )
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True, db_index=True)
    is_premium = models.BooleanField(default=False, db_index=True)
    prerequisites = models.ManyToManyField(
        'self',
        blank=True,
        symmetrical=False,
        related_name='unlocks'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_published = models.BooleanField(default=False, db_index=True)
    is_deleted = models.BooleanField(default=False, db_index=True)
    class Meta:
        unique_together = [['subcategory', 'slug']]
        ordering = ['order', 'name']
        indexes = [
            models.Index(fields=['subcategory', 'is_active', 'order']),
            models.Index(fields=['difficulty_level', 'is_active']),
        ]
    
    def __str__(self):
        return f"{self.subcategory.name} > {self.name}"
    
class Question(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    text = models.TextField(_("Question Text"))
    type = models.CharField(_("Type"),max_length=3, choices=QuestionTypeChoices.choices)
    explanation = models.TextField(_("Explanation"),blank=True, null=True)
    image = models.ImageField(_("Image"),upload_to="questions/images/", blank=True, null=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, verbose_name=_("Category"))
    subcategory = models.ForeignKey(SubCategory, on_delete=models.SET_NULL, null=True, blank=True, verbose_name=_("Subcategory"))
    tags = models.ManyToManyField(Tag, blank=True, verbose_name=_("Tags"))
    created_at = models.DateTimeField(_("Created At"),auto_now_add=True)

    class Meta:
        verbose_name = _("Question")
        verbose_name_plural = _("Questions")

    def __str__(self):
        return self.text[:80]
        # Return first 80 characters of the question text for better readability
        # in the admin panel
    def is_multi_select(self):
        correct_count = self.choices.filter(is_correct=True).count()
        return correct_count > 1
    

class Choice(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="choices", verbose_name=_("Question"))
    text = models.TextField(_("Choice Text"),blank=True, null=True)
    image = models.ImageField(_("Image"),upload_to="choices/images/", blank=True, null=True)
    is_correct = models.BooleanField(_("Is Correct"),default=False)
    order = models.PositiveIntegerField(_("Order"),default=0)

    class Meta:
        verbose_name = _("Choice")
        verbose_name_plural = _("Choices")
    
    def __str__(self):
        return self.text or f"Image Choice for Q{self.question.id}"


class MultipleChoiceQuestion(Question):
    class Meta:
        proxy = True
        verbose_name = _("Multiple Choice Question")
        verbose_name_plural = _("Multiple Choice Questions")


class TrueFalseQuestion(Question):
    class Meta:
        proxy = True
        verbose_name = _("True/False Question")
        verbose_name_plural = _("True/False Questions")


class EssayQuestion(Question):
    class Meta:
        proxy = True
        verbose_name = _("Essay Question")
        verbose_name_plural = _("Essay Questions")

class ImageSelectQuestion(Question):
    class Meta:
        proxy = True
        verbose_name = _("Image Selection Question")
        verbose_name_plural = _("Image Selection Questions")

class OrderingQuestion(Question):
    class Meta:
        proxy = True
        verbose_name = _("Ordering Question")
        verbose_name_plural = _("Ordering Questions")

class ImageLabelQuestion(Question):
    class Meta:
        proxy = True
        verbose_name = _("Image Select with Labels Question")
        verbose_name_plural = _("Image Select with Labels Questions")



class MatchingQuestion(Question):
    class Meta:
        proxy = True
        verbose_name = _("Matching Question")
        verbose_name_plural = _("Matching Questions")


class ForumCategory(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "Forum Categories"
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('discussion_forum:category_detail', args=[self.slug])


class Thread(models.Model):
    STATUS_CHOICES = [
        ('open', 'Open'),
        ('closed', 'Closed'),
        ('archived', 'Archived'),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, blank=True)
    creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_threads')
    category = models.ForeignKey(ForumCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name='threads')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='open')
    is_pinned = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_pinned', '-updated_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        is_new = self._state.adding
        previous_status = None
        if not is_new:
            try:
                original = Thread.objects.get(pk=self.pk)
                previous_status = original.status
            except Thread.DoesNotExist:
                pass
        if not self.slug:
            base_slug = slugify(self.title)
            slug = base_slug
            counter = 1
            while Thread.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug

        if not self.category:
            self.category = get_default_category()

        super().save(*args, **kwargs)
        
        if not is_new and previous_status and previous_status != self.status and self.status in ['closed', 'archived']:
            for subscription in self.subscriptions.all():
                Notification.objects.create(
                    recipient=subscription.user,
                    message=f"The thread '{self.title}' has been marked as {self.status}.",
                    url=self.get_absolute_url()
                )
    def get_absolute_url(self):
        return reverse('discussion_forum:thread_detail', args=[self.slug])


class Post(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    thread = models.ForeignKey(Thread, on_delete=models.CASCADE, related_name='quiz_posts')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='forum_posts')
    content = RichTextField()
    created_at = models.DateTimeField(auto_now_add=True)
    edited_at = models.DateTimeField(auto_now=True)
    is_deleted = models.BooleanField(default=False)
    likes = models.ManyToManyField(User, related_name='liked_posts', blank=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Post by {self.author} on {self.thread.title}"

    def soft_delete(self):
        self.is_deleted = True
        self.save()


class ThreadSubscription(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='subscribed_threads')
    thread = models.ForeignKey(Thread, on_delete=models.CASCADE, related_name='subscriptions')
    subscribed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'thread')
        ordering = ['-subscribed_at']

    def __str__(self):
        return f"{self.user} subscribed to {self.thread}"


class PostEditHistory(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='edit_history')
    content_before = models.TextField()
    edited_at = models.DateTimeField(auto_now_add=True)
    edited_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)

    def __str__(self):
        return f"Edit at {self.edited_at} by {self.edited_by}"

class Notification(models.Model):
    NOTIFICATION_TYPES = [
    ('general', 'General'),
    ('badge', 'Badge Earned'),
    ('topic_completed', 'Topic Completed'),
    ('mention', 'Mention'),
]

    notification_type = models.CharField(
        max_length=100,
        choices=NOTIFICATION_TYPES,
        default="general"
    )

    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications_received")
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="notifications_sent")
    
    message = models.TextField()
    url = models.URLField(blank=True, null=True)

    type = models.CharField(
        max_length=50,
        choices=[(tag.value, tag.name.replace("_", " ").title()) for tag in NotificationType],
        default=NotificationType.GENERAL.value
    )
   #notification_type = models.CharField(max_length=100, default="general")

    # Optional target object (generic relation)
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, null=True, blank=True)
    object_id = models.PositiveIntegerField(null=True, blank=True)
    target = GenericForeignKey('content_type', 'object_id')

    is_read = models.BooleanField(default=False)
    delivered_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.recipient.username}: {self.type}"



class QuestionAnalytics(models.Model):
    """
    Track comprehensive analytics for each question.
    Calculates difficulty, discrimination index, and other psychometric measures.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.OneToOneField(
        Question,
        on_delete=models.CASCADE,
        related_name='analytics'
    )
    
    # Usage Statistics
    times_used = models.PositiveIntegerField(_("Times Used"), default=0)
    times_answered = models.PositiveIntegerField(_("Times Answered"), default=0)
    times_correct = models.PositiveIntegerField(_("Times Correct"), default=0)
    times_skipped = models.PositiveIntegerField(_("Times Skipped"), default=0)
    
    # Performance Metrics
    difficulty_score = models.FloatField(
        _("Difficulty Score"),
        default=0.5,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="0 = easy, 1 = difficult"
    )
    discrimination_index = models.FloatField(
        _("Discrimination Index"),
        default=0.0,
        validators=[MinValueValidator(-1.0), MaxValueValidator(1.0)],
        help_text="How well question differentiates high/low performers"
    )
    
    # Time Statistics
    avg_time_seconds = models.FloatField(_("Average Time (seconds)"), default=0.0)
    median_time_seconds = models.FloatField(_("Median Time (seconds)"), default=0.0)
    
    # Quality Metrics
    quality_score = models.FloatField(
        _("Quality Score"),
        default=0.5,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="Overall question quality (0-1)"
    )
    clarity_score = models.FloatField(
        _("Clarity Score"),
        default=0.5,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)]
    )
    
    # Feedback
    positive_feedback_count = models.PositiveIntegerField(default=0)
    negative_feedback_count = models.PositiveIntegerField(default=0)
    reported_issues_count = models.PositiveIntegerField(default=0)
    
    # Timestamps
    last_calculated = models.DateTimeField(_("Last Calculated"), auto_now=True)
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    
    class Meta:
        verbose_name = _("Question Analytics")
        verbose_name_plural = _("Question Analytics")
        indexes = [
            models.Index(fields=['difficulty_score']),
            models.Index(fields=['quality_score']),
            models.Index(fields=['times_used']),
        ]
    
    def __str__(self):
        return f"Analytics for: {self.question.text[:50]}"
    
    @property
    def success_rate(self):
        """Calculate percentage of correct answers."""
        if self.times_answered == 0:
            return 0.0
        return (self.times_correct / self.times_answered) * 100
    
    @property
    def skip_rate(self):
        """Calculate percentage of times skipped."""
        total = self.times_answered + self.times_skipped
        if total == 0:
            return 0.0
        return (self.times_skipped / total) * 100
    
    def update_difficulty(self):
        """Recalculate difficulty score based on success rate."""
        if self.times_answered >= 10:  # Need minimum attempts
            # Difficulty = 1 - success_rate (inverted)
            self.difficulty_score = 1 - (self.success_rate / 100)
            self.save()


class CategoryAnalytics(models.Model):
    """Track analytics for categories to identify weak areas."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    category = models.OneToOneField(
        Category,
        on_delete=models.CASCADE,
        related_name='analytics'
    )
    
    # Statistics
    total_questions = models.PositiveIntegerField(default=0)
    total_attempts = models.PositiveIntegerField(default=0)
    avg_success_rate = models.FloatField(default=0.0)
    avg_difficulty = models.FloatField(default=0.5)
    
    # Popularity
    views_count = models.PositiveIntegerField(default=0)
    unique_users = models.PositiveIntegerField(default=0)
    
    # Quality
    avg_quality_score = models.FloatField(default=0.5)
    questions_need_review = models.PositiveIntegerField(default=0)
    
    last_calculated = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _("Category Analytics")
        verbose_name_plural = _("Category Analytics")
        indexes = [
            models.Index(fields=['total_questions']),
            models.Index(fields=['avg_difficulty']),
        ]
    
    def __str__(self):
        return f"Analytics for: {self.category.name}"


class AnswerPattern(models.Model):
    """Track common wrong answers and patterns."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='answer_patterns'
    )
    choice = models.ForeignKey(
        Choice,
        on_delete=models.CASCADE,
        related_name='selection_patterns'
    )
    
    # Pattern Data
    selection_count = models.PositiveIntegerField(default=0)
    percentage = models.FloatField(default=0.0)
    
    # Analysis
    is_distractor_effective = models.BooleanField(default=True)
    pattern_notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _("Answer Pattern")
        verbose_name_plural = _("Answer Patterns")
        unique_together = ['question', 'choice']
        indexes = [
            models.Index(fields=['selection_count']),
        ]
    
    def __str__(self):
        return f"{self.choice.text} - {self.percentage}%"


# ==================== VERSIONING & HISTORY ====================

class QuestionVersion(models.Model):
    """Track all changes to questions for audit and rollback."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='versions'
    )
    
    version_number = models.PositiveIntegerField(_("Version Number"))
    
    # Snapshot Data (JSON)
    question_data = models.JSONField(_("Question Data"))
    choices_data = models.JSONField(_("Choices Data"))
    
    # Change Tracking
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='question_versions_created'
    )
    change_reason = models.TextField(_("Change Reason"), blank=True)
    change_type = models.CharField(
        _("Change Type"),
        max_length=20,
        choices=[
            ('created', 'Created'),
            ('updated', 'Updated'),
            ('choices', 'Choices Modified'),
            ('metadata', 'Metadata Updated'),
        ],
        default='updated'
    )
    
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    
    class Meta:
        verbose_name = _("Question Version")
        verbose_name_plural = _("Question Versions")
        ordering = ['-version_number']
        indexes = [
            models.Index(fields=['question', '-version_number']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"v{self.version_number} - {self.question.text[:50]}"


# ==================== COLLABORATION & REVIEW ====================

class QuestionReview(models.Model):
    """Peer review system for question quality."""
    STATUS_CHOICES = [
        ('pending', _('Pending Review')),
        ('approved', _('Approved')),
        ('rejected', _('Rejected')),
        ('needs_revision', _('Needs Revision')),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='reviews_list'
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='question_reviews'
    )

    status = models.CharField(
        _("Status"),
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )
    
    # Review Scores (1-5)
    clarity_rating = models.PositiveSmallIntegerField(
        _("Clarity"),
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        null=True,
        blank=True
    )
    difficulty_rating = models.PositiveSmallIntegerField(
        _("Difficulty"),
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        null=True,
        blank=True
    )
    relevance_rating = models.PositiveSmallIntegerField(
        _("Relevance"),
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        null=True,
        blank=True
    )
    review_status = models.TextField(_("Review Status"), blank=True)

    review_notes = models.TextField(_("Review Notes"), blank=True)
    quality_rating = models.FloatField(
        _("Quality Rating"),
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)]
    )

    # Feedback
    comments = models.TextField(_("Comments"), blank=True)
    suggestions = models.TextField(_("Suggestions"), blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    completed_at = models.DateTimeField(_("Completed At"), null=True, blank=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)

    class Meta:
        verbose_name = _("Question Review")
        verbose_name_plural = _("Question Reviews")
        unique_together = ['question', 'reviewer']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"Review by {self.reviewer.username} - {self.get_status_display()}"
    
    @property
    def overall_rating(self):
        """Calculate average rating."""
        ratings = [r for r in [self.clarity_rating, self.difficulty_rating, self.relevance_rating] if r]
        return sum(ratings) / len(ratings) if ratings else 0


class QuestionComment(models.Model):
    """Discussion threads on questions."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='comments'
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='question_comments'
    )
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='replies'
    )
    
    content = models.TextField(_("Content"))
    is_resolved = models.BooleanField(_("Resolved"), default=False)
    
    # Reactions
    upvotes = models.PositiveIntegerField(default=0)
    downvotes = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    
    class Meta:
        verbose_name = _("Question Comment")
        verbose_name_plural = _("Question Comments")
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['question', 'created_at']),
        ]
    
    def __str__(self):
        return f"Comment by {self.author.username} on {self.question.text[:30]}"


# ==================== QUALITY & FEEDBACK ====================

class QuestionFeedback(models.Model):
    """User feedback on questions."""
    FEEDBACK_TYPES = [
        ('typo', _('Typo/Grammar')),
        ('unclear', _('Unclear Question')),
        ('wrong_answer', _('Wrong Answer')),
        ('outdated', _('Outdated Information')),
        ('too_easy', _('Too Easy')),
        ('too_hard', _('Too Hard')),
        ('other', _('Other')),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='feedback'
    )

    feedback_text = models.TextField(_("Feedback Text"), blank=True)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='question_feedback'
    )
    
    feedback_type = models.CharField(
        _("Feedback Type"),
        max_length=20,
        choices=FEEDBACK_TYPES
    )
    description = models.TextField(_("Description"), blank=True)
    
    # Status
    is_resolved = models.BooleanField(_("Resolved"), default=False)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resolved_feedback'
    )
    resolution_notes = models.TextField(_("Resolution Notes"), blank=True)
    
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    resolved_at = models.DateTimeField(_("Resolved At"), null=True, blank=True)
    
    class Meta:
        verbose_name = _("Question Feedback")
        verbose_name_plural = _("Question Feedback")
        indexes = [
            models.Index(fields=['is_resolved', 'created_at']),
            models.Index(fields=['feedback_type']),
        ]
    
    def __str__(self):
        return f"{self.get_feedback_type_display()} - {self.question.text[:30]}"


class QuestionDifficulty(models.Model):
    """AI-powered difficulty rating and adjustment."""
    DIFFICULTY_LEVELS = [
        ('beginner', _('Beginner')),
        ('intermediate', _('Intermediate')),
        ('advanced', _('Advanced')),
        ('expert', _('Expert')),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.OneToOneField(
        Question,
        on_delete=models.CASCADE,
        related_name='difficulty'
    )
    
    # Calculated Difficulty
    calculated_level = models.CharField(
        _("Calculated Level"),
        max_length=20,
        choices=DIFFICULTY_LEVELS,
        default='intermediate'
    )
    confidence_score = models.FloatField(
        _("Confidence Score"),
        default=0.5,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)]
    )
    
    # Factors
    complexity_score = models.FloatField(default=0.5)
    cognitive_load = models.FloatField(default=0.5)
    prerequisite_knowledge = models.TextField(blank=True)
    
    # AI Analysis
    ai_analysis = models.JSONField(_("AI Analysis"), default=dict, blank=True)
    analyzed_at = models.DateTimeField(_("Analyzed At"), auto_now=True)
    
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    
    class Meta:
        verbose_name = _("Question Difficulty")
        verbose_name_plural = _("Question Difficulties")
    
    def __str__(self):
        return f"{self.get_calculated_level_display()} - {self.question.text[:50]}"


# ==================== ORGANIZATION & MANAGEMENT ====================

class QuestionPool(models.Model):
    """Curated sets of questions for specific purposes."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("Name"), max_length=200)
    description = models.TextField(_("Description"), blank=True)
    
    questions = models.ManyToManyField(
        Question,
        related_name='pools',
        through='QuestionPoolMembership'
    )
    
    # Metadata
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='question_pools'
    )
    is_public = models.BooleanField(_("Public"), default=False)
    is_active = models.BooleanField(_("Active"), default=True)
    
    # Statistics
    total_questions = models.PositiveIntegerField(default=0)
    avg_difficulty = models.FloatField(default=0.5)
    
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    
    class Meta:
        verbose_name = _("Question Pool")
        verbose_name_plural = _("Question Pools")
        indexes = [
            models.Index(fields=['is_public', 'is_active']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return self.name


class QuestionPoolMembership(models.Model):
    """Through model for Question-Pool relationship."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pool = models.ForeignKey(QuestionPool, on_delete=models.CASCADE)
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    
    order = models.PositiveIntegerField(default=0)
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True
    )
    added_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['order']
        unique_together = ['pool', 'question']


# ==================== SECURITY & ACCESS ====================

class QuestionAccessLog(models.Model):
    """Audit trail for question access."""
    ACTION_CHOICES = [
        ('view', _('Viewed')),
        ('edit', _('Edited')),
        ('delete', _('Deleted')),
        ('export', _('Exported')),
        ('duplicate', _('Duplicated')),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='access_logs'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True
    )
    
    action = models.CharField(
        _("Action"),
        max_length=20,
        choices=ACTION_CHOICES
    )
    ip_address = models.GenericIPAddressField(_("IP Address"), null=True)
    user_agent = models.TextField(_("User Agent"), blank=True)
    
    # Context
    details = models.JSONField(_("Details"), default=dict, blank=True)
    
    timestamp = models.DateTimeField(_("Timestamp"), auto_now_add=True)
    
    class Meta:
        verbose_name = _("Question Access Log")
        verbose_name_plural = _("Question Access Logs")
        indexes = [
            models.Index(fields=['question', '-timestamp']),
            models.Index(fields=['user', '-timestamp']),
            models.Index(fields=['action', '-timestamp']),
        ]
    
    def __str__(self):
        return f"{self.user.username if self.user else 'Anonymous'} - {self.get_action_display()}"


# ==================== IMPORT/EXPORT ====================

class BulkImportLog(models.Model):
    """Track bulk question imports."""
    STATUS_CHOICES = [
        ('pending', _('Pending')),
        ('processing', _('Processing')),
        ('completed', _('Completed')),
        ('failed', _('Failed')),
        ('partial', _('Partially Completed')),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='bulk_imports'
    )
    
    file_name = models.CharField(_("File Name"), max_length=255)
    file_path = models.FileField(_("File"), upload_to='imports/')
    file_type = models.CharField(
        _("File Type"),
        max_length=20,
        choices=[
            ('csv', 'CSV'),
            ('json', 'JSON'),
            ('xlsx', 'Excel'),
            ('xml', 'XML'),
        ]
    )
    
    status = models.CharField(
        _("Status"),
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )
    
    # Statistics
    total_rows = models.PositiveIntegerField(default=0)
    successful_imports = models.PositiveIntegerField(default=0)
    failed_imports = models.PositiveIntegerField(default=0)
    
    # Results
    error_log = models.JSONField(_("Error Log"), default=list, blank=True)
    import_summary = models.JSONField(_("Summary"), default=dict, blank=True)
    
    started_at = models.DateTimeField(_("Started At"), auto_now_add=True)
    completed_at = models.DateTimeField(_("Completed At"), null=True, blank=True)
    
    class Meta:
        verbose_name = _("Bulk Import Log")
        verbose_name_plural = _("Bulk Import Logs")
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['status', '-started_at']),
        ]
    
    def __str__(self):
        return f"Import: {self.file_name} - {self.get_status_display()}"


class ReviewComment(models.Model):
    """Comments on question reviews for collaboration."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    review = models.ForeignKey(
        QuestionReview,
        on_delete=models.CASCADE,
        related_name='comments_list'
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='review_comments'
    )
    
    content = models.TextField(_("Content"))
    
    commenter = models.CharField(_("Commenter Role"), max_length=50)
    comment_text = models.TextField(_("Comment Text"))

    is_resolved = models.BooleanField(_("Resolved"), default=False)

    
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    
    class Meta:
        verbose_name = _("Review Comment")
        verbose_name_plural = _("Review Comments")
        ordering = ['created_at']
    
    def __str__(self):
        return f"Comment by {self.author.username} on Review {self.review.id}"
    

class QuestionCollaboration(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="collaborations", verbose_name=_("Question"))
    collaborator = models.ForeignKey(User, on_delete=models.CASCADE, related_name="question_collaborations", verbose_name=_("Collaborator"))
    role = models.CharField(_("Role"), max_length=50)
    joined_at = models.DateTimeField(_("Joined At"),auto_now_add=True)
    editor = models.BooleanField(_("Can Edit"), default=False)
    reviewer = models.BooleanField(_("Can Review"), default=False)
    permission_level = models.CharField(
        _("Permission Level"),
        max_length=20,
        choices=[
            ('view', _('View')),
            ('edit', _('Edit')),
            ('admin', _('Admin')),
        ],
        default='view'
    )

    can_edit = models.BooleanField(_("Can Edit"), default=False)
    can_review = models.BooleanField(_("Can Review"), default=False)
    can_delete = models.BooleanField(_("Can Delete"), default=False)
    invited_at = models.DateTimeField(_("Invited At"), auto_now_add=True)
    accepted_at = models.DateTimeField(_("Accepted At"), null=True, blank=True)
    declined_at = models.DateTimeField(_("Declined At"), null=True, blank=True)

    is_active = models.BooleanField(_("Is Active"), default=True)

    class Meta:
        verbose_name = _("Question Collaboration")
        verbose_name_plural = _("Question Collaborations")

    def __str__(self):
        return f"{self.collaborator.username} - {self.role} on Q{self.question.id}"
    

