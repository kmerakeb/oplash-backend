# resources/models.py
"""
Resources Management Models - Enterprise LMS
Complete learning resources management system
"""

from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator, FileExtensionValidator
from django.utils import timezone
from django.urls import reverse
import uuid
import os

User = get_user_model()


# ==================== CORE MODELS ====================

class ResourceCategory(models.Model):
    """Categories for organizing resources."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, unique=True)
    slug = models.SlugField(max_length=250, unique=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=100, blank=True)
    color = models.CharField(max_length=7, default='#3B82F6')
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='subcategories'
    )
    order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Resource Categories"
        ordering = ['order', 'name']
        indexes = [
            models.Index(fields=['parent', 'is_active']),
            models.Index(fields=['slug']),
        ]
    
    def __str__(self):
        return self.name
    
    def get_absolute_url(self):
        return reverse('resource_category', kwargs={'slug': self.slug})


class Resource(models.Model):
    """Main resource model for learning materials."""
    
    TYPE_CHOICES = [
        ('document', 'Document'),
        ('video', 'Video'),
        ('audio', 'Audio'),
        ('image', 'Image'),
        ('link', 'External Link'),
        ('slides', 'Presentation'),
        ('ebook', 'E-Book'),
        ('code', 'Code/Script'),
        ('dataset', 'Dataset'),
        ('quiz', 'Quiz'),
        ('assignment', 'Assignment'),
        ('other', 'Other'),
    ]
    
    ACCESS_LEVEL_CHOICES = [
        ('public', 'Public'),
        ('authenticated', 'Authenticated Users'),
        ('enrolled', 'Enrolled Students'),
        ('premium', 'Premium Members'),
        ('instructor', 'Instructors Only'),
        ('private', 'Private'),
    ]
    
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('pending_review', 'Pending Review'),
        ('published', 'Published'),
        ('archived', 'Archived'),
    ]
    
    # Basic Information
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=300)
    slug = models.SlugField(max_length=350, unique=True)
    description = models.TextField()
    category = models.ForeignKey(
        ResourceCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resources'
    )
    
    # Resource Type & Content
    resource_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    
    # File Upload
    file = models.FileField(
        upload_to='resources/%Y/%m/',
        null=True,
        blank=True,
        validators=[
            FileExtensionValidator(
                allowed_extensions=[
                    'pdf', 'doc', 'docx', 'ppt', 'pptx', 'xls', 'xlsx',
                    'mp4', 'avi', 'mov', 'wmv', 'flv', 'webm',
                    'mp3', 'wav', 'ogg',
                    'jpg', 'jpeg', 'png', 'gif', 'svg',
                    'zip', 'rar', 'tar', 'gz',
                    'py', 'js', 'html', 'css', 'java', 'cpp',
                    'csv', 'json', 'xml', 'txt'
                ]
            )
        ]
    )
    file_size = models.BigIntegerField(default=0, help_text="File size in bytes")
    file_type = models.CharField(max_length=100, blank=True)
    
    # External Link
    external_url = models.URLField(max_length=500, blank=True)
    
    # Thumbnail
    thumbnail = models.ImageField(
        upload_to='resources/thumbnails/%Y/%m/',
        null=True,
        blank=True
    )
    
    # Access Control
    access_level = models.CharField(
        max_length=20,
        choices=ACCESS_LEVEL_CHOICES,
        default='authenticated'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    is_featured = models.BooleanField(default=False)
    is_downloadable = models.BooleanField(default=True)
    
    # Content Details
    duration_minutes = models.IntegerField(
        null=True,
        blank=True,
        help_text="For videos/audio - duration in minutes"
    )
    page_count = models.IntegerField(
        null=True,
        blank=True,
        help_text="For documents - number of pages"
    )
    
    # Author & Attribution
    author = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='authored_resources'
    )
    uploaded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='uploaded_resources'
    )
    source = models.CharField(
        max_length=200,
        blank=True,
        help_text="Original source/publisher"
    )
    license_type = models.CharField(max_length=100, blank=True)
    copyright_info = models.TextField(blank=True)
    
    # Metadata
    tags = models.ManyToManyField('ResourceTag', blank=True, related_name='resources')
    language = models.CharField(max_length=10, default='en')
    difficulty_level = models.CharField(
        max_length=20,
        choices=[
            ('beginner', 'Beginner'),
            ('intermediate', 'Intermediate'),
            ('advanced', 'Advanced'),
            ('expert', 'Expert'),
        ],
        default='intermediate'
    )
    
    # Engagement Metrics
    view_count = models.IntegerField(default=0)
    download_count = models.IntegerField(default=0)
    favorite_count = models.IntegerField(default=0)
    avg_rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(5)]
    )
    rating_count = models.IntegerField(default=0)
    
    # SEO
    meta_description = models.CharField(max_length=160, blank=True)
    meta_keywords = models.CharField(max_length=255, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['category', 'status']),
            models.Index(fields=['resource_type', 'access_level']),
            models.Index(fields=['-view_count']),
            models.Index(fields=['-avg_rating']),
            models.Index(fields=['slug']),
        ]
    
    def __str__(self):
        return self.title
    
    def get_absolute_url(self):
        return reverse('resource_detail', kwargs={'slug': self.slug})
    
    def get_file_extension(self):
        """Get file extension."""
        if self.file:
            return os.path.splitext(self.file.name)[1][1:].lower()
        return ''
    
    def update_rating(self):
        """Update average rating."""
        ratings = self.ratings.all()
        if ratings.exists():
            self.avg_rating = ratings.aggregate(
                models.Avg('rating')
            )['rating__avg'] or 0
            self.rating_count = ratings.count()
        else:
            self.avg_rating = 0
            self.rating_count = 0
        self.save()


class ResourceTag(models.Model):
    """Tags for categorizing resources."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(max_length=60, unique=True)
    usage_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return self.name


# ==================== COLLECTIONS ====================

class ResourceCollection(models.Model):
    """Curated collections of resources."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=250, unique=True)
    description = models.TextField()
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='resource_collections'
    )
    
    # Collection Settings
    is_public = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    
    # Thumbnail
    cover_image = models.ImageField(
        upload_to='collections/covers/%Y/%m/',
        null=True,
        blank=True
    )
    
    # Statistics
    resource_count = models.IntegerField(default=0)
    subscriber_count = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['is_public', 'is_featured']),
            models.Index(fields=['created_by']),
        ]
    
    def __str__(self):
        return self.name


class CollectionItem(models.Model):
    """Resources in a collection."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    collection = models.ForeignKey(
        ResourceCollection,
        on_delete=models.CASCADE,
        related_name='items'
    )
    resource = models.ForeignKey(
        Resource,
        on_delete=models.CASCADE,
        related_name='collection_memberships'
    )
    order = models.IntegerField(default=0)
    notes = models.TextField(blank=True)
    added_at = models.DateTimeField(auto_now_add=True)
    added_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True
    )
    
    class Meta:
        ordering = ['collection', 'order']
        unique_together = ['collection', 'resource']
    
    def __str__(self):
        return f"{self.collection.name} - {self.resource.title}"


# ==================== USER INTERACTIONS ====================

class ResourceView(models.Model):
    """Track resource views."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    resource = models.ForeignKey(
        Resource,
        on_delete=models.CASCADE,
        related_name='views'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    referrer = models.URLField(max_length=500, blank=True)
    duration_seconds = models.IntegerField(default=0)
    viewed_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-viewed_at']
        indexes = [
            models.Index(fields=['resource', '-viewed_at']),
            models.Index(fields=['user', '-viewed_at']),
        ]


class ResourceDownload(models.Model):
    """Track resource downloads."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    resource = models.ForeignKey(
        Resource,
        on_delete=models.CASCADE,
        related_name='downloads'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='resource_downloads'
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    downloaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-downloaded_at']
        indexes = [
            models.Index(fields=['resource', '-downloaded_at']),
            models.Index(fields=['user', '-downloaded_at']),
        ]


class ResourceRating(models.Model):
    """User ratings for resources."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    resource = models.ForeignKey(
        Resource,
        on_delete=models.CASCADE,
        related_name='ratings'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='resource_ratings'
    )
    rating = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    review = models.TextField(blank=True)
    is_verified_download = models.BooleanField(default=False)
    helpful_count = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['resource', 'user']
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['resource', '-created_at']),
            models.Index(fields=['-helpful_count']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.resource.title} ({self.rating}★)"


class ResourceFavorite(models.Model):
    """User favorites/bookmarks."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    resource = models.ForeignKey(
        Resource,
        on_delete=models.CASCADE,
        related_name='favorites'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='favorite_resources'
    )
    folder = models.CharField(max_length=100, blank=True, default='default')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['resource', 'user']
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'folder']),
        ]


# ==================== COMMENTS & DISCUSSIONS ====================

class ResourceComment(models.Model):
    """Comments on resources."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    resource = models.ForeignKey(
        Resource,
        on_delete=models.CASCADE,
        related_name='comments'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='resource_comments'
    )
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='replies'
    )
    
    content = models.TextField()
    is_edited = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    
    # Engagement
    like_count = models.IntegerField(default=0)
    reply_count = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['resource', '-created_at']),
            models.Index(fields=['parent']),
        ]
    
    def __str__(self):
        return f"Comment by {self.user.username} on {self.resource.title}"


class CommentLike(models.Model):
    """Likes on comments."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    comment = models.ForeignKey(
        ResourceComment,
        on_delete=models.CASCADE,
        related_name='likes'
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['comment', 'user']


# ==================== SHARING & COLLABORATION ====================

class ResourceShare(models.Model):
    """Track resource sharing."""
    
    PLATFORM_CHOICES = [
        ('email', 'Email'),
        ('facebook', 'Facebook'),
        ('twitter', 'Twitter'),
        ('linkedin', 'LinkedIn'),
        ('whatsapp', 'WhatsApp'),
        ('copy_link', 'Copy Link'),
        ('other', 'Other'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    resource = models.ForeignKey(
        Resource,
        on_delete=models.CASCADE,
        related_name='shares'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES)
    shared_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-shared_at']
        indexes = [
            models.Index(fields=['resource', '-shared_at']),
        ]


# ==================== ANALYTICS ====================

class ResourceAnalytics(models.Model):
    """Comprehensive analytics for resources."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    resource = models.OneToOneField(
        Resource,
        on_delete=models.CASCADE,
        related_name='analytics'
    )
    
    # View Metrics
    total_views = models.IntegerField(default=0)
    unique_viewers = models.IntegerField(default=0)
    avg_view_duration = models.IntegerField(default=0)  # seconds
    
    # Download Metrics
    total_downloads = models.IntegerField(default=0)
    unique_downloaders = models.IntegerField(default=0)
    
    # Engagement Metrics
    total_favorites = models.IntegerField(default=0)
    total_shares = models.IntegerField(default=0)
    total_comments = models.IntegerField(default=0)
    
    # Rating Metrics
    avg_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    total_ratings = models.IntegerField(default=0)
    rating_distribution = models.JSONField(default=dict)  # {1: count, 2: count, ...}
    
    # Traffic Sources
    traffic_sources = models.JSONField(default=dict)  # {source: count}
    
    # Time-based metrics
    views_last_7_days = models.IntegerField(default=0)
    views_last_30_days = models.IntegerField(default=0)
    downloads_last_7_days = models.IntegerField(default=0)
    downloads_last_30_days = models.IntegerField(default=0)
    
    last_calculated = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Resource Analytics"
    
    def __str__(self):
        return f"Analytics for {self.resource.title}"


# ==================== REPORTS & MODERATION ====================

class ResourceReport(models.Model):
    """User reports for inappropriate content."""
    
    REASON_CHOICES = [
        ('copyright', 'Copyright Violation'),
        ('inappropriate', 'Inappropriate Content'),
        ('broken_link', 'Broken Link/File'),
        ('spam', 'Spam'),
        ('misleading', 'Misleading Information'),
        ('duplicate', 'Duplicate Content'),
        ('other', 'Other'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('reviewing', 'Under Review'),
        ('resolved', 'Resolved'),
        ('dismissed', 'Dismissed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    resource = models.ForeignKey(
        Resource,
        on_delete=models.CASCADE,
        related_name='reports'
    )
    reported_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='resource_reports'
    )
    
    reason = models.CharField(max_length=20, choices=REASON_CHOICES)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Moderation
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_resource_reports'
    )
    resolution_notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['resource']),
        ]

class Training(models.Model):
    """Training programs for users."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.title
    
class TrainingCompletion(models.Model):
    """Track training completions by users."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    training = models.ForeignKey(Training, on_delete=models.CASCADE, related_name='completions')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='training_completions')
    completed_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('training', 'user')
    
    def __str__(self):
        return f"{self.user.username} - {self.training.title}" 
    

class Article(models.Model):
    """Articles for learning resources."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=300)
    content = models.TextField()
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='articles')
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-published_at', '-created_at']
    
    def __str__(self):
        return self.title