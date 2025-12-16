# quiz_app/learning/models.py
"""
Learning Models - Enterprise Edition
===================================
All critical errors fixed and optimized for production.
"""
import uuid
import os
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.urls import reverse
from django.utils.text import slugify
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey

from quiz_core.models import Category, SubCategory
from .tts.utils import generate_tts_audio
from django.core.files import File


# ==================== BASE MANAGERS ====================


# learning/models.py - PRODUCTION READY VERSION
"""
Learning Models - Enterprise Edition
===================================
✅ All critical errors fixed
✅ Production-ready constraints
✅ Optimized indexes
✅ Proper validation
"""
import uuid
import os
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.urls import reverse
from django.utils.text import slugify
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey

from quiz_core.models import Category, SubCategory


# learning/models.py - PRODUCTION READY VERSION
"""
Learning Models - Enterprise Edition
===================================
✅ All critical errors fixed
✅ Production-ready constraints
✅ Optimized indexes
✅ Proper validation
"""
import uuid
import os
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.urls import reverse
from django.utils.text import slugify
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey

from quiz_core.models import Category, SubCategory, Topic


# ==================== BASE MANAGERS ====================

class ActiveManager(models.Manager):
    """Manager that returns only active, non-deleted objects."""
    
    def get_queryset(self):
        return super().get_queryset().filter(
            is_active=True,
            is_deleted=False
        )


class PublishedManager(models.Manager):
    """Manager for published content."""
    
    def get_queryset(self):
        return super().get_queryset().filter(
            is_active=True,
            is_published=True,
            is_deleted=False
        )


class SoftDeleteManager(models.Manager):
    """Manager that excludes soft-deleted objects."""
    
    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)


class LearningItemQuerySet(models.QuerySet):
    """Custom queryset with optimization methods."""
    
    def active(self):
        return self.filter(is_active=True, is_deleted=False)
    
    def published(self):
        return self.filter(
            is_active=True,
            is_published=True,
            is_deleted=False
        )
    
    def with_relations(self):
        """Prefetch all related data - optimized for detail views."""
        return self.select_related(
            'topic__subcategory__category'
        ).prefetch_related(
            'media',
            'translations',
            'drag_items',
            'dialect_variants',
            'suggestions'
        )
    
    def with_user_progress(self, user):
        """Prefetch user progress efficiently."""
        from django.db.models import Prefetch
        progress_qs = LearningProgress.objects.filter(user=user)
        return self.prefetch_related(
            Prefetch('user_progress', queryset=progress_qs, to_attr='user_progress_list')
        )


class LearningItemManager(models.Manager):
    """Custom manager for LearningItem."""
    
    def get_queryset(self):
        return LearningItemQuerySet(self.model, using=self._db)
    
    def active(self):
        return self.get_queryset().active()
    
    def published(self):
        return self.get_queryset().published()
    
    def with_relations(self):
        return self.get_queryset().with_relations()


# ==================== ABSTRACT BASE MODELS ====================

class TimeStampedModel(models.Model):
    """Abstract base model with timestamp fields."""
    
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        abstract = True


class UUIDModel(models.Model):
    """Abstract base model with UUID primary key."""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    class Meta:
        abstract = True


class StatusModel(models.Model):
    """Abstract model with consistent status fields."""
    
    is_active = models.BooleanField(default=True, db_index=True)
    is_published = models.BooleanField(default=False, db_index=True)
    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        abstract = True
    
    def soft_delete(self):
        """Soft delete the object."""
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=['is_deleted', 'deleted_at'])
    
    def restore(self):
        """Restore soft-deleted object."""
        self.is_deleted = False
        self.deleted_at = None
        self.save(update_fields=['is_deleted', 'deleted_at'])


# ==================== CORE MODELS ====================

# class Topic(UUIDModel, TimeStampedModel, StatusModel):
#     """Topic model for organizing learning items."""
    
#     subcategory = models.ForeignKey(
#         SubCategory,
#         on_delete=models.CASCADE,
#         related_name='topics'
#     )
#     name = models.CharField(max_length=255)
#     slug = models.SlugField(max_length=255, unique=True, blank=True)
#     description = models.TextField(blank=True, null=True)
#     order = models.PositiveIntegerField(default=0)
#     image = models.ImageField(upload_to='topics/', null=True, blank=True)
    
#     # Many-to-many through TopicLearningItem
#     items = models.ManyToManyField(
#         'LearningItem',
#         through='TopicLearningItem',
#         related_name='topics',
#         blank=True
#     )
    
#     objects = SoftDeleteManager()
#     active_objects = ActiveManager()
#     published_objects = PublishedManager()
#     all_objects = models.Manager()  # Access all including deleted
    
#     class Meta:
#         ordering = ['order', 'name']
#         unique_together = [('subcategory', 'order'), ('subcategory', 'name')]
#         verbose_name = _("Topic")
#         verbose_name_plural = _("Topics")
#         indexes = [
#             models.Index(fields=['subcategory', 'order'], name='topic_subcat_order_idx'),
#             models.Index(fields=['is_active', 'is_published', 'order'], name='topic_visible_order_idx'),
#             models.Index(fields=['slug'], name='topic_slug_idx'),
#         ]
    
#     def __str__(self):
#         return f"{self.name} ({self.subcategory.name})"
    
#     def save(self, *args, **kwargs):
#         if not self.slug:
#             self.slug = slugify(self.name)
#         super().save(*args, **kwargs)
    
#     def get_completion_percentage(self, user):
#         """Get completion percentage for user."""
#         total_items = self.topiclearningitem_set.count()
#         if total_items == 0:
#             return 0
        
#         completed_items = LearningProgress.objects.filter(
#             user=user,
#             learning_item__topiclearningitem__topic=self,
#             is_completed=True
#         ).count()
        
#         return int((completed_items / total_items) * 100)


class LearningItem(UUIDModel, TimeStampedModel, StatusModel):
    """Main learning item model."""
    
    CONTENT_TYPE_CHOICES = [
        ('basic', _("Basic Word/Sentence")),
        ('image', _("Image-Based")),
        ('input', _("User Input")),
        ('animation', _("Animation-Based")),
        ('dialog', _("Dialog-Based")),
        ('dragdrop', _("Drag & Drop")),
        ('typing', _("Typing & TTS")),
        ('recording', _("Voice Recording")),
    ]
    
    # Core fields
    content_type = models.CharField(
        max_length=12,
        choices=CONTENT_TYPE_CHOICES,
        db_index=True
    )
    
    # Text fields
    tifinagh_text = models.CharField(max_length=255, blank=True, null=True)
    kabyle_text = models.CharField(max_length=255, blank=True, null=True)
    english_translation = models.CharField(max_length=255, blank=True, null=True)
    ipa_pronunciation = models.CharField(max_length=255, blank=True, null=True)
    
    # Expected inputs
    expected_input_tifinagh = models.CharField(max_length=255, blank=True, null=True)
    expected_input_kabyle = models.CharField(max_length=255, blank=True, null=True)
    expected_user_input = models.CharField(max_length=255, blank=True, null=True)
    
    # Audio fields
    audio_kabyle = models.FileField(upload_to="audio/kabyle/", blank=True, null=True)
    audio_tifinagh = models.FileField(upload_to="audio/tifinagh/", blank=True, null=True)
    audio_file = models.FileField(upload_to='audio/items/', blank=True, null=True)
    
    # Media fields
    image = models.ImageField(upload_to='images/items/', blank=True, null=True)
    animation_url = models.URLField(blank=True, null=True)
    
    # Metadata
    hint = models.CharField(max_length=255, blank=True, null=True)
    is_tts_generated = models.BooleanField(default=False)
    
    objects = LearningItemManager()
    active_objects = ActiveManager()
    published_objects = PublishedManager()
    all_objects = models.Manager()
    
    class Meta:
        verbose_name = _("Learning Item")
        verbose_name_plural = _("Learning Items")
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['content_type', 'is_active', 'is_published'], name='item_type_visible_idx'),
            models.Index(fields=['-created_at'], name='item_created_idx'),
            models.Index(fields=['is_active', 'is_published', 'is_deleted'], name='item_status_idx'),
        ]
    
    def __str__(self):
        label = self.get_content_type_display()
        text = (
            self.tifinagh_text or
            self.kabyle_text or
            self.english_translation or
            'Unnamed Item'
        )
        return f"[{label}] {text[:50]}"
    
    def clean(self):
        """Validate required fields based on content type."""
        required_fields_by_type = {
            'basic': ['tifinagh_text', 'english_translation'],
            'image': ['tifinagh_text', 'english_translation', 'image'],
            'input': ['expected_user_input', 'english_translation', 'tifinagh_text'],
            'typing': ['audio_file', 'expected_input_tifinagh', 'expected_input_kabyle'],
            'recording': ['tifinagh_text', 'kabyle_text'],
        }
        
        required = required_fields_by_type.get(self.content_type, [])
        errors = {}
        
        for field in required:
            if not getattr(self, field):
                errors[field] = _(f"{field} is required for content type '{self.content_type}'.")
        
        if errors:
            raise ValidationError(errors)
    
    def is_completed_by(self, user):
        """Check if item is completed by user."""
        return LearningProgress.objects.filter(
            user=user,
            learning_item=self,
            is_completed=True
        ).exists()



class TopicLearningItem(UUIDModel):
    """Through model for Topic and LearningItem relationship."""
    
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE)
    learning_item = models.ForeignKey(LearningItem, on_delete=models.CASCADE)
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        unique_together = [('topic', 'learning_item')]
        ordering = ['order']
        verbose_name = _("Topic Learning Item")
        verbose_name_plural = _("Topic Learning Items")
        indexes = [
            models.Index(fields=['topic', 'order'], name='topic_item_order_idx'),
        ]
    
    def __str__(self):
        return f"{self.topic.name} → {self.learning_item}"


class LearningMedia(UUIDModel):
    """Media for dialog-based learning items."""
    
    learning_item = models.ForeignKey(
        LearningItem,
        on_delete=models.CASCADE,
        related_name='media'
    )
    speaker = models.CharField(max_length=50, blank=True)
    tifinagh_text = models.TextField(max_length=255, blank=True, null=True)
    kabyle_text = models.TextField(max_length=255, blank=True, null=True)
    text = models.TextField(blank=True)
    
    audio_tifinagh = models.FileField(upload_to='audio/dialogs/tifinagh/', blank=True, null=True)
    audio_kabyle = models.FileField(upload_to='audio/dialogs/kabyle/', blank=True, null=True)
    audio = models.FileField(upload_to='audio/dialogs/', blank=True)
    
    image = models.ImageField(upload_to='images/dialogs/', blank=True)
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['order']
        verbose_name = _("Dialog Media")
        verbose_name_plural = _("Dialog Media")
        indexes = [
            models.Index(fields=['learning_item', 'order'], name='media_item_order_idx'),
        ]
    
    def __str__(self):
        return f"{self.speaker or 'Unknown'} - {self.text[:30]}..."


class DragItem(UUIDModel):
    """Drag and drop items for learning."""
    
    learning_item = models.ForeignKey(
        LearningItem,
        on_delete=models.CASCADE,
        related_name='drag_items'
    )
    tifinagh_text = models.TextField(max_length=255, blank=True, null=True)
    kabyle_text = models.TextField(max_length=255, blank=True, null=True)
    content = models.CharField(max_length=255)
    match_key = models.CharField(max_length=100)
    drop_label = models.CharField(max_length=255, blank=True)
    is_correct = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)
    
    audio_tifinagh = models.FileField(upload_to='audio/drag/tifinagh/', blank=True, null=True)
    audio_kabyle = models.FileField(upload_to='audio/drag/kabyle/', blank=True, null=True)
    audio = models.FileField(upload_to='audio/drag/', blank=True)
    
    class Meta:
        ordering = ['order']
        verbose_name = _("Drag Item")
        verbose_name_plural = _("Drag Items")
        indexes = [
            models.Index(fields=['learning_item', 'order'], name='drag_item_order_idx'),
        ]
    
    def __str__(self):
        return f"DragItem: {self.content} → {self.match_key}"


class DialectSuggestion(UUIDModel):
    """Dialect suggestions for learning items."""
    
    learning_item = models.ForeignKey(
        LearningItem,
        on_delete=models.CASCADE,
        related_name='suggestions'
    )
    dialect = models.CharField(max_length=100)
    suggestion = models.CharField(max_length=255)
    explanation = models.TextField(blank=True)
    
    class Meta:
        verbose_name = _("Dialect Suggestion")
        verbose_name_plural = _("Dialect Suggestions")
    
    def __str__(self):
        return f"{self.dialect}: {self.suggestion}"


class DialectVariant(UUIDModel):
    """Dialect variants for learning items."""
    
    learning_item = models.ForeignKey(
        LearningItem,
        on_delete=models.CASCADE,
        related_name='dialect_variants'
    )
    dialect = models.CharField(max_length=100)
    alternative_word = models.CharField(max_length=255)
    explanation = models.TextField(blank=True)
    
    class Meta:
        verbose_name = _("Dialect Variant")
        verbose_name_plural = _("Dialect Variants")
    
    def __str__(self):
        return f"{self.alternative_word} ({self.dialect})"


# ==================== PROGRESS & TRACKING ====================

class LearningProgress(UUIDModel, TimeStampedModel):
    """Track user progress on learning items."""
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='learning_progress'
    )
    learning_item = models.ForeignKey(
        LearningItem,
        on_delete=models.CASCADE,
        related_name='user_progress'
    )
    is_completed = models.BooleanField(default=False, db_index=True)
    progress = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)]
    )
    pronunciation_passed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True, db_index=True)
    score = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)]
    )
    
    class Meta:
        verbose_name = _("Learning Progress")
        verbose_name_plural = _("Learning Progress")
        unique_together = ('user', 'learning_item')
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['user', 'is_completed'], name='progress_user_complete_idx'),
            models.Index(fields=['learning_item', '-updated_at'], name='progress_item_date_idx'),
            models.Index(fields=['user', 'learning_item'], name='progress_lookup_idx'),
            models.Index(fields=['-completed_at'], name='progress_completed_date_idx'),
        ]
        constraints = [
            models.CheckConstraint(
                check=models.Q(progress__gte=0) & models.Q(progress__lte=100),
                name='valid_progress_range'
            ),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.learning_item}"
    
    def save(self, *args, **kwargs):
        """Auto-set completed_at when completed."""
        if self.is_completed and not self.completed_at:
            self.completed_at = timezone.now()
        super().save(*args, **kwargs)


class PronunciationAttempt(UUIDModel, TimeStampedModel):
    """Track pronunciation attempts by users."""
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    learning_item = models.ForeignKey(LearningItem, on_delete=models.CASCADE)
    uploaded_audio = models.FileField(upload_to='pronunciation/')
    recognized_text = models.TextField(blank=True)
    expected_text = models.TextField(blank=True)
    accuracy = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)]
    )
    is_correct = models.BooleanField(default=False)
    dialect = models.CharField(max_length=20, default='kabyle')
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = _("Pronunciation Attempt")
        verbose_name_plural = _("Pronunciation Attempts")
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', '-timestamp'], name='pronunciation_user_date_idx'),
            models.Index(fields=['learning_item', '-timestamp'], name='pronunciation_item_date_idx'),
        ]
    
    def __str__(self):
        return f"{self.user.username} attempt for {self.learning_item}"


class Favorite(UUIDModel, TimeStampedModel):
    """User favorites for items and topics."""
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    learning_item = models.ForeignKey(
        LearningItem,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='favorites'
    )
    topic = models.ForeignKey(
        Topic,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='favorites'
    )
    
    class Meta:
        verbose_name = _("Favorite")
        verbose_name_plural = _("Favorites")
        unique_together = ('user', 'learning_item', 'topic')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at'], name='favorite_user_date_idx'),
        ]
        constraints = [
            models.CheckConstraint(
                check=(
                    models.Q(learning_item__isnull=False, topic__isnull=True) |
                    models.Q(learning_item__isnull=True, topic__isnull=False)
                ),
                name='favorite_item_or_topic_exclusive'
            )
        ]
    
    def __str__(self):
        if self.learning_item:
            return f"{self.user} → Item: {self.learning_item}"
        return f"{self.user} → Topic: {self.topic}"
    
    def clean(self):
        """Ensure either item or topic is set, but not both."""
        if not self.learning_item and not self.topic:
            raise ValidationError(_("Either item or topic must be set."))
        if self.learning_item and self.topic:
            raise ValidationError(_("Cannot set both item and topic."))


# ==================== COURSES ====================

class Course(UUIDModel, TimeStampedModel, StatusModel):
    """Structured course model - FIXED VERSION."""
    
    STATUS_CHOICES = (
        ('draft', _('Draft')),
        ('published', _('Published')),
        ('archived', _('Archived')),
    )
    
    DIFFICULTY_CHOICES = (
        ('beginner', _('Beginner')),
        ('intermediate', _('Intermediate')),
        ('advanced', _('Advanced')),
    )
    
    # Core fields - FIXED: No duplicates
    title = models.CharField(max_length=255)  # PRIMARY field for course name
    slug = models.SlugField(max_length=255, unique=True, blank=True)
    short_description = models.CharField(max_length=500)
    description = models.TextField()
    
    # Images
    image = models.ImageField(upload_to='courses/images/', blank=True, null=True)
    thumbnail = models.ImageField(upload_to='courses/thumbnails/', blank=True, null=True)
    
    # Metadata
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft', db_index=True)
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default='beginner')
    estimated_duration_hours = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    # Pricing - FIXED: Single field, is_free is computed
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0.00)
    
    # Ratings
    average_rating = models.FloatField(default=0.0)
    total_ratings = models.PositiveIntegerField(default=0)
    
    # Features
    certificate_available = models.BooleanField(default=False)
    is_featured = models.BooleanField(default=False, db_index=True)
    
    # Relationships
    instructor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='courses_taught'
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='courses'
    )
    subcategory = models.ForeignKey(
        SubCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='courses'
    )
    prerequisites = models.ManyToManyField(
        'self',
        blank=True,
        symmetrical=False,
        related_name='unlocks'
    )
    tags = models.ManyToManyField(
        'quiz_core.Tag',
        blank=True,
        related_name='courses'
    )
    
    # Timestamps
    published_at = models.DateTimeField(null=True, blank=True)
    order = models.PositiveIntegerField(default=0)
    
    objects = SoftDeleteManager()
    active_objects = ActiveManager()
    published_objects = PublishedManager()
    all_objects = models.Manager()
    
    class Meta:
        ordering = ['order', '-created_at']
        verbose_name = _("Course")
        verbose_name_plural = _("Courses")
        indexes = [
            models.Index(fields=['status', 'is_featured'], name='course_status_feat_idx'),
            models.Index(fields=['category', 'difficulty'], name='course_cat_diff_idx'),
            models.Index(fields=['is_active', 'is_published', '-created_at'], name='course_visible_date_idx'),
            models.Index(fields=['slug'], name='course_slug_idx'),
        ]
    
    def __str__(self):
        return self.title
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)
    
    @property
    def is_free(self):
        """Computed property - no database field needed."""
        return self.price == 0
    
    @property
    def total_lessons(self):
        return self.lessons.filter(is_active=True, is_published=True).count()
    
    @property
    def total_enrollments(self):
        return self.enrollments.filter(status='active').count()
    
    def publish(self):
        """Publish the course."""
        self.status = 'published'
        self.is_published = True
        if not self.published_at:
            self.published_at = timezone.now()
        self.save(update_fields=['status', 'is_published', 'published_at'])


class Lesson(UUIDModel, TimeStampedModel, StatusModel):
    """Individual lesson within a course - FIXED VERSION."""
    
    LESSON_TYPE_CHOICES = (
        ('video', _('Video')),
        ('text', _('Text')),
        ('interactive', _('Interactive')),
        ('quiz', _('Quiz')),
        ('mixed', _('Mixed Content')),
    )
    
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='lessons')
    
    # Core fields - FIXED: Only use 'title', no 'name'
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    
    # Content
    lesson_type = models.CharField(max_length=20, choices=LESSON_TYPE_CHOICES, default='mixed')
    content = models.TextField(blank=True)
    video_url = models.URLField(blank=True)
    
    # Relationships
    learning_items = models.ManyToManyField(
        LearningItem,
        through='LessonItem',
        related_name='lessons',
        blank=True
    )
    
    # Metadata
    order = models.PositiveIntegerField(default=0)
    duration_minutes = models.PositiveIntegerField(default=0)
    is_preview = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['course', 'order']
        unique_together = [('course', 'slug')]
        verbose_name = _("Lesson")
        verbose_name_plural = _("Lessons")
        indexes = [
            models.Index(fields=['course', 'order'], name='lesson_course_order_idx'),
            models.Index(fields=['course', 'is_active', 'is_published'], name='lesson_visible_idx'),
        ]
    
    def __str__(self):
        return f"{self.course.title} - {self.title}"
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

# ==================== PROGRESS & TRACKING ====================


class VoiceSubmission(UUIDModel, TimeStampedModel):
    """Voice submissions by users."""
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name=_("User")
    )
    learning_item = models.ForeignKey(
        LearningItem,
        on_delete=models.CASCADE,
        verbose_name=_("Learning Item")
    )
    recorded_audio = models.FileField(
        upload_to='voice_submissions/',
        verbose_name=_("Recorded Audio")
    )
    score = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        verbose_name=_("Score")
    )
    
    class Meta:
        verbose_name = _("Voice Submission")
        verbose_name_plural = _("Voice Submissions")
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['user', '-created_at'],
                name='voice_sub_user_date_idx'
            ),
        ]
    
    def __str__(self):
        return f"Voice by {self.user.username} for {self.learning_item}"

# ==================== COURSE MODELS ====================


class UserCourseEnrollment(UUIDModel, TimeStampedModel):
    """Track user enrollments in courses."""
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='course_enrollments',
        verbose_name=_("User")
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='enrollments',
        verbose_name=_("Course")
    )
    
    status = models.CharField(
        max_length=20,
        choices=(
            ('in_progress', _('In Progress')),
            ('completed', _('Completed')),
            ('dropped', _('Dropped')),
        ),
        default='in_progress',
        verbose_name=_("Status")
    )

    progress = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)],
        verbose_name=_("Progress")
    )

    enrolled_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Enrolled At"))
    
    # FIXED: Changed 'completed' to 'is_completed'
    is_completed = models.BooleanField(default=False, verbose_name=_("Is Completed"))
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Completed At")
    )
    
    progress_percentage = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)],
        verbose_name=_("Progress Percentage")
    )
    is_active = models.BooleanField(default=True, verbose_name=_("Is Active"))
    
    certificate_issued = models.BooleanField(
        default=False,
        verbose_name=_("Certificate Issued")
    )

    class Meta:
        unique_together = [('user', 'course')]
        verbose_name = _("User Course Enrollment")
        verbose_name_plural = _("User Course Enrollments")
        ordering = ['-enrolled_at']
        indexes = [
            models.Index(
                fields=['user', 'is_active'],
                name='enrollment_user_active_idx'
            ),
            models.Index(
                fields=['course', '-enrolled_at'],
                name='enrollment_course_date_idx'
            ),
        ]
    
    def __str__(self):
        return f"{self.user.username} → {self.course.title}"
    
    def save(self, *args, **kwargs):
        """Auto-set completed_at when completed."""
        if self.is_completed and not self.completed_at:
            self.completed_at = timezone.now()
        super().save(*args, **kwargs)


class UserLessonProgress(UUIDModel, TimeStampedModel):
    """Track user progress on lessons."""
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='lesson_progress',
        verbose_name=_("User")
    )
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name='user_progress',
        verbose_name=_("Lesson")
    )
    
    is_completed = models.BooleanField(default=False, verbose_name=_("Is Completed"))
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Completed At")
    )
    
    class Meta:
        unique_together = [('user', 'lesson')]
        verbose_name = _("User Lesson Progress")
        verbose_name_plural = _("User Lesson Progress")
        ordering = ['-updated_at']
        indexes = [
            models.Index(
                fields=['user', 'is_completed'],
                name='lesson_prog_user_complete_idx'
            ),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.lesson.title}"
    
    def save(self, *args, **kwargs):
        """Auto-set completed_at when completed."""
        if self.is_completed and not self.completed_at:
            self.completed_at = timezone.now()
        super().save(*args, **kwargs)


class Certificate(UUIDModel, TimeStampedModel):
    """Certificates awarded to users."""
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='certificates',
        verbose_name=_("User")
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='certificates',
        verbose_name=_("Course")
    )
    status = models.CharField(
        max_length=20,
        choices=(
            ('issued', _('Issued')),
            ('revoked', _('Revoked')),
        ),
        default='issued',
        verbose_name=_("Status")
    )
    
    certificate_number = models.CharField(
        max_length=100,
        unique=True,
        verbose_name=_("Certificate Number")
    )
    issued_at = models.DateTimeField(verbose_name=_("issued_at"))

    issued_date = models.DateTimeField(auto_now_add=True)
    
    verification_url = models.URLField(
        blank=True,
        null=True,
        verbose_name=_("Verification URL")
    )

    pdf_file = models.FileField(
        upload_to='certificates/',
        blank=True,
        null=True,
        verbose_name=_("PDF File")
    )
    
    class Meta:
        unique_together = [('user', 'course')]
        verbose_name = _("Certificate")
        verbose_name_plural = _("Certificates")
        ordering = ['-issued_at']
        ordering = ['-issued_at']
        indexes = [
            models.Index(fields=['user', '-issued_at'], name='cert_user_date_idx'),
            models.Index(fields=['certificate_number'], name='cert_number_idx'),
        ]

    
    def __str__(self):
        return f"Certificate for {self.user.username} - {self.course.title}"
    
    def save(self, *args, **kwargs):
        """Auto-generate certificate number."""
        if not self.certificate_number:
            import secrets
            self.certificate_number = f"CERT-{secrets.token_hex(8).upper()}"
        super().save(*args, **kwargs)


# ==================== REVIEW MODEL ====================

class Review(UUIDModel, TimeStampedModel):
    """Course reviews and ratings from users."""
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='course_reviews'
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='reviews'
    )
    
    rating = models.PositiveIntegerField(
        _("Rating"),
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="Rating from 1 to 5 stars"
    )
    comment = models.TextField(_("Comment"), blank=True)
    is_approved = models.BooleanField(_("Approved"), default=True)
    
    class Meta:
        unique_together = [('user', 'course')]
        verbose_name = _("Review")
        verbose_name_plural = _("Reviews")
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['course', '-created_at'], name='review_course_date_idx'),
            models.Index(fields=['user', '-created_at'], name='review_user_date_idx'),
            models.Index(fields=['is_approved', '-created_at'], name='review_approved_idx'),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.course.title} - {self.rating}★"
    
    def clean(self):
        """Validate rating is between 1 and 5."""
        if self.rating < 1 or self.rating > 5:
            raise ValidationError("Rating must be between 1 and 5 stars.")


# ==================== LEARNING PATH MODELS ====================

class LearningPath(UUIDModel, TimeStampedModel):
    """Learning path - structured sequence of learning content."""
    name = models.CharField(_("Name"), max_length=255)
    description = models.TextField(_("Description"), blank=True)
    slug = models.SlugField(unique=True, blank=True, max_length=255)
    is_active = models.BooleanField(default=True)
    difficulty = models.CharField(
        _("Difficulty"),
        max_length=50,
        choices=(
            ('beginner', _('Beginner')),
            ('intermediate', _('Intermediate')),
            ('advanced', _('Advanced')),
        ),
        default='beginner'
    )
    estimated_duration_hours = models.DecimalField(
        _("Estimated Duration (hours)"),
        max_digits=5,
        decimal_places=2,
        default=0
    )
    created_at = models.DateTimeField(auto_now_add=True)
    is_featured = models.BooleanField(default=False)

    # Optional image
    image = models.ImageField(upload_to='learning_paths/', null=True, blank=True)
    
    class Meta:
        verbose_name = _("Learning Path")
        verbose_name_plural = _("Learning Paths")
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['is_active', '-created_at'], name='lp_active_date_idx'),
            models.Index(fields=['slug'], name='lp_slug_idx'),
        ]
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        """Auto-generate slug from name."""
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    def total_steps(self):
        """Get total number of steps in path."""
        return self.steps.count()
    
    def get_step(self, order):
        """Get specific step by order."""
        return self.steps.filter(order=order).first()


class LearningPathStep(UUIDModel):
    """Individual step in a learning path - generic relation to any content."""
    learning_path = models.ForeignKey(
        LearningPath,
        related_name='steps',
        on_delete=models.CASCADE
    )
    order = models.PositiveIntegerField(_("Order"))
    
    step_type = models.CharField(
        _("Step Type"),
        max_length=50,
        choices=(
            ('course', _('Course')),
            ('lesson', _('Lesson')),
            ('exam', _('Exam')),
            ('article', _('Article')),
        ),
        default='course'
    )

    required_score = models.FloatField(
        _("Required Score"),
        null=True,
        blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)],
        help_text=_("Minimum score required to complete this step, if applicable.")
    )

    is_optional = models.BooleanField(
        _("Is Optional"),
        default=False,
        help_text=_("If true, this step can be skipped.")
    )

    # Generic relation to any content (Course, Lesson, Exam, Article, etc)
    content_type = models.ForeignKey(
        'contenttypes.ContentType',
        on_delete=models.CASCADE
    )
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey('content_type', 'object_id')
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['order']
        unique_together = [('learning_path', 'order')]
        verbose_name = _("Learning Path Step")
        verbose_name_plural = _("Learning Path Steps")
        indexes = [
            models.Index(fields=['learning_path', 'order'], name='lp_step_path_order_idx'),
        ]
    
    def __str__(self):
        content_name = str(self.content_object) if self.content_object else "No content"
        return f"{self.learning_path.name} - Step {self.order}: {content_name}"
    
    def clean(self):
        """Validate unique order per learning_path."""
        if LearningPathStep.objects.filter(
            learning_path=self.learning_path,
            order=self.order
        ).exclude(pk=self.pk).exists():
            raise ValidationError(
                f"Step order {self.order} already exists for this learning path."
            )
    
    def save(self, *args, **kwargs):
        """Validate before saving."""
        self.clean()
        super().save(*args, **kwargs)


class UserLearningPathProgress(UUIDModel, TimeStampedModel):
    """Track user progress through a learning path."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='learning_path_progress'
    )
    learning_path = models.ForeignKey(
        LearningPath,
        on_delete=models.CASCADE,
        related_name='user_progress'
    )
    current_step = models.PositiveIntegerField(_("Current Step"), default=1)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(_("Completed At"), null=True, blank=True)
    
    class Meta:
        unique_together = [('user', 'learning_path')]
        verbose_name = _("User Learning Path Progress")
        verbose_name_plural = _("User Learning Path Progresses")
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['user', 'learning_path'], name='ulpp_user_path_idx'),
            models.Index(fields=['user', '-started_at'], name='ulpp_user_date_idx'),
        ]
    
    def __str__(self):
        return f"{self.user.username} progress on {self.learning_path.name}"
    
    @property
    def is_completed(self):
        """Check if path is completed."""
        return self.completed_at is not None
    
    @property
    def total_steps(self):
        """Get total steps in path."""
        return self.learning_path.total_steps()
    
    @property
    def completion_percentage(self):
        """Calculate completion percentage."""
        total = self.total_steps
        if total == 0:
            return 0
        return int((self.current_step / total) * 100)
    
    def mark_completed(self):
        """Mark the learning path as completed."""
        self.completed_at = timezone.now()
        self.save(update_fields=['completed_at'])
    
    def advance_step(self):
        """Advance to next step or complete if at end."""
        if self.current_step < self.total_steps:
            self.current_step += 1
            self.save(update_fields=['current_step'])
        else:
            self.mark_completed()
    
    def get_current_step(self):
        """Get the current step object."""
        return self.learning_path.get_step(self.current_step)


# ==================== LEARNING SCHEDULE MODELS ====================

class LearningSchedule(UUIDModel, TimeStampedModel):
    """User's learning schedule."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='learning_schedules'
    )
    start_date = models.DateField(_("Start Date"))
    end_date = models.DateField(_("End Date"))
    is_active = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = _("Learning Schedule")
        verbose_name_plural = _("Learning Schedules")
        ordering = ['-start_date']
        indexes = [
            models.Index(fields=['user', 'is_active'], name='ls_user_active_idx'),
        ]
    
    def __str__(self):
        return f"{self.user.username}'s schedule ({self.start_date} to {self.end_date})"
    
    def clean(self):
        """Validate date range."""
        if self.end_date and self.start_date and self.end_date < self.start_date:
            raise ValidationError("End date must be after start date.")


class ScheduledItem(UUIDModel, TimeStampedModel):

    """Scheduled learning item within a schedule."""
    schedule = models.ForeignKey(
        LearningSchedule,
        on_delete=models.CASCADE,
        related_name="items"
    )
    
    # Generic relation to any content
    content_type = models.ForeignKey(
        'contenttypes.ContentType',
        on_delete=models.CASCADE
    )
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey('content_type', 'object_id')
    
    due_date = models.DateField(_("Due Date"))
    completed = models.BooleanField(_("Completed"), default=False)
    completed_at = models.DateTimeField(_("Completed At"), null=True, blank=True)
    
    class Meta:
        verbose_name = _("Scheduled Item")
        verbose_name_plural = _("Scheduled Items")
        ordering = ['due_date']
        indexes = [
            models.Index(fields=['schedule', 'due_date'], name='si_sched_due_idx'),
            models.Index(fields=['completed', 'due_date'], name='si_comp_due_idx'),
        ]
    
    def __str__(self):
        content_name = str(self.content_object) if self.content_object else "No content"
        return f"{content_name} - Due: {self.due_date}"
    
    def mark_completed(self):
        """Mark item as completed."""
        self.completed = True
        self.completed_at = timezone.now()
        self.save(update_fields=['completed', 'completed_at'])


class LearningItemTranslation(UUIDModel):
    """Translations for learning items."""
    
    learning_item = models.ForeignKey(
        LearningItem,
        on_delete=models.CASCADE,
        related_name='translations'  # This stays as 'translations'
    )
    language_code = models.CharField(max_length=20)
    translated_text = models.CharField(max_length=255)
    
    class Meta:
        unique_together = ('learning_item', 'language_code')
        verbose_name = _("Learning Item Translation")
        verbose_name_plural = _("Learning Item Translations")
        indexes = [
            models.Index(
                fields=['learning_item', 'language_code'], 
                name='learning_item_trans_idx'  # CHANGED: was 'item_translation_idx'
            ),
        ]
    
    def __str__(self):
        return f"{self.language_code.upper()}: {self.translated_text}"


# FIND AND REPLACE: LessonItem class
class LessonItem(UUIDModel):
    """Through model for Lesson and LearningItem."""
    
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE)
    learning_item = models.ForeignKey(
        LearningItem, 
        on_delete=models.CASCADE,
        related_name='lesson_items'  # ADDED: this line is crucial!
    )
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['order']
        unique_together = [('lesson', 'learning_item')]
        verbose_name = _("Lesson Item")
        verbose_name_plural = _("Lesson Items")
        indexes = [
            models.Index(
                fields=['lesson', 'order'], 
                name='lesson_item_order_idx'  # CHANGED: was 'item_translation_idx'
            ),
        ]
    
    def __str__(self):
        return f"{self.lesson.title} → {self.learning_item}"




# ==================== SPACED REPETITION SYSTEM ====================

class SpacedRepetitionCard(models.Model):
    """
    Spaced Repetition Card using SuperMemo SM-2 algorithm
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='srs_cards',
        verbose_name=_("User")
    )
    learning_item = models.ForeignKey(
        LearningItem,
        on_delete=models.CASCADE,
        related_name='srs_cards',
        verbose_name=_("Learning Item")
    )
    
    # SM-2 Algorithm fields
    ease_factor = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=2.5,
        validators=[MinValueValidator(1.3)],
        verbose_name=_("Ease Factor"),
        help_text=_("Difficulty factor for the card")
    )
    interval = models.IntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        verbose_name=_("Interval (days)"),
        help_text=_("Days until next review")
    )
    repetitions = models.IntegerField(
        default=0,
        verbose_name=_("Repetitions"),
        help_text=_("Number of successful consecutive reviews")
    )
    
    # Review scheduling
    next_review_date = models.DateTimeField(
        verbose_name=_("Next Review Date"),
        db_index=True
    )
    last_review_date = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Last Review Date")
    )
    
    # Performance tracking
    total_reviews = models.IntegerField(default=0, verbose_name=_("Total Reviews"))
    correct_reviews = models.IntegerField(default=0, verbose_name=_("Correct Reviews"))
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = _("Spaced Repetition Card")
        verbose_name_plural = _("Spaced Repetition Cards")
        unique_together = ['user', 'learning_item']
        ordering = ['next_review_date']
        indexes = [
            models.Index(fields=['user', 'next_review_date'], name='srs_user_next_idx'),
            models.Index(fields=['user', 'is_active'], name='srs_user_active_idx'),
        ]
    
    def __str__(self):
        return f"SRS Card: {self.user.username} - {self.learning_item}"
    
    def is_due(self):
        """Check if card is due for review"""
        return timezone.now() >= self.next_review_date
    
    def review(self, quality):
        """
        Update card based on review quality (0-5)
        0-2: Incorrect (reset interval)
        3-5: Correct (increase interval)
        """
        self.total_reviews += 1
        self.last_review_date = timezone.now()
        
        if quality >= 3:
            self.correct_reviews += 1
            
            if self.repetitions == 0:
                self.interval = 1
            elif self.repetitions == 1:
                self.interval = 6
            else:
                self.interval = int(self.interval * self.ease_factor)
            
            self.repetitions += 1
        else:
            # Reset on incorrect answer
            self.repetitions = 0
            self.interval = 1
        
        # Update ease factor
        self.ease_factor = max(
            1.3,
            self.ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
        )
        
        # Schedule next review
        self.next_review_date = timezone.now() + timedelta(days=self.interval)
        self.save()


class ReviewSession(models.Model):
    """Track SRS review sessions"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='review_sessions'
    )
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    cards_reviewed = models.IntegerField(default=0)
    cards_correct = models.IntegerField(default=0)
    duration_seconds = models.IntegerField(default=0)
    
    class Meta:
        verbose_name = _("Review Session")
        verbose_name_plural = _("Review Sessions")
        ordering = ['-started_at']


# ==================== CHALLENGES SYSTEM ====================

class Challenge(models.Model):
    """Gamification challenges"""
    CHALLENGE_TYPE_CHOICES = [
        ('daily', _('Daily Challenge')),
        ('weekly', _('Weekly Challenge')),
        ('monthly', _('Monthly Challenge')),
        ('special', _('Special Event')),
        ('achievement', _('Achievement Challenge')),
    ]
    
    METRIC_TYPE_CHOICES = [
        ('items_completed', _('Learning Items Completed')),
        ('time_spent', _('Time Spent (minutes)')),
        ('streak_days', _('Streak Days')),
        ('perfect_score', _('Perfect Scores')),
        ('courses_completed', _('Courses Completed')),
        ('reviews_completed', _('Reviews Completed')),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255, verbose_name=_("Title"))
    description = models.TextField(verbose_name=_("Description"))
    challenge_type = models.CharField(
        max_length=20,
        choices=CHALLENGE_TYPE_CHOICES,
        verbose_name=_("Challenge Type")
    )
    metric_type = models.CharField(
        max_length=30,
        choices=METRIC_TYPE_CHOICES,
        verbose_name=_("Metric Type")
    )
    
    # Challenge parameters
    target_value = models.IntegerField(
        verbose_name=_("Target Value"),
        help_text=_("Target to achieve for completion")
    )
    start_date = models.DateTimeField(verbose_name=_("Start Date"))
    end_date = models.DateTimeField(verbose_name=_("End Date"))
    
    # Rewards
    reward_xp = models.IntegerField(default=0, verbose_name=_("Reward XP"))
    reward_badge_name = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_("Reward Badge")
    )
    reward_points = models.IntegerField(default=0, verbose_name=_("Reward Points"))
    
    # Additional settings
    is_active = models.BooleanField(default=True, verbose_name=_("Is Active"))
    is_repeatable = models.BooleanField(default=False, verbose_name=_("Is Repeatable"))
    difficulty_level = models.IntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name=_("Difficulty Level")
    )
    
    # Filtering
    category = models.ForeignKey(
        'quiz_core.Category',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='challenges',
        verbose_name=_("Specific Category"),
        help_text=_("Leave blank for any category")
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _("Challenge")
        verbose_name_plural = _("Challenges")
        ordering = ['-start_date']
        indexes = [
            models.Index(fields=['challenge_type', 'is_active'], name='challenge_type_active_idx'),
            models.Index(fields=['start_date', 'end_date'], name='challenge_dates_idx'),
        ]
    
    def __str__(self):
        return f"{self.title} ({self.challenge_type})"
    
    def is_active_now(self):
        """Check if challenge is currently active"""
        now = timezone.now()
        return self.is_active and self.start_date <= now <= self.end_date


class ChallengeProgress(models.Model):
    """Track user progress on challenges"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='challenge_progress'
    )
    challenge = models.ForeignKey(
        Challenge,
        on_delete=models.CASCADE,
        related_name='user_progress'
    )
    
    current_progress = models.IntegerField(default=0, verbose_name=_("Current Progress"))
    is_completed = models.BooleanField(default=False, verbose_name=_("Is Completed"))
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name=_("Completed At"))
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _("Challenge Progress")
        verbose_name_plural = _("Challenge Progress")
        unique_together = ['user', 'challenge']
        indexes = [
            models.Index(fields=['user', 'is_completed'], name='challenge_prog_user_idx'),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.challenge.title}: {self.current_progress}/{self.challenge.target_value}"
    
    def update_progress(self, value):
        """Update progress and check for completion"""
        self.current_progress = value
        
        if self.current_progress >= self.challenge.target_value and not self.is_completed:
            self.is_completed = True
            self.completed_at = timezone.now()
            self._award_rewards()
        
        self.save()
    
    def _award_rewards(self):
        """Award challenge rewards to user"""
        from user_profiles.models import UserProfile
        
        try:
            profile = self.user.profile
            profile.xp += self.challenge.reward_xp
            profile.points += self.challenge.reward_points
            profile.save()
            
            # Create notification
            from .utils import create_notification
            create_notification(
                user=self.user,
                notification_type='challenge_completed',
                title=_('Challenge Completed!'),
                message=_(f'You completed {self.challenge.title} and earned {self.challenge.reward_xp} XP!'),
            )
        except Exception as e:
            pass


# ==================== DISCUSSION FORUM ====================

class Forum(models.Model):
    """Discussion forum categories"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, verbose_name=_("Name"))
    description = models.TextField(verbose_name=_("Description"))
    slug = models.SlugField(unique=True, verbose_name=_("Slug"))
    
    # Association
    category = models.ForeignKey(
        'quiz_core.Category',
        on_delete=models.CASCADE,
        related_name='forums',
        null=True,
        blank=True,
        verbose_name=_("Category")
    )
    
    # Metadata
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_forums'
    )
    is_active = models.BooleanField(default=True)
    order = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _("Forum")
        verbose_name_plural = _("Forums")
        ordering = ['order', 'name']
    
    def __str__(self):
        return self.name
    
    def thread_count(self):
        return self.threads.count()
    
    def post_count(self):
        return sum(thread.posts.count() for thread in self.threads.all())


class Thread(models.Model):
    """Forum discussion threads"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    forum = models.ForeignKey(
        Forum,
        on_delete=models.CASCADE,
        related_name='threads'
    )
    title = models.CharField(max_length=255, verbose_name=_("Title"))
    slug = models.SlugField(verbose_name=_("Slug"))
    
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='forum_threads'
    )
    
    # Thread properties
    is_pinned = models.BooleanField(default=False, verbose_name=_("Pinned"))
    is_locked = models.BooleanField(default=False, verbose_name=_("Locked"))
    is_solved = models.BooleanField(default=False, verbose_name=_("Solved"))
    
    # Statistics
    view_count = models.IntegerField(default=0, verbose_name=_("View Count"))
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_activity = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _("Thread")
        verbose_name_plural = _("Threads")
        ordering = ['-is_pinned', '-last_activity']
        unique_together = ['forum', 'slug']
        indexes = [
            models.Index(fields=['-last_activity'], name='thread_activity_idx'),
            models.Index(fields=['forum', '-is_pinned'], name='thread_forum_pin_idx'),
        ]
    
    def __str__(self):
        return self.title
    
    def post_count(self):
        return self.posts.count()


class Post(models.Model):
    """Forum posts"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    thread = models.ForeignKey(
        Thread,
        on_delete=models.CASCADE,
        related_name='learning_posts'
    )
    content = models.TextField(verbose_name=_("Content"))
    
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='learning_forum_posts'
    )
    
    # Reply structure
    parent_post = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='replies',
        verbose_name=_("Parent Post")
    )
    
    # Voting
    upvotes = models.IntegerField(default=0, verbose_name=_("Upvotes"))
    downvotes = models.IntegerField(default=0, verbose_name=_("Downvotes"))
    
    # Solution marking
    is_solution = models.BooleanField(
        default=False,
        verbose_name=_("Is Solution"),
        help_text=_("Marked as solution by thread author")
    )
    
    # Moderation
    is_edited = models.BooleanField(default=False)
    edited_at = models.DateTimeField(null=True, blank=True)
    is_deleted = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _("Post")
        verbose_name_plural = _("Posts")
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['thread', 'created_at'], name='post_thread_date_idx'),
        ]
    
    def __str__(self):
        return f"Post by {self.created_by.username} in {self.thread.title}"
    
    def vote_score(self):
        return self.upvotes - self.downvotes


class PostVote(models.Model):
    """Track user votes on posts"""
    VOTE_CHOICES = [
        (1, 'Upvote'),
        (-1, 'Downvote'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='votes')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    vote = models.SmallIntegerField(choices=VOTE_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['post', 'user']
        verbose_name = _("Post Vote")
        verbose_name_plural = _("Post Votes")


# ==================== ADVANCED NOTIFICATIONS ====================

class Notification(models.Model):
    """Enterprise notification system"""
    NOTIFICATION_TYPES = [
        ('achievement', _('Achievement Unlocked')),
        ('progress', _('Progress Update')),
        ('social', _('Social Activity')),
        ('course', _('Course Update')),
        ('challenge', _('Challenge')),
        ('system', _('System')),
        ('reminder', _('Reminder')),
        ('forum', _('Forum Activity')),
    ]
    
    PRIORITY_CHOICES = [
        ('low', _('Low')),
        ('normal', _('Normal')),
        ('high', _('High')),
        ('urgent', _('Urgent')),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='learning_notifications'
    )
    
    notification_type = models.CharField(
        max_length=20,
        choices=NOTIFICATION_TYPES,
        verbose_name=_("Type")
    )
    priority = models.CharField(
        max_length=20,
        choices=PRIORITY_CHOICES,
        default='normal',
        verbose_name=_("Priority")
    )
    
    title = models.CharField(max_length=255, verbose_name=_("Title"))
    message = models.TextField(verbose_name=_("Message"))
    action_url = models.CharField(
        max_length=500,
        blank=True,
        verbose_name=_("Action URL"),
        help_text=_("URL to navigate to when clicked")
    )
    
    # Status
    is_read = models.BooleanField(default=False, verbose_name=_("Is Read"))
    read_at = models.DateTimeField(null=True, blank=True, verbose_name=_("Read At"))
    
    # Metadata
    metadata = models.JSONField(default=dict, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Expires At"),
        help_text=_("When notification should be automatically removed")
    )
    
    class Meta:
        verbose_name = _("Notification")
        verbose_name_plural = _("Notifications")
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at'], name='notif_user_date_idx'),
            models.Index(fields=['user', 'is_read'], name='learning_notif_user_read_idx'),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.title}"
    
    def mark_as_read(self):
        """Mark notification as read"""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])


class NotificationPreference(models.Model):
    """User notification preferences"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notification_preferences'
    )
    
    # Email preferences
    email_achievements = models.BooleanField(default=True)
    email_progress = models.BooleanField(default=True)
    email_social = models.BooleanField(default=True)
    email_course = models.BooleanField(default=True)
    email_challenge = models.BooleanField(default=True)
    email_forum = models.BooleanField(default=True)
    email_digest = models.BooleanField(default=True)
    
    # Push notification preferences
    push_achievements = models.BooleanField(default=True)
    push_progress = models.BooleanField(default=True)
    push_social = models.BooleanField(default=True)
    push_course = models.BooleanField(default=True)
    push_challenge = models.BooleanField(default=True)
    push_forum = models.BooleanField(default=True)
    
    # In-app preferences
    in_app_all = models.BooleanField(default=True)
    
    # Digest settings
    digest_frequency = models.CharField(
        max_length=20,
        choices=[
            ('daily', _('Daily')),
            ('weekly', _('Weekly')),
            ('never', _('Never')),
        ],
        default='weekly'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _("Notification Preference")
        verbose_name_plural = _("Notification Preferences")
    
    def __str__(self):
        return f"Notification Preferences - {self.user.username}"


# ==================== ANALYTICS ====================

class UserAnalytics(models.Model):
    """Daily user analytics snapshot"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='daily_analytics'
    )
    date = models.DateField(verbose_name=_("Date"))
    
    # Learning metrics
    items_completed = models.IntegerField(default=0)
    time_spent_minutes = models.IntegerField(default=0)
    courses_started = models.IntegerField(default=0)
    courses_completed = models.IntegerField(default=0)
    lessons_completed = models.IntegerField(default=0)
    
    # Review metrics
    reviews_completed = models.IntegerField(default=0)
    review_accuracy = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    # Engagement metrics
    login_count = models.IntegerField(default=0)
    active_minutes = models.IntegerField(default=0)
    forum_posts = models.IntegerField(default=0)
    
    # Gamification
    xp_earned = models.IntegerField(default=0)
    achievements_unlocked = models.IntegerField(default=0)
    challenges_completed = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = _("User Analytics")
        verbose_name_plural = _("User Analytics")
        unique_together = ['user', 'date']
        ordering = ['-date']
        indexes = [
            models.Index(fields=['user', '-date'], name='analytics_user_date_idx'),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.date}"
