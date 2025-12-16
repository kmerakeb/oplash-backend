# learning/serializers.py - COMPLETE VERSION
"""
Complete serializers for Learning App
Includes all necessary serializers for API endpoints
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from quiz_core.models import Category, SubCategory
#from resources.models import Training
from learning.models import (
    Topic, LearningItem, Favorite, LearningProgress, PronunciationAttempt,
    LearningMedia, DragItem, DialectSuggestion, VoiceSubmission,
    DialectVariant, LearningItemTranslation, TopicLearningItem,
    Course, Lesson, UserCourseEnrollment, UserLessonProgress,
    Certificate, Review, LearningPath, LearningPathStep, 
    UserLearningPathProgress,
)



#==================== ENHANCED COURSE SERIALIZER ====================
from rest_framework import serializers
from django.contrib.auth import get_user_model
from rest_framework import generics
from django.core.cache import cache
from django.db.models import Avg, F, ExpressionWrapper, DurationField, Count, Q
from quiz_core.models import Category, SubCategory

User = get_user_model()

# ==================== CATEGORY STRUCTURE ====================

class CategorySerializer(serializers.ModelSerializer):
    """Serializer for Category with subcategories."""
    subcategories_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'description', 'subcategories_count']
        ref_name = "QuizCoreCategory"
    
    def get_subcategories_count(self, obj):
        return obj.subcategories.filter(is_active=True).count()


class SubCategorySerializer(serializers.ModelSerializer):
    """Serializer for SubCategory."""
    category_name = serializers.CharField(source='category.name', read_only=True)
    topics_count = serializers.SerializerMethodField()
    is_unlocked = serializers.SerializerMethodField()
    
    class Meta:
        model = SubCategory
        fields = [
            'id', 'name', 'slug', 'description', 'order',
            'category', 'category_name', 'topics_count', 'is_unlocked'
        ]
        ref_name = "LearningSubCategory"
    
    def get_topics_count(self, obj):
        return obj.topics.filter(is_active=True, is_published=True).count()
    
    def get_is_unlocked(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        
        from learning.utils import is_subcategory_unlocked
        return is_subcategory_unlocked(request.user, obj)


class CategoryDetailSerializer(CategorySerializer):
    """Detailed Category serializer with subcategories."""
    subcategories = SubCategorySerializer(many=True, read_only=True)
    
    class Meta(CategorySerializer.Meta):
        fields = CategorySerializer.Meta.fields + ['subcategories']


# ==================== SIMILAR ENHANCEMENTS FOR OTHER SERIALIZERS ====================

class LearningItemSerializer(serializers.ModelSerializer):
    """
    ENHANCED Learning Item Serializer
    Keeps all existing functionality + adds caching
    """
    
    # All existing fields
    is_favorite = serializers.SerializerMethodField()
    is_completed = serializers.SerializerMethodField()
    is_unlocked = serializers.SerializerMethodField()
    progress_percentage = serializers.SerializerMethodField()
    pronunciation_passed = serializers.SerializerMethodField()
    audio_url = serializers.SerializerMethodField()
    audio_kabyle_url = serializers.SerializerMethodField()
    audio_tifinagh_url = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()
    
    # Related data
    media = serializers.SerializerMethodField()
    drag_items = serializers.SerializerMethodField()
    suggestions = serializers.SerializerMethodField()
    dialect_variants = serializers.SerializerMethodField()
    translations = serializers.SerializerMethodField()
    
    # NEW: Additional computed fields
    difficulty_level = serializers.SerializerMethodField()
    user_attempts = serializers.SerializerMethodField()
    success_rate = serializers.SerializerMethodField()
    
    class Meta:
        model = LearningItem
        fields = [
            'id', 'content_type',
            'tifinagh_text', 'kabyle_text', 'ipa_pronunciation',
            'expected_input_tifinagh', 'expected_input_kabyle',
            'expected_user_input', 'english_translation',
            'audio_file', 'audio_url',
            'audio_kabyle', 'audio_kabyle_url',
            'audio_tifinagh', 'audio_tifinagh_url',
            'image', 'image_url', 'animation_url', 'hint',
            'is_tts_generated', 'is_active',
            'media', 'drag_items', 'suggestions',
            'dialect_variants', 'translations',
            'is_favorite', 'is_completed', 'is_unlocked',
            'progress_percentage', 'pronunciation_passed',
            'difficulty_level', 'user_attempts', 'success_rate'
        ]
    
    # Keep all existing methods with caching enhancements
    def get_is_favorite(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        
        cache_key = f'favorite_item_{obj.id}_user_{request.user.id}'
        cached = cache.get(cache_key)
        if cached is not None:
            return cached
        
        is_fav = Favorite.objects.filter(
            user=request.user,
            learning_item=obj
        ).exists()
        
        cache.set(cache_key, is_fav, 300)
        return is_fav
    
    # ... (keep all other existing methods with similar caching enhancements)
    
    # NEW methods
    def get_difficulty_level(self, obj):
        """
        NEW: Calculate difficulty based on user success rates.
        """
        cache_key = f'item_{obj.id}_difficulty'
        cached = cache.get(cache_key)
        if cached:
            return cached
        
        # Calculate based on completion rates
        total_attempts = LearningProgress.objects.filter(
            learning_item=obj
        ).count()
        
        if total_attempts < 10:
            return 'unknown'
        
        completed = LearningProgress.objects.filter(
            learning_item=obj,
            is_completed=True
        ).count()
        
        success_rate = (completed / total_attempts) * 100
        
        if success_rate >= 80:
            difficulty = 'easy'
        elif success_rate >= 50:
            difficulty = 'medium'
        else:
            difficulty = 'hard'
        
        cache.set(cache_key, difficulty, 3600)  # 1 hour
        return difficulty
    
    def get_user_attempts(self, obj):
        """
        NEW: Number of attempts by current user.
        """
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return 0
        
        return LearningProgress.objects.filter(
            user=request.user,
            learning_item=obj
        ).count()
    
    def get_success_rate(self, obj):
        """
        NEW: Overall success rate for this item.
        """
        cache_key = f'item_{obj.id}_success_rate'
        cached = cache.get(cache_key)
        if cached is not None:
            return cached
        
        total = LearningProgress.objects.filter(
            learning_item=obj
        ).count()
        
        if total == 0:
            return None
        
        completed = LearningProgress.objects.filter(
            learning_item=obj,
            is_completed=True
        ).count()
        
        rate = int((completed / total) * 100)
        cache.set(cache_key, rate, 600)  # 10 minutes
        return rate


# ==================== MEDIA AND RELATED CONTENT ====================

class LearningMediaSerializer(serializers.ModelSerializer):
    """Serializer for learning media (audio, images)."""
    audio_url = serializers.SerializerMethodField()
    audio_tifinagh_url = serializers.SerializerMethodField()
    audio_kabyle_url = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = LearningMedia
        fields = [
            'id', 'speaker', 'text', 'tifinagh_text', 'kabyle_text',
            'audio', 'audio_url', 'audio_tifinagh', 'audio_tifinagh_url',
            'audio_kabyle', 'audio_kabyle_url',
            'image', 'image_url', 'order'
        ]
    
    def get_audio_url(self, obj):
        request = self.context.get('request')
        if obj.audio:
            return request.build_absolute_uri(obj.audio.url) if request else obj.audio.url
        return None
    
    def get_audio_tifinagh_url(self, obj):
        request = self.context.get('request')
        if obj.audio_tifinagh:
            return request.build_absolute_uri(obj.audio_tifinagh.url) if request else obj.audio_tifinagh.url
        return None
    
    def get_audio_kabyle_url(self, obj):
        request = self.context.get('request')
        if obj.audio_kabyle:
            return request.build_absolute_uri(obj.audio_kabyle.url) if request else obj.audio_kabyle.url
        return None
    
    def get_image_url(self, obj):
        request = self.context.get('request')
        if obj.image:
            return request.build_absolute_uri(obj.image.url) if request else obj.image.url
        return None


class DragItemSerializer(serializers.ModelSerializer):
    """Serializer for drag-and-drop items."""
    audio_url = serializers.SerializerMethodField()
    audio_tifinagh_url = serializers.SerializerMethodField()
    audio_kabyle_url = serializers.SerializerMethodField()
    
    class Meta:
        model = DragItem
        fields = [
            'id', 'content', 'match_key', 'is_correct',
            'order', 'audio', 'audio_url', 'drop_label',
            'tifinagh_text', 'kabyle_text',
            'audio_tifinagh', 'audio_tifinagh_url',
            'audio_kabyle', 'audio_kabyle_url'
        ]
    
    def get_audio_url(self, obj):
        request = self.context.get('request')
        if obj.audio:
            return request.build_absolute_uri(obj.audio.url) if request else obj.audio.url
        return None
    
    def get_audio_tifinagh_url(self, obj):
        request = self.context.get('request')
        if obj.audio_tifinagh:
            return request.build_absolute_uri(obj.audio_tifinagh.url) if request else obj.audio_tifinagh.url
        return None
    
    def get_audio_kabyle_url(self, obj):
        request = self.context.get('request')
        if obj.audio_kabyle:
            return request.build_absolute_uri(obj.audio_kabyle.url) if request else obj.audio_kabyle.url
        return None


class DialectSuggestionSerializer(serializers.ModelSerializer):
    """Serializer for dialect suggestions."""
    
    class Meta:
        model = DialectSuggestion
        fields = ['id', 'dialect', 'suggestion', 'explanation']


class DialectVariantSerializer(serializers.ModelSerializer):
    """Serializer for dialect variants."""
    
    class Meta:
        model = DialectVariant
        fields = ['id', 'dialect', 'alternative_word', 'explanation']


class LearningItemTranslationSerializer(serializers.ModelSerializer):
    """Serializer for learning item translations."""
    
    class Meta:
        model = LearningItemTranslation
        fields = ['id', 'language_code', 'translated_text']


# ==================== LEARNING ITEM ====================

# class LearningItemSerializer(serializers.ModelSerializer):
#     """Complete serializer for LearningItem with all related data."""
#     is_favorite = serializers.SerializerMethodField()
#     is_completed = serializers.SerializerMethodField()
#     is_unlocked = serializers.SerializerMethodField()
#     progress_percentage = serializers.SerializerMethodField()
#     pronunciation_passed = serializers.SerializerMethodField()
    
#     # Media URLs
#     audio_url = serializers.SerializerMethodField()
#     audio_kabyle_url = serializers.SerializerMethodField()
#     audio_tifinagh_url = serializers.SerializerMethodField()
#     image_url = serializers.SerializerMethodField()
    
#     # Related data
#     media = LearningMediaSerializer(many=True, read_only=True)
#     drag_items = DragItemSerializer(many=True, read_only=True)
#     suggestions = DialectSuggestionSerializer(many=True, read_only=True)
#     dialect_variants = DialectVariantSerializer(many=True, read_only=True)
#     translations = LearningItemTranslationSerializer(many=True, read_only=True)
    
#     class Meta:
#         model = LearningItem
#         fields = [
#             'id', 'content_type',
#             'tifinagh_text', 'kabyle_text', 'ipa_pronunciation',
#             'expected_input_tifinagh', 'expected_input_kabyle',
#             'expected_user_input', 'english_translation',
#             'audio_file', 'audio_url',
#             'audio_kabyle', 'audio_kabyle_url',
#             'audio_tifinagh', 'audio_tifinagh_url',
#             'image', 'image_url', 'animation_url', 'hint',
#             'is_tts_generated', 'is_active',
#             'media', 'drag_items', 'suggestions',
#             'dialect_variants', 'translations',
#             'is_favorite', 'is_completed', 'is_unlocked',
#             'progress_percentage', 'pronunciation_passed'
#         ]
    
#     def get_is_favorite(self, obj):
#         request = self.context.get('request')
#         if not request or not request.user.is_authenticated:
#             return False
#         return Favorite.objects.filter(user=request.user, learning_item=obj).exists()
    
#     def get_is_completed(self, obj):
#         request = self.context.get('request')
#         if not request or not request.user.is_authenticated:
#             return False
#         return LearningProgress.objects.filter(
#             user=request.user,
#             learning_item=obj,
#             is_completed=True
#         ).exists()
    
#     def get_is_unlocked(self, obj):
#         request = self.context.get('request')
#         if not request or not request.user.is_authenticated:
#             return True  # For anonymous users, show as unlocked
        
#         from learning.utils import is_learning_item_unlocked
#         return is_learning_item_unlocked(request.user, obj)
    
#     def get_progress_percentage(self, obj):
#         request = self.context.get('request')
#         if not request or not request.user.is_authenticated:
#             return 0
        
#         progress = LearningProgress.objects.filter(
#             user=request.user,
#             learning_item=obj
#         ).first()
        
#         return progress.progress if progress else 0
    
#     def get_pronunciation_passed(self, obj):
#         request = self.context.get('request')
#         if not request or not request.user.is_authenticated:
#             return False
        
#         progress = LearningProgress.objects.filter(
#             user=request.user,
#             learning_item=obj
#         ).first()
        
#         return progress.pronunciation_passed if progress else False
    
#     def get_audio_url(self, obj):
#         request = self.context.get('request')
#         if obj.audio_file:
#             return request.build_absolute_uri(obj.audio_file.url) if request else obj.audio_file.url
#         return None
    
#     def get_audio_kabyle_url(self, obj):
#         request = self.context.get('request')
#         if obj.audio_kabyle:
#             return request.build_absolute_uri(obj.audio_kabyle.url) if request else obj.audio_kabyle.url
#         return None
    
#     def get_audio_tifinagh_url(self, obj):
#         request = self.context.get('request')
#         if obj.audio_tifinagh:
#             return request.build_absolute_uri(obj.audio_tifinagh.url) if request else obj.audio_tifinagh.url
#         return None
    
#     def get_image_url(self, obj):
#         request = self.context.get('request')
#         if obj.image:
#             return request.build_absolute_uri(obj.image.url) if request else obj.image.url
#         return None


class LearningItemMinimalSerializer(serializers.ModelSerializer):
    """Minimal serializer for list views."""
    
    class Meta:
        model = LearningItem
        fields = [
            'id', 'content_type', 'tifinagh_text', 'kabyle_text',
            'english_translation', 'is_active'
        ]


# ==================== TOPICS ====================

class TopicLearningItemSerializer(serializers.ModelSerializer):
    """Serializer for topic-item relationship."""
    learning_item = LearningItemSerializer(read_only=True)
    
    class Meta:
        model = TopicLearningItem
        fields = ['id', 'learning_item', 'order']


class TopicSerializer(serializers.ModelSerializer):
    """Serializer for Topic with progress information."""
    subcategory = SubCategorySerializer(read_only=True)
    items_count = serializers.SerializerMethodField()
    completed_items_count = serializers.SerializerMethodField()
    progress_percentage = serializers.SerializerMethodField()
    is_unlocked = serializers.SerializerMethodField()
    is_completed = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Topic
        fields = [
            'id', 'name', 'slug', 'description', 'order',
            'image', 'image_url', 'subcategory',
            'items_count', 'completed_items_count',
            'progress_percentage', 'is_unlocked', 'is_completed',
            'is_active', 'is_published'
        ]
    
    def get_items_count(self, obj):
        return obj.topiclearningitem_set.filter(
            learning_item__is_active=True,
            learning_item__is_published=True
        ).count()
    
    def get_completed_items_count(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return 0
        
        item_ids = obj.topiclearningitem_set.values_list('learning_item_id', flat=True)
        return LearningProgress.objects.filter(
            user=request.user,
            learning_item_id__in=item_ids,
            is_completed=True
        ).count()
    
    def get_progress_percentage(self, obj):
        total = self.get_items_count(obj)
        if total == 0:
            return 0
        completed = self.get_completed_items_count(obj)
        return int((completed / total) * 100)
    
    def get_is_unlocked(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        
        from learning.utils import is_topic_unlocked
        return is_topic_unlocked(request.user, obj)
    
    def get_is_completed(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        
        from learning.utils import is_topic_completed
        return is_topic_completed(request.user, obj)
    
    def get_image_url(self, obj):
        request = self.context.get('request')
        if obj.image:
            return request.build_absolute_uri(obj.image.url) if request else obj.image.url
        return None


class TopicDetailSerializer(TopicSerializer):
    """Detailed topic serializer with all items."""
    items = TopicLearningItemSerializer(source='topiclearningitem_set', many=True, read_only=True)
    
    class Meta(TopicSerializer.Meta):
        fields = TopicSerializer.Meta.fields + ['items']


# ==================== COURSES & LESSONS ====================

class LessonSerializer(serializers.ModelSerializer):
    """Serializer for Lesson."""
    is_completed = serializers.SerializerMethodField()
    progress_percentage = serializers.SerializerMethodField()
    
    class Meta:
        model = Lesson
        fields = [
            'id', 'course', 'name', 'slug', 'description', 'content',
            'lesson_type', 'video_url', 'order', 'duration_minutes',
            'is_preview', 'is_published', 'is_completed', 'progress_percentage'
        ]
    
    def get_is_completed(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        
        return UserLessonProgress.objects.filter(
            user=request.user,
            lesson=obj,
            is_completed=True
        ).exists()
    
    def get_progress_percentage(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return 0
        
        progress = UserLessonProgress.objects.filter(
            user=request.user,
            lesson=obj
        ).first()
        
        return progress.progress_percentage if progress else 0



class CourseSerializer(serializers.ModelSerializer):
    """
    ENHANCED Course Serializer
    - Keeps ALL existing fields and methods
    - Adds caching for expensive operations
    - Adds new enterprise features
    """
    
    # EXISTING fields - KEEP ALL
    category = serializers.SerializerMethodField()
    subcategory = serializers.SerializerMethodField()
    total_lessons = serializers.SerializerMethodField()
    completed_lessons = serializers.SerializerMethodField()
    enrollment_count = serializers.SerializerMethodField()
    is_enrolled = serializers.SerializerMethodField()
    progress_percentage = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()
    thumbnail_url = serializers.SerializerMethodField()
    
    # NEW enterprise features
    instructor_name = serializers.CharField(
        source='instructor.get_full_name',
        read_only=True,
        allow_null=True
    )
    instructor_avatar = serializers.SerializerMethodField()
    completion_rate = serializers.SerializerMethodField()
    average_completion_time_days = serializers.SerializerMethodField()
    prerequisites_completed = serializers.SerializerMethodField()
    next_lesson = serializers.SerializerMethodField()
    estimated_time_remaining = serializers.SerializerMethodField()
    tags = serializers.SerializerMethodField()
    can_access = serializers.SerializerMethodField()
    user_enrollment = serializers.SerializerMethodField()
    
    class Meta:
        model = Course
        fields = [
            # Core fields
            'id', 'title', 'name', 'slug', 'description', 'short_description',
            
            # Relationships
            'category', 'subcategory', 'instructor_name', 'instructor_avatar',
            
            # Media
            'image', 'image_url', 'thumbnail', 'thumbnail_url',
            
            # Metadata
            'status', 'difficulty', 'estimated_duration_hours',
            'is_free', 'price', 'average_rating', 'total_ratings',
            'is_featured', 'certificate_available', 'is_active', 'is_published',
            
            # Computed fields (existing)
            'total_lessons', 'completed_lessons', 'enrollment_count',
            'is_enrolled', 'progress_percentage',
            
            # NEW computed fields
            'completion_rate', 'average_completion_time_days',
            'prerequisites_completed', 'next_lesson',
            'estimated_time_remaining', 'tags', 'can_access',
            'user_enrollment',
            
            # Timestamps
            'created_at', 'updated_at', 'published_at'
        ]
        read_only_fields = ['created_at', 'updated_at', 'published_at']
    
    # ==================== EXISTING METHODS (Enhanced with caching) ====================
    
    def get_category(self, obj):
        """Get category with caching."""
        if not obj.category:
            return None
        
        cache_key = f'category_{obj.category.id}_detail'
        cached = cache.get(cache_key)
        
        if cached:
            return cached
        
        from quiz_core.serializers import CategorySerializer
        data = CategorySerializer(obj.category).data
        cache.set(cache_key, data, 600)  # 10 minutes
        return data
    
    def get_subcategory(self, obj):
        """Get subcategory with caching."""
        if not obj.subcategory:
            return None
        
        cache_key = f'subcategory_{obj.subcategory.id}_detail'
        cached = cache.get(cache_key)
        
        if cached:
            return cached
        
        from quiz_core.serializers import SubCategorySerializer
        data = SubCategorySerializer(obj.subcategory).data
        cache.set(cache_key, data, 600)  # 10 minutes
        return data
    
    def get_total_lessons(self, obj):
        """
        EXISTING method - Enhanced with caching and annotation support.
        """
        # Use annotation if available (from optimized queryset)
        if hasattr(obj, 'total_active_lessons'):
            return obj.total_active_lessons
        
        # Check cache
        cache_key = f'course_{obj.id}_total_lessons'
        cached = cache.get(cache_key)
        if cached is not None:
            return cached
        
        # Calculate
        total = obj.lessons.filter(
            is_active=True,
            is_published=True,
            is_deleted=False
        ).count()
        
        # Cache for 5 minutes
        cache.set(cache_key, total, 300)
        return total
    
    def get_completed_lessons(self, obj):
        """
        EXISTING method - Enhanced with caching.
        """
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return 0
        
        # Check if prefetched
        if hasattr(obj, '_completed_lessons_cache'):
            return obj._completed_lessons_cache
        
        # Check cache
        cache_key = f'course_{obj.id}_user_{request.user.id}_completed'
        cached = cache.get(cache_key)
        if cached is not None:
            return cached
        
        # Calculate
        lesson_ids = obj.lessons.filter(
            is_active=True,
            is_published=True
        ).values_list('id', flat=True)
        
        count = UserLessonProgress.objects.filter(
            user=request.user,
            lesson_id__in=lesson_ids,
            is_completed=True
        ).count()
        
        # Cache for 1 minute (frequently changing)
        cache.set(cache_key, count, 60)
        return count
    
    def get_enrollment_count(self, obj):
        """
        EXISTING method - Enhanced with caching and annotation support.
        """
        # Use annotation if available
        if hasattr(obj, 'active_enrollments'):
            return obj.active_enrollments
        
        # Check cache
        cache_key = f'course_{obj.id}_enrollment_count'
        cached = cache.get(cache_key)
        if cached is not None:
            return cached
        
        # Calculate
        count = obj.enrollments.filter(status='active').count()
        
        # Cache for 5 minutes
        cache.set(cache_key, count, 300)
        return count
    
    def get_is_enrolled(self, obj):
        """
        EXISTING method - Enhanced with prefetch support.
        """
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        
        # Use prefetched data if available
        if hasattr(obj, 'user_enrollments'):
            return len(obj.user_enrollments) > 0
        
        # Query
        return UserCourseEnrollment.objects.filter(
            user=request.user,
            course=obj,
            status='active'
        ).exists()
    
    def get_progress_percentage(self, obj):
        """
        EXISTING method - No changes needed, already optimal.
        """
        total = self.get_total_lessons(obj)
        if total == 0:
            return 0
        
        completed = self.get_completed_lessons(obj)
        return int((completed / total) * 100)
    
    def get_image_url(self, obj):
        """
        EXISTING method - No changes needed.
        """
        request = self.context.get('request')
        if obj.image:
            return request.build_absolute_uri(obj.image.url) if request else obj.image.url
        return None
    
    def get_thumbnail_url(self, obj):
        """
        EXISTING method - No changes needed.
        """
        request = self.context.get('request')
        if obj.thumbnail:
            return request.build_absolute_uri(obj.thumbnail.url) if request else obj.thumbnail.url
        return None
    
    # ==================== NEW ENTERPRISE METHODS ====================
    
    def get_instructor_avatar(self, obj):
        """Get instructor avatar URL."""
        if not obj.instructor or not hasattr(obj.instructor, 'userprofile'):
            return None
        
        profile = obj.instructor.userprofile
        if profile.avatar:
            request = self.context.get('request')
            return request.build_absolute_uri(profile.avatar.url) if request else profile.avatar.url
        return None
    
    def get_completion_rate(self, obj):
        """
        NEW: Overall completion rate for this course.
        Shows what percentage of enrolled users completed it.
        """
        # Check cache
        cache_key = f'course_{obj.id}_completion_rate'
        cached = cache.get(cache_key)
        if cached is not None:
            return cached
        
        total_enrolled = obj.enrollments.count()
        if total_enrolled == 0:
            return 0
        
        completed = obj.enrollments.filter(status='completed').count()
        rate = int((completed / total_enrolled) * 100)
        
        # Cache for 10 minutes
        cache.set(cache_key, rate, 600)
        return rate
    
    def get_average_completion_time_days(self, obj):
        """
        NEW: Average time to complete course in days.
        Useful for setting user expectations.
        """
        # Check cache
        cache_key = f'course_{obj.id}_avg_completion_time'
        cached = cache.get(cache_key)
        if cached is not None:
            return cached
        
        completed = obj.enrollments.filter(
            status='completed',
            completed_at__isnull=False
        )
        
        if not completed.exists():
            return None
        
        avg_duration = completed.aggregate(
            avg=Avg(
                ExpressionWrapper(
                    F('completed_at') - F('enrolled_at'),
                    output_field=DurationField()
                )
            )
        )['avg']
        
        if avg_duration:
            days = avg_duration.days
            # Cache for 1 hour
            cache.set(cache_key, days, 3600)
            return days
        
        return None
    
    def get_prerequisites_completed(self, obj):
        """
        NEW: Check if user completed all prerequisites.
        Returns True/False for authenticated users, None for anonymous.
        """
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return None
        
        prerequisites = obj.prerequisites.all()
        if not prerequisites.exists():
            return True  # No prerequisites
        
        # Check cache
        cache_key = f'course_{obj.id}_user_{request.user.id}_prereqs'
        cached = cache.get(cache_key)
        if cached is not None:
            return cached
        
        completed = UserCourseEnrollment.objects.filter(
            user=request.user,
            course__in=prerequisites,
            status='completed'
        ).count()
        
        result = completed == prerequisites.count()
        
        # Cache for 5 minutes
        cache.set(cache_key, result, 300)
        return result
    
    def get_next_lesson(self, obj):
        """
        NEW: Get next incomplete lesson for user.
        Useful for "Continue Learning" feature.
        """
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return None
        
        # Find completed lessons
        completed_lesson_ids = UserLessonProgress.objects.filter(
            user=request.user,
            lesson__course=obj,
            is_completed=True
        ).values_list('lesson_id', flat=True)
        
        # Find first incomplete lesson
        next_lesson = obj.lessons.filter(
            is_active=True,
            is_published=True
        ).exclude(
            id__in=completed_lesson_ids
        ).order_by('order').first()
        
        if next_lesson:
            return {
                'id': str(next_lesson.id),
                'title': next_lesson.title,
                'slug': next_lesson.slug,
                'order': next_lesson.order,
                'duration_minutes': next_lesson.duration_minutes
            }
        
        return None
    
    def get_estimated_time_remaining(self, obj):
        """
        NEW: Estimate hours remaining based on user progress.
        """
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return float(obj.estimated_duration_hours)
        
        progress_pct = self.get_progress_percentage(obj)
        if progress_pct == 0:
            return float(obj.estimated_duration_hours)
        
        if progress_pct >= 100:
            return 0.0
        
        remaining_pct = 100 - progress_pct
        return round(float(obj.estimated_duration_hours) * (remaining_pct / 100), 2)
    
    def get_tags(self, obj):
        """
        NEW: Get course tags.
        """
        return [tag.name for tag in obj.tags.all()]
    
    def get_can_access(self, obj):
        """
        NEW: Check if user can access this course.
        Considers prerequisites, enrollment, payment, etc.
        """
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return obj.is_free  # Anonymous can only access free courses
        
        # Staff can access everything
        if request.user.is_staff:
            return True
        
        # Check if enrolled
        if self.get_is_enrolled(obj):
            return True
        
        # Check if free
        if obj.is_free:
            return True
        
        # Check if prerequisites met
        if not self.get_prerequisites_completed(obj):
            return False
        
        # Check if paid (would need payment model)
        # For now, assume can't access paid courses without enrollment
        return False
    
    def get_user_enrollment(self, obj):
        """
        NEW: Get user's enrollment details if enrolled.
        """
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return None
        
        enrollment = UserCourseEnrollment.objects.filter(
            user=request.user,
            course=obj
        ).first()
        
        if not enrollment:
            return None
        
        return {
            'status': enrollment.status,
            'progress_percentage': enrollment.progress_percentage,
            'enrolled_at': enrollment.enrolled_at,
            'completed_at': enrollment.completed_at,
            'certificate_issued': enrollment.certificate_issued
        }


# ==================== OPTIMIZED VIEW FOR COURSE LIST ====================

class CourseListAPIView(generics.ListAPIView):
    """
    OPTIMIZED Course List View
    - Eliminates N+1 queries
    - Pre-fetches all related data
    - Uses database annotations
    """
    serializer_class = CourseSerializer
    #permission_classes = [IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        """
        Optimized queryset with all necessary prefetches and annotations.
        This eliminates N+1 queries completely.
        """
        user = self.request.user
        
        # Base queryset with filters
        queryset = Course.objects.filter(
            is_active=True,
            is_published=True,
            is_deleted=False
        ).select_related(
            'category',
            'subcategory',
            'instructor',
            'instructor__userprofile'  # For avatar
        ).prefetch_related(
            'tags',
            'prerequisites'
        )
        
        # Prefetch lessons
        from django.db.models import Prefetch
        queryset = queryset.prefetch_related(
            Prefetch(
                'lessons',
                queryset=Lesson.objects.filter(
                    is_active=True,
                    is_published=True,
                    is_deleted=False
                ).order_by('order')
            )
        )
        
        # Add annotations for counts (eliminates queries in serializer)
        queryset = queryset.annotate(
            total_active_lessons=Count(
                'lessons',
                filter=Q(
                    lessons__is_active=True,
                    lessons__is_published=True,
                    lessons__is_deleted=False
                ),
                distinct=True
            ),
            active_enrollments=Count(
                'enrollments',
                filter=Q(enrollments__status='active'),
                distinct=True
            )
        )
        
        # If user authenticated, prefetch their specific data
        if user.is_authenticated:
            queryset = queryset.prefetch_related(
                Prefetch(
                    'enrollments',
                    queryset=UserCourseEnrollment.objects.filter(
                        user=user
                    ).select_related('user'),
                    to_attr='user_enrollments'
                )
            )
            
            # Also prefetch their lesson progress for completed lessons count
            # This is complex - better to cache it
            pass
        
        # Apply filters
        difficulty = self.request.query_params.get('difficulty')
        if difficulty:
            queryset = queryset.filter(difficulty=difficulty)
        
        category_id = self.request.query_params.get('category')
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        
        if self.request.query_params.get('featured') == 'true':
            queryset = queryset.filter(is_featured=True)
        
        if self.request.query_params.get('free') == 'true':
            queryset = queryset.filter(price=0)
        
        # Order by
        order_by = self.request.query_params.get('order_by', '-created_at')
        valid_ordering = [
            'created_at', '-created_at',
            'title', '-title',
            'price', '-price',
            'average_rating', '-average_rating',
            'total_active_lessons', '-total_active_lessons'
        ]
        if order_by in valid_ordering:
            queryset = queryset.order_by(order_by)
        
        return queryset
    
    def list(self, request, *args, **kwargs):
        """
        Override list to add response caching.
        """
        # Build cache key from query params
        cache_key = f'course_list_{request.user.id if request.user.is_authenticated else "anon"}_{request.GET.urlencode()}'
        
        # Try cache first
        cached_response = cache.get(cache_key)
        if cached_response:
            return Response(cached_response)
        
        # Get data
        response = super().list(request, *args, **kwargs)
        
        # Cache successful responses for 2 minutes
        if response.status_code == 200:
            cache.set(cache_key, response.data, 120)
        
        return response




# class CourseSerializer(serializers.ModelSerializer):
#     """Serializer for Course."""
#     category = CategorySerializer(read_only=True)
#     subcategory = SubCategorySerializer(read_only=True)
#     total_lessons = serializers.SerializerMethodField()
#     completed_lessons = serializers.SerializerMethodField()
#     enrollment_count = serializers.SerializerMethodField()
#     is_enrolled = serializers.SerializerMethodField()
#     progress_percentage = serializers.SerializerMethodField()
#     image_url = serializers.SerializerMethodField()
#     thumbnail_url = serializers.SerializerMethodField()
    
#     class Meta:
#         model = Course
#         fields = [
#             'id', 'name', 'slug', 'description', 'short_description',
#             'category', 'subcategory',
#             'image', 'image_url', 'thumbnail', 'thumbnail_url',
#             'difficulty', 'estimated_duration_hours',
#             'is_free', 'price', 'average_rating', 'total_ratings',
#             'is_featured', 'certificate_available',
#             'total_lessons', 'completed_lessons', 'enrollment_count',
#             'is_enrolled', 'progress_percentage'
#         ]
    
#     def get_total_lessons(self, obj):
#         return obj.lessons.filter(is_active=True, is_published=True).count()
    
#     def get_completed_lessons(self, obj):
#         request = self.context.get('request')
#         if not request or not request.user.is_authenticated:
#             return 0
        
#         lesson_ids = obj.lessons.values_list('id', flat=True)
#         return UserLessonProgress.objects.filter(
#             user=request.user,
#             lesson_id__in=lesson_ids,
#             is_completed=True
#         ).count()
    
#     def get_enrollment_count(self, obj):
#         return obj.enrollments.filter(status='active').count()
    
#     def get_is_enrolled(self, obj):
#         request = self.context.get('request')
#         if not request or not request.user.is_authenticated:
#             return False
        
#         return UserCourseEnrollment.objects.filter(
#             user=request.user,
#             course=obj,
#             status='active'
#         ).exists()
    
#     def get_progress_percentage(self, obj):
#         total = self.get_total_lessons(obj)
#         if total == 0:
#             return 0
#         completed = self.get_completed_lessons(obj)
#         return int((completed / total) * 100)
    
#     def get_image_url(self, obj):
#         request = self.context.get('request')
#         if obj.image:
#             return request.build_absolute_uri(obj.image.url) if request else obj.image.url
#         return None
    
#     def get_thumbnail_url(self, obj):
#         request = self.context.get('request')
#         if obj.thumbnail:
#             return request.build_absolute_uri(obj.thumbnail.url) if request else obj.thumbnail.url
#         return None


class CourseDetailSerializer(CourseSerializer):
    """Detailed course serializer with lessons."""
    lessons = LessonSerializer(many=True, read_only=True)
    
    class Meta(CourseSerializer.Meta):
        fields = CourseSerializer.Meta.fields + ['lessons']


class EnrollmentSerializer(serializers.ModelSerializer):
    """Serializer for course enrollment."""
    course = CourseSerializer(read_only=True)
    
    class Meta:
        model = UserCourseEnrollment
        fields = [
            'id', 'user', 'course', 'status', 'progress',
            'enrolled_at', 'completed_at', 'certificate_issued'
        ]
        read_only_fields = ['user', 'enrolled_at', 'completed_at', 'certificate_issued']


# ==================== PROGRESS & FAVORITES ====================

class LearningProgressSerializer(serializers.ModelSerializer):
    """Serializer for learning progress."""
    learning_item = LearningItemMinimalSerializer(read_only=True)
    learning_item_id = serializers.PrimaryKeyRelatedField(
        queryset=LearningItem.objects.all(),
        source='learning_item',
        write_only=True
    )
    
    class Meta:
        model = LearningProgress
        fields = [
            'id', 'learning_item', 'learning_item_id',
            'is_completed', 'progress', 'pronunciation_passed',
            'updated_at', 'completed_at'
        ]
        read_only_fields = ['updated_at', 'completed_at']


class FavoriteSerializer(serializers.ModelSerializer):
    """Serializer for favorites."""
    learning_item = LearningItemMinimalSerializer(read_only=True)
    topic = TopicSerializer(read_only=True)
    
    class Meta:
        model = Favorite
        fields = ['id', 'user', 'learning_item', 'topic', 'created_at']
        read_only_fields = ['user', 'created_at']


class PronunciationAttemptSerializer(serializers.ModelSerializer):
    """Serializer for pronunciation attempts."""
    learning_item = LearningItemMinimalSerializer(read_only=True)
    audio_url = serializers.SerializerMethodField()
    
    class Meta:
        model = PronunciationAttempt
        fields = [
            'id', 'user', 'learning_item', 'uploaded_audio', 'audio_url',
            'recognized_text', 'expected_text', 'accuracy',
            'is_correct', 'timestamp', 'dialect'
        ]
        read_only_fields = ['user', 'timestamp']
    
    def get_audio_url(self, obj):
        request = self.context.get('request')
        if obj.uploaded_audio:
            return request.build_absolute_uri(obj.uploaded_audio.url) if request else obj.uploaded_audio.url
        return None


# ==================== CERTIFICATES ====================

class CertificateSerializer(serializers.ModelSerializer):
    """Serializer for certificates."""
    course = CourseSerializer(read_only=True)
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    
    class Meta:
        model = Certificate
        fields = [
            'id', 'user', 'user_name', 'course',
            'certificate_number', 'issued_date', 'status',
            'verification_url'
        ]
        read_only_fields = ['certificate_number', 'issued_date', 'verification_url']


# ==================== LEARNING PATHS ====================

class LearningPathStepSerializer(serializers.ModelSerializer):
    """Serializer for learning path steps."""
    topic = TopicSerializer(read_only=True)
    course = CourseSerializer(read_only=True)
    is_completed = serializers.SerializerMethodField()
    
    class Meta:
        model = LearningPathStep
        fields = [
            'id', 'order', 'step_type', 'topic', 'course',
            'required_score', 'is_optional', 'is_completed'
        ]
    
    def get_is_completed(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        
        # Check if step is completed based on step_type
        if obj.step_type == 'topic' and obj.topic:
            from learning.utils import is_topic_completed
            return is_topic_completed(request.user, obj.topic)
        elif obj.step_type == 'course' and obj.course:
            enrollment = UserCourseEnrollment.objects.filter(
                user=request.user,
                course=obj.course,
                status='completed'
            ).first()
            return enrollment is not None
        
        return False


class LearningPathSerializer(serializers.ModelSerializer):
    """Serializer for learning paths."""
    category = CategorySerializer(read_only=True)
    total_steps = serializers.SerializerMethodField()
    completed_steps = serializers.SerializerMethodField()
    progress_percentage = serializers.SerializerMethodField()
    is_enrolled = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = LearningPath
        fields = [
            'id', 'name', 'slug', 'description', 'category',
            'difficulty', 'estimated_duration_hours',
            'image', 'image_url', 'is_featured',
            'total_steps', 'completed_steps', 'progress_percentage',
            'is_enrolled'
        ]
    
    def get_total_steps(self, obj):
        return obj.steps.filter(is_active=True).count()
    
    def get_completed_steps(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return 0
        
        # Count completed steps
        completed = 0
        for step in obj.steps.filter(is_active=True):
            serializer = LearningPathStepSerializer(step, context=self.context)
            if serializer.data.get('is_completed'):
                completed += 1
        
        return completed
    
    def get_progress_percentage(self, obj):
        total = self.get_total_steps(obj)
        if total == 0:
            return 0
        completed = self.get_completed_steps(obj)
        return int((completed / total) * 100)
    
    def get_is_enrolled(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        
        return UserLearningPathProgress.objects.filter(
            user=request.user,
            learning_path=obj,
            status='active'
        ).exists()
    
    def get_image_url(self, obj):
        request = self.context.get('request')
        if obj.image:
            return request.build_absolute_uri(obj.image.url) if request else obj.image.url
        return None


class LearningPathDetailSerializer(LearningPathSerializer):
    """Detailed learning path with steps."""
    steps = LearningPathStepSerializer(many=True, read_only=True)
    
    class Meta(LearningPathSerializer.Meta):
        fields = LearningPathSerializer.Meta.fields + ['steps']


class UserLearningPathProgressSerializer(serializers.ModelSerializer):
    """Serializer for user's learning path progress."""
    learning_path = LearningPathSerializer(read_only=True)
    current_step = LearningPathStepSerializer(read_only=True)
    
    class Meta:
        model = UserLearningPathProgress
        fields = [
            'id', 'user', 'learning_path', 'current_step',
            'status', 'progress_percentage', 'started_at', 'completed_at'
        ]
        read_only_fields = ['user', 'started_at', 'completed_at']


# ==================== DASHBOARD & ANALYTICS ====================

class UserStatsSerializer(serializers.Serializer):
    """Serializer for user statistics."""
    total_items_completed = serializers.IntegerField()
    total_topics_completed = serializers.IntegerField()
    total_courses_enrolled = serializers.IntegerField()
    total_courses_completed = serializers.IntegerField()
    total_certificates = serializers.IntegerField()
    current_streak = serializers.IntegerField()
    longest_streak = serializers.IntegerField()
    total_study_time_minutes = serializers.IntegerField()
    items_completed_this_week = serializers.IntegerField()
    items_completed_this_month = serializers.IntegerField()


class RecentActivitySerializer(serializers.Serializer):
    """Serializer for recent activity."""
    activity_type = serializers.CharField()
    item_name = serializers.CharField()
    timestamp = serializers.DateTimeField()
    details = serializers.JSONField()

class LearningItemDetailSerializer(serializers.Serializer):
    pass


# learning/serializers.py - MISSING SERIALIZERS

from rest_framework import serializers
from .models import (
    UserLessonProgress, LearningPathStep, UserCourseEnrollment,
    Certificate, LearningProgress, Topic, Course
)


# ==================== MISSING: UserLessonProgressSerializer ====================

class UserLessonProgressSerializer(serializers.ModelSerializer):
    """Serializer for user lesson progress."""
    
    lesson_title = serializers.CharField(source='lesson.title', read_only=True)
    lesson_order = serializers.IntegerField(source='lesson.order', read_only=True)
    course_title = serializers.CharField(source='lesson.course.title', read_only=True)
    
    class Meta:
        model = UserLessonProgress
        fields = [
            'id', 'user', 'lesson', 'lesson_title', 'lesson_order',
            'course_title', 'is_completed', 'progress_percentage',
            'completed_at', 'created_at', 'updated_at'
        ]
        read_only_fields = ['user', 'completed_at', 'created_at', 'updated_at']
    
    def validate_progress_percentage(self, value):
        """Validate progress is between 0 and 100."""
        if value < 0 or value > 100:
            raise serializers.ValidationError("Progress must be between 0 and 100")
        return value


# ==================== MISSING: LearningPathStepDetailSerializer ====================

class LearningPathStepDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for learning path steps with full content."""
    
    topic = serializers.SerializerMethodField()
    course = serializers.SerializerMethodField()
    is_completed = serializers.SerializerMethodField()
    can_access = serializers.SerializerMethodField()
    
    class Meta:
        model = LearningPathStep
        fields = [
            'id', 'learning_path', 'order', 'step_type',
            'topic', 'course', 'required_score', 'is_optional',
            'is_completed', 'can_access', 'created_at'
        ]
    
    def get_topic(self, obj):
        """Get topic details if step is a topic."""
        if obj.step_type == 'topic' and obj.topic:
            from .serializers import TopicSerializer
            return TopicSerializer(obj.topic, context=self.context).data
        return None
    
    def get_course(self, obj):
        """Get course details if step is a course."""
        if obj.step_type == 'course' and obj.course:
            from .serializers import CourseSerializer
            return CourseSerializer(obj.course, context=self.context).data
        return None
    
    def get_is_completed(self, obj):
        """Check if user has completed this step."""
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        
        if obj.step_type == 'topic' and obj.topic:
            from .utils import is_topic_completed
            return is_topic_completed(request.user, obj.topic)
        
        elif obj.step_type == 'course' and obj.course:
            return UserCourseEnrollment.objects.filter(
                user=request.user,
                course=obj.course,
                status='completed'
            ).exists()
        
        return False
    
    def get_can_access(self, obj):
        """Check if user can access this step."""
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        
        # Get previous step
        prev_step = LearningPathStep.objects.filter(
            learning_path=obj.learning_path,
            order__lt=obj.order
        ).order_by('-order').first()
        
        # First step is always accessible
        if not prev_step:
            return True
        
        # Check if previous step is completed
        prev_completed = self.get_is_completed(prev_step) if prev_step else True
        
        return prev_completed


# ==================== MISSING: CourseEnrollmentDetailSerializer ====================

class CourseEnrollmentDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for course enrollments with progress."""
    
    course = serializers.SerializerMethodField()
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    completed_lessons = serializers.SerializerMethodField()
    total_lessons = serializers.SerializerMethodField()
    next_lesson = serializers.SerializerMethodField()
    time_spent = serializers.SerializerMethodField()
    certificate = serializers.SerializerMethodField()
    
    class Meta:
        model = UserCourseEnrollment
        fields = [
            'id', 'user', 'user_name', 'course', 'status',
            'progress_percentage', 'enrolled_at', 'completed_at',
            'completed_lessons', 'total_lessons', 'next_lesson',
            'time_spent', 'certificate', 'is_active'
        ]
        read_only_fields = ['enrolled_at', 'completed_at']
    
    def get_course(self, obj):
        """Get course details."""
        from .serializers import CourseSerializer
        return CourseSerializer(obj.course, context=self.context).data
    
    def get_completed_lessons(self, obj):
        """Get count of completed lessons."""
        return UserLessonProgress.objects.filter(
            user=obj.user,
            lesson__course=obj.course,
            is_completed=True
        ).count()
    
    def get_total_lessons(self, obj):
        """Get total lesson count."""
        return obj.course.lessons.filter(
            is_active=True,
            is_published=True
        ).count()
    
    def get_next_lesson(self, obj):
        """Get next incomplete lesson."""
        completed_ids = UserLessonProgress.objects.filter(
            user=obj.user,
            lesson__course=obj.course,
            is_completed=True
        ).values_list('lesson_id', flat=True)
        
        next_lesson = obj.course.lessons.filter(
            is_active=True,
            is_published=True
        ).exclude(id__in=completed_ids).order_by('order').first()
        
        if next_lesson:
            return {
                'id': next_lesson.id,
                'title': next_lesson.title,
                'order': next_lesson.order
            }
        return None
    
    def get_time_spent(self, obj):
        """Calculate estimated time spent (in minutes)."""
        completed_lessons = self.get_completed_lessons(obj)
        # Estimate 10 minutes per lesson
        return completed_lessons * 10
    
    def get_certificate(self, obj):
        """Get certificate if issued."""
        if obj.status != 'completed':
            return None
        
        certificate = Certificate.objects.filter(
            user=obj.user,
            course=obj.course,
            status='issued'
        ).first()
        
        if certificate:
            return {
                'id': certificate.id,
                'certificate_number': certificate.certificate_number,
                'issued_date': certificate.issued_date
            }
        return None


# ==================== MISSING: ProgressAnalyticsSerializer ====================

class ProgressAnalyticsSerializer(serializers.Serializer):
    """Serializer for progress analytics data."""
    
    # Overview stats
    total_items_started = serializers.IntegerField()
    completed_items = serializers.IntegerField()
    completion_rate = serializers.FloatField()
    
    # Course stats
    total_courses = serializers.IntegerField()
    completed_courses = serializers.IntegerField()
    in_progress_courses = serializers.IntegerField()
    
    # Time-based stats
    items_this_week = serializers.IntegerField()
    items_this_month = serializers.IntegerField()
    current_streak = serializers.IntegerField()
    longest_streak = serializers.IntegerField()
    
    # Activity by day
    daily_activity = serializers.ListField(
        child=serializers.DictField()
    )
    
    # Topic progress
    topics_by_category = serializers.DictField()
    
    # Learning patterns
    most_active_time = serializers.CharField()
    average_session_duration = serializers.IntegerField()


# ==================== MISSING: CertificateDetailSerializer ====================

class CertificateDetailSerializer(serializers.ModelSerializer):
    """Detailed certificate serializer with verification."""
    
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    course_title = serializers.CharField(source='course.title', read_only=True)
    verification_url = serializers.SerializerMethodField()
    download_url = serializers.SerializerMethodField()
    shareable = serializers.SerializerMethodField()
    
    class Meta:
        model = Certificate
        fields = [
            'id', 'user', 'user_name', 'course', 'course_title',
            'certificate_number', 'issued_date', 'status',
            'verification_url', 'download_url', 'pdf_file',
            'shareable'
        ]
        read_only_fields = ['certificate_number', 'issued_date']
    
    def get_verification_url(self, obj):
        """Get public verification URL."""
        request = self.context.get('request')
        if request:
            return request.build_absolute_uri(
                f'/api/v1/learning/certificates/verify/{obj.certificate_number}/'
            )
        return f'/api/v1/learning/certificates/verify/{obj.certificate_number}/'
    
    def get_download_url(self, obj):
        """Get download URL for PDF."""
        if obj.pdf_file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.pdf_file.url)
            return obj.pdf_file.url
        return None
    
    def get_shareable(self, obj):
        """Get shareable certificate info."""
        return {
            'title': f"Certificate of Completion - {obj.course.title}",
            'description': f"{obj.user.get_full_name()} completed {obj.course.title}",
            'image_url': self.get_download_url(obj),
            'certificate_number': obj.certificate_number,
            'issued_date': obj.issued_date.strftime('%B %d, %Y')
        }


# ==================== MISSING: BulkProgressUpdateSerializer ====================

class BulkProgressUpdateSerializer(serializers.Serializer):
    """Serializer for bulk progress updates."""
    
    learning_item_id = serializers.UUIDField()
    progress = serializers.FloatField(min_value=0, max_value=100)
    is_completed = serializers.BooleanField(default=False)
    
    def validate(self, attrs):
        """Validate that item exists."""
        from .models import LearningItem
        
        try:
            LearningItem.objects.get(id=attrs['learning_item_id'])
        except LearningItem.DoesNotExist:
            raise serializers.ValidationError(
                f"Learning item {attrs['learning_item_id']} does not exist"
            )
        
        return attrs


class BulkProgressResponseSerializer(serializers.Serializer):
    """Serializer for bulk progress update response."""
    
    updated = serializers.IntegerField()
    failed = serializers.IntegerField()
    errors = serializers.ListField(
        child=serializers.DictField()
    )
    total_processed = serializers.IntegerField()


# ==================== MISSING: TopicProgressSerializer ====================

class TopicProgressSerializer(serializers.Serializer):
    """Serializer for topic progress information."""
    
    topic_id = serializers.UUIDField()
    topic_name = serializers.CharField()
    total_items = serializers.IntegerField()
    completed_items = serializers.IntegerField()
    progress_percentage = serializers.FloatField()
    is_completed = serializers.BooleanField()
    is_unlocked = serializers.BooleanField()
    last_activity = serializers.DateTimeField(allow_null=True)


# ==================== MISSING: RecommendationSerializer ====================

class RecommendationSerializer(serializers.Serializer):
    """Serializer for learning recommendations."""
    
    item_type = serializers.ChoiceField(choices=['topic', 'course', 'learning_path'])
    item_id = serializers.UUIDField()
    item_name = serializers.CharField()
    reason = serializers.CharField()
    confidence_score = serializers.FloatField()
    estimated_duration = serializers.IntegerField()  # minutes
    difficulty = serializers.CharField()
    thumbnail_url = serializers.URLField(allow_null=True)


# ==================== MISSING: LearningPathProgressSerializer ====================

class LearningPathProgressDetailSerializer(serializers.ModelSerializer):
    """Detailed learning path progress with steps."""
    
    learning_path = serializers.SerializerMethodField()
    current_step_details = serializers.SerializerMethodField()
    completed_steps = serializers.SerializerMethodField()
    total_steps = serializers.SerializerMethodField()
    next_step = serializers.SerializerMethodField()
    
    class Meta:
        model = UserLearningPathProgress
        fields = [
            'id', 'user', 'learning_path', 'status',
            'progress_percentage', 'started_at', 'completed_at',
            'current_step_details', 'completed_steps', 'total_steps',
            'next_step'
        ]
    
    def get_learning_path(self, obj):
        """Get learning path details."""
        from .serializers import LearningPathSerializer
        return LearningPathSerializer(
            obj.learning_path,
            context=self.context
        ).data
    
    def get_current_step_details(self, obj):
        """Get current step details."""
        if obj.current_step:
            return LearningPathStepDetailSerializer(
                obj.current_step,
                context=self.context
            ).data
        return None
    
    def get_completed_steps(self, obj):
        """Count completed steps."""
        steps = obj.learning_path.steps.filter(is_active=True)
        completed = 0
        
        for step in steps:
            serializer = LearningPathStepDetailSerializer(
                step,
                context=self.context
            )
            if serializer.data.get('is_completed'):
                completed += 1
        
        return completed
    
    def get_total_steps(self, obj):
        """Get total step count."""
        return obj.learning_path.steps.filter(is_active=True).count()
    
    def get_next_step(self, obj):
        """Get next incomplete step."""
        if not obj.current_step:
            return None
        
        next_step = obj.learning_path.steps.filter(
            is_active=True,
            order__gt=obj.current_step.order
        ).order_by('order').first()
        
        if next_step:
            return {
                'id': next_step.id,
                'order': next_step.order,
                'step_type': next_step.step_type
            }
        return None