# learning/admin.py
"""
Django Admin Configuration for Learning App
All errors fixed, enterprise-ready admin interface
"""

from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.db.models import Count, Q

from .models import (
    Topic, LearningItem, LearningMedia, DragItem,
    DialectSuggestion, DialectVariant, LearningItemTranslation,
    TopicLearningItem, PronunciationAttempt, VoiceSubmission,
    LearningProgress, Favorite,
    Course, Lesson, LessonItem, UserCourseEnrollment,
    UserLessonProgress, Certificate, Review,
    LearningPath, LearningPathStep, UserLearningPathProgress
)


# ==================== INLINE ADMINS ====================

class TopicLearningItemInline(admin.TabularInline):
    """Inline for managing items within a topic."""
    model = TopicLearningItem
    extra = 1
    fields = ['learning_item', 'order']
    autocomplete_fields = ['learning_item']
    ordering = ['order']


class LearningMediaInline(admin.TabularInline):
    """Inline for dialog media."""
    model = LearningMedia
    extra = 1
    fields = ['speaker', 'text', 'audio', 'image', 'order']
    ordering = ['order']


class DragItemInline(admin.TabularInline):
    """Inline for drag-and-drop items."""
    model = DragItem
    extra = 1
    fields = ['content', 'match_key', 'is_correct', 'order']
    ordering = ['order']


class DialectSuggestionInline(admin.TabularInline):
    """Inline for dialect suggestions."""
    model = DialectSuggestion
    extra = 1
    fields = ['dialect', 'suggestion', 'explanation']


class DialectVariantInline(admin.TabularInline):
    """Inline for dialect variants."""
    model = DialectVariant
    extra = 1
    fields = ['dialect', 'alternative_word', 'explanation']


class LearningItemTranslationInline(admin.TabularInline):
    """Inline for translations."""
    model = LearningItemTranslation
    extra = 1
    fields = ['language_code', 'translated_text']


class LessonItemInline(admin.TabularInline):
    """Inline for items within a lesson."""
    model = LessonItem
    extra = 1
    fields = ['learning_item', 'order']
    autocomplete_fields = ['learning_item']
    ordering = ['order']


class LessonInline(admin.TabularInline):
    """Inline for lessons within a course."""
    model = Lesson
    extra = 0
    fields = ['title', 'lesson_type', 'order', 'duration_minutes', 'is_published']
    readonly_fields = []
    show_change_link = True
    ordering = ['order']


class LearningPathStepInline(admin.TabularInline):
    """Inline for learning path steps."""
    model = LearningPathStep
    extra = 1
    fields = ['order', 'step_type', 'required_score', 'is_optional']
    ordering = ['order']


# ==================== MAIN MODEL ADMINS ====================

@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    """Admin for Topic model."""
    
    list_display = [
        'name',
        'subcategory',
        'order',
        'get_items_count',
        'is_published',
        'is_active',
        'created_at'
    ]
    
    list_filter = [
        'is_active',
        'is_published',
        'is_deleted',
        'subcategory__category',
        'subcategory',
        'created_at'
    ]
    
    search_fields = ['name', 'description', 'slug']
    
    prepopulated_fields = {'slug': ('name',)}
    
    readonly_fields = ['created_at', 'updated_at']
    
    inlines = [TopicLearningItemInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'slug', 'description', 'subcategory')
        }),
        ('Display', {
            'fields': ('image', 'order')
        }),
        ('Status', {
            'fields': ('is_active', 'is_published', 'is_deleted')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    @admin.display(description='Items')
    def get_items_count(self, obj):
        """Display count of learning items in topic."""
        count = obj.topiclearningitem_set.count()
        return format_html(
            '<span style="font-weight: bold;">{}</span>',
            count
        )
    
    def get_queryset(self, request):
        """Optimize queryset with prefetch."""
        qs = super().get_queryset(request)
        return qs.select_related('subcategory', 'subcategory__category').annotate(
            items_count=Count('topiclearningitem')
        )


@admin.register(LearningItem)
class LearningItemAdmin(admin.ModelAdmin):
    """Admin for LearningItem model."""
    
    list_display = [
        'get_display_text',
        'content_type',
        'is_active',
        'is_published',
        'is_tts_generated',
        'created_at'
    ]
    
    list_filter = [
        'content_type',
        'is_active',
        'is_published',
        'is_deleted',
        'is_tts_generated',
        'created_at'
    ]
    
    search_fields = [
        'tifinagh_text',
        'kabyle_text',
        'english_translation',
        'expected_user_input'
    ]
    
    readonly_fields = ['created_at', 'updated_at']
    
    inlines = [
        LearningMediaInline,
        DragItemInline,
        DialectSuggestionInline,
        DialectVariantInline,
        LearningItemTranslationInline
    ]
    
    fieldsets = (
        ('Content Type', {
            'fields': ('content_type',)
        }),
        ('Text Content', {
            'fields': (
                'tifinagh_text',
                'kabyle_text',
                'english_translation',
                'ipa_pronunciation'
            )
        }),
        ('Expected Input', {
            'fields': (
                'expected_input_tifinagh',
                'expected_input_kabyle',
                'expected_user_input'
            ),
            'classes': ('collapse',)
        }),
        ('Audio', {
            'fields': ('audio_kabyle', 'audio_tifinagh', 'audio_file', 'is_tts_generated')
        }),
        ('Media', {
            'fields': ('image', 'animation_url')
        }),
        ('Additional', {
            'fields': ('hint',)
        }),
        ('Status', {
            'fields': ('is_active', 'is_published', 'is_deleted')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    @admin.display(description='Display Text')
    def get_display_text(self, obj):
        """Show primary text for the item."""
        text = obj.tifinagh_text or obj.kabyle_text or obj.english_translation or 'No text'
        return text[:50] + ('...' if len(text) > 50 else '')


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    """
    Admin for Course model.
    FIXED: Removed 'is_free' from list_filter (not a field).
    """
    
    list_display = [
        'title',
        'status',
        'difficulty',
        'price',
        'get_is_free',  # Method instead of field
        'is_featured',
        'get_enrollments',
        'average_rating',
        'created_at'
    ]
    
    list_filter = [
        'status',
        'difficulty',
        'is_featured',
        'is_active',
        'is_published',
        'certificate_available',
        'created_at'
        # FIXED: Removed 'is_free' - it's not a database field
    ]
    
    search_fields = ['title', 'name', 'description', 'short_description']
    
    prepopulated_fields = {'slug': ('title',)}
    
    readonly_fields = ['created_at', 'updated_at', 'published_at', 'average_rating', 'total_ratings']
    
    autocomplete_fields = ['instructor', 'category', 'subcategory']
    
    filter_horizontal = ['prerequisites', 'tags']
    
    inlines = [LessonInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'name', 'slug', 'description', 'short_description')
        }),
        ('Classification', {
            'fields': ('category', 'subcategory', 'difficulty', 'tags')
        }),
        ('Pricing', {
            'fields': ('price',)  # Only price field exists
        }),
        ('Media', {
            'fields': ('image', 'thumbnail')
        }),
        ('Course Details', {
            'fields': (
                'estimated_duration_hours',
                'certificate_available',
                'instructor'
            )
        }),
        ('Ratings', {
            'fields': ('average_rating', 'total_ratings'),
            'classes': ('collapse',)
        }),
        ('Settings', {
            'fields': (
                'status',
                'is_featured',
                'is_active',
                'is_published'
            )
        }),
        ('Prerequisites', {
            'fields': ('prerequisites',),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at', 'published_at'),
            'classes': ('collapse',)
        }),
    )
    
    @admin.display(boolean=True, description='Free')
    def get_is_free(self, obj):
        """Display if course is free (computed from price)."""
        return obj.price == 0
    
    @admin.display(description='Enrollments')
    def get_enrollments(self, obj):
        """Display enrollment count."""
        count = obj.enrollments.count()
        return format_html(
            '<span style="font-weight: bold; color: #0066cc;">{}</span>',
            count
        )
    
    def save_model(self, request, obj, form, change):
        """Auto-populate fields on save."""
        if not obj.instructor:
            obj.instructor = request.user
        if not obj.name:
            obj.name = obj.title
        super().save_model(request, obj, form, change)
    
    def get_queryset(self, request):
        """Optimize queryset."""
        qs = super().get_queryset(request)
        return qs.select_related(
            'category',
            'subcategory',
            'instructor'
        ).prefetch_related(
            'tags',
            'prerequisites'
        ).annotate(
            enrollments_count=Count('enrollments')
        )


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    """Admin for Lesson model."""
    
    list_display = [
        'title',
        'course',
        'lesson_type',
        'order',
        'duration_minutes',
        'is_preview',
        'is_published',
        'created_at'
    ]
    
    list_filter = [
        'lesson_type',
        'is_preview',
        'is_published',
        'is_active',
        'is_deleted',
        'course',
        'created_at'
    ]
    
    search_fields = ['title', 'description', 'content', 'slug']
    
    prepopulated_fields = {'slug': ('title',)}
    
    readonly_fields = ['created_at', 'updated_at']
    
    autocomplete_fields = ['course']
    
    inlines = [LessonItemInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('course', 'title', 'slug', 'description')
        }),
        ('Content', {
            'fields': ('lesson_type', 'content', 'video_url')
        }),
        ('Settings', {
            'fields': ('order', 'duration_minutes', 'is_preview')
        }),
        ('Status', {
            'fields': ('is_active', 'is_published', 'is_deleted')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        """Optimize queryset."""
        qs = super().get_queryset(request)
        return qs.select_related('course')


@admin.register(UserCourseEnrollment)
class UserCourseEnrollmentAdmin(admin.ModelAdmin):
    """Admin for course enrollments."""
    
    list_display = [
        'user',
        'course',
        'status',
        'progress_percentage',
        'enrolled_at',
        'completed_at',
        'certificate_issued'
    ]
    
    list_filter = [
        'status',
        'certificate_issued',
        'enrolled_at',
        'completed_at'
    ]
    
    search_fields = [
        'user__username',
        'user__email',
        'course__title',
        'course__name'
    ]
    
    readonly_fields = ['enrolled_at', 'completed_at']
    
    autocomplete_fields = ['user', 'course']
    
    fieldsets = (
        ('Enrollment', {
            'fields': ('user', 'course', 'status')
        }),
        ('Progress', {
            'fields': ('progress_percentage', 'certificate_issued')
        }),
        ('Timestamps', {
            'fields': ('enrolled_at', 'completed_at')
        }),
    )
    
    def get_queryset(self, request):
        """Optimize queryset."""
        qs = super().get_queryset(request)
        return qs.select_related('user', 'course')


@admin.register(LearningProgress)
class LearningProgressAdmin(admin.ModelAdmin):
    """Admin for learning progress."""
    
    list_display = [
        'user',
        'get_item_text',
        'is_completed',
        'progress',
        'pronunciation_passed',
        'updated_at'
    ]
    
    list_filter = [
        'is_completed',
        'pronunciation_passed',
        'updated_at',
        'completed_at'
    ]
    
    search_fields = [
        'user__username',
        'user__email',
        'learning_item__kabyle_text',
        'learning_item__tifinagh_text'
    ]
    
    readonly_fields = ['created_at', 'updated_at', 'completed_at']
    
    autocomplete_fields = ['user', 'learning_item']
    
    fieldsets = (
        ('Progress', {
            'fields': ('user', 'learning_item', 'is_completed', 'progress')
        }),
        ('Pronunciation', {
            'fields': ('pronunciation_passed',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at', 'completed_at'),
            'classes': ('collapse',)
        }),
    )
    
    @admin.display(description='Item')
    def get_item_text(self, obj):
        """Display item text."""
        item = obj.learning_item
        text = item.kabyle_text or item.tifinagh_text or item.english_translation or 'No text'
        return text[:40] + ('...' if len(text) > 40 else '')
    
    def get_queryset(self, request):
        """Optimize queryset."""
        qs = super().get_queryset(request)
        return qs.select_related('user', 'learning_item')


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    """
    Admin for Favorite model.
    FIXED: Changed 'item' to 'get_favorite_item' (item field doesn't exist).
    """
    
    list_display = [
        'user',
        'get_favorite_type',  # Show type
        'get_favorite_item',  # FIXED: Show actual item/topic
        'created_at'
    ]
    
    list_filter = [
        'created_at',
        'user'
    ]
    
    search_fields = [
        'user__username',
        'user__email',
        'learning_item__kabyle_text',
        'learning_item__tifinagh_text',
        'topic__name'
    ]
    
    readonly_fields = ['created_at', 'updated_at']
    
    autocomplete_fields = ['user', 'learning_item', 'topic']
    
    fieldsets = (
        ('Favorite', {
            'fields': ('user', 'learning_item', 'topic'),
            'description': 'Set either learning_item OR topic, not both.'
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    @admin.display(description='Type')
    def get_favorite_type(self, obj):
        """Show if it's an item or topic favorite."""
        if obj.learning_item:
            return format_html(
                '<span style="color: #0066cc; font-weight: bold;">📝 Item</span>'
            )
        elif obj.topic:
            return format_html(
                '<span style="color: #00aa00; font-weight: bold;">📚 Topic</span>'
            )
        return 'Unknown'
    
    @admin.display(description='Favorite')
    def get_favorite_item(self, obj):
        """Show the actual favorited item or topic."""
        if obj.learning_item:
            text = (
                obj.learning_item.kabyle_text or
                obj.learning_item.tifinagh_text or
                obj.learning_item.english_translation or
                str(obj.learning_item.id)
            )
            return text[:50] + ('...' if len(text) > 50 else '')
        elif obj.topic:
            return obj.topic.name
        return 'N/A'
    
    def get_queryset(self, request):
        """Optimize queryset."""
        qs = super().get_queryset(request)
        return qs.select_related('user', 'learning_item', 'topic')


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    """Admin for certificates."""
    
    list_display = [
        'certificate_number',
        'user',
        'course',
        'status',
        'issued_date',
        'get_pdf_link'
    ]
    
    list_filter = [
        'status',
        'issued_date'
    ]
    
    search_fields = [
        'certificate_number',
        'user__username',
        'user__email',
        'course__title'
    ]
    
    readonly_fields = ['certificate_number', 'issued_date', 'verification_url']
    
    autocomplete_fields = ['user', 'course']
    
    fieldsets = (
        ('Certificate', {
            'fields': ('certificate_number', 'user', 'course', 'status')
        }),
        ('Details', {
            'fields': ('issued_date', 'verification_url', 'pdf_file')
        }),
    )
    
    @admin.display(description='PDF')
    def get_pdf_link(self, obj):
        """Show link to PDF if available."""
        if obj.pdf_file:
            return format_html(
                '<a href="{}" target="_blank">📄 Download</a>',
                obj.pdf_file.url
            )
        return 'No PDF'
    
    def get_queryset(self, request):
        """Optimize queryset."""
        qs = super().get_queryset(request)
        return qs.select_related('user', 'course')


@admin.register(LearningPath)
class LearningPathAdmin(admin.ModelAdmin):
    """Admin for learning paths."""
    
    list_display = [
        'name',
        'difficulty',
        'estimated_duration_hours',
        'is_featured',
        'is_active',
        'get_steps_count',
        'created_at'
    ]
    
    list_filter = [
        'difficulty',
        'is_featured',
        'is_active',
        'created_at'
    ]
    
    search_fields = ['name', 'description', 'slug']
    
    prepopulated_fields = {'slug': ('name',)}
    
    readonly_fields = ['created_at']
    
    inlines = [LearningPathStepInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'slug', 'description', 'image')
        }),
        ('Details', {
            'fields': ('difficulty', 'estimated_duration_hours')
        }),
        ('Settings', {
            'fields': ('is_featured', 'is_active')
        }),
        ('Metadata', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    @admin.display(description='Steps')
    def get_steps_count(self, obj):
        """Display count of steps."""
        count = obj.steps.count()
        return format_html(
            '<span style="font-weight: bold;">{}</span>',
            count
        )


@admin.register(PronunciationAttempt)
class PronunciationAttemptAdmin(admin.ModelAdmin):
    """Admin for pronunciation attempts."""
    
    list_display = [
        'user',
        'get_item_text',
        'dialect',
        'is_correct',
        'accuracy',
        'timestamp'
    ]
    
    list_filter = [
        'is_correct',
        'dialect',
        'timestamp'
    ]
    
    search_fields = [
        'user__username',
        'recognized_text',
        'expected_text'
    ]
    
    readonly_fields = ['timestamp']
    
    autocomplete_fields = ['user', 'learning_item']
    
    @admin.display(description='Item')
    def get_item_text(self, obj):
        """Display item text."""
        item = obj.learning_item
        text = item.kabyle_text or item.tifinagh_text or 'No text'
        return text[:30]
    
    def get_queryset(self, request):
        """Optimize queryset."""
        qs = super().get_queryset(request)
        return qs.select_related('user', 'learning_item')


# ==================== CONFIGURE AUTOCOMPLETE ====================

# Enable autocomplete for these models
admin.site.register(LearningMedia)
admin.site.register(DragItem)
admin.site.register(DialectSuggestion)
admin.site.register(DialectVariant)
admin.site.register(UserLessonProgress)
admin.site.register(Review)


# ==================== ADMIN SITE CUSTOMIZATION ====================

admin.site.site_header = "Quiz App Learning Administration"
admin.site.site_title = "Learning Admin"
admin.site.index_title = "Learning Management"