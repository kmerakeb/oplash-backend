# resources/serializers.py
"""
Resources Management Serializers - Enterprise LMS
Complete serializers for all resource operations
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.db import transaction
from django.core.files.storage import default_storage

from resources.models import (
    ResourceCategory, Resource, ResourceTag,
    ResourceCollection, CollectionItem,
    ResourceView, ResourceDownload, ResourceRating,
    ResourceFavorite, ResourceComment, CommentLike,
    ResourceShare, ResourceAnalytics, ResourceReport
)

import os

User = get_user_model()


# ==================== USER SERIALIZER ====================

class UserMinimalSerializer(serializers.ModelSerializer):
    """Minimal user info for nested serialization."""
    full_name = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'full_name']
        read_only_fields = fields
        ref_name = "ResourceUserMinimal"
    
    def get_full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}".strip() or obj.username


# ==================== CATEGORY SERIALIZERS ====================

class ResourceCategorySerializer(serializers.ModelSerializer):
    """Serializer for resource categories."""
    resource_count = serializers.SerializerMethodField()
    subcategories = serializers.SerializerMethodField()
    
    class Meta:
        model = ResourceCategory
        fields = [
            'id', 'name', 'slug', 'description', 'icon', 'color',
            'parent', 'order', 'is_active', 'resource_count',
            'subcategories', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']
    
    def get_resource_count(self, obj):
        return obj.resources.filter(status='published').count()
    
    def get_subcategories(self, obj):
        if obj.subcategories.exists():
            return ResourceCategoryMinimalSerializer(
                obj.subcategories.all(),
                many=True
            ).data
        return []


class ResourceCategoryMinimalSerializer(serializers.ModelSerializer):
    """Minimal category info."""
    class Meta:
        model = ResourceCategory
        fields = ['id', 'name', 'slug', 'icon', 'color']


# ==================== TAG SERIALIZERS ====================

class ResourceTagSerializer(serializers.ModelSerializer):
    """Serializer for resource tags."""
    class Meta:
        model = ResourceTag
        fields = ['id', 'name', 'slug', 'usage_count', 'created_at']
        read_only_fields = ['usage_count', 'created_at']


# ==================== RESOURCE SERIALIZERS ====================

class ResourceListSerializer(serializers.ModelSerializer):
    """Serializer for listing resources."""
    category_name = serializers.CharField(source='category.name', read_only=True)
    author_name = serializers.CharField(source='author.username', read_only=True)
    file_extension = serializers.SerializerMethodField()
    is_favorited = serializers.SerializerMethodField()
    user_rating = serializers.SerializerMethodField()
    
    class Meta:
        model = Resource
        fields = [
            'id', 'title', 'slug', 'description', 'category', 'category_name',
            'resource_type', 'access_level', 'status', 'is_featured',
            'is_downloadable', 'thumbnail', 'duration_minutes', 'page_count',
            'author', 'author_name', 'file_size', 'file_extension',
            'view_count', 'download_count', 'favorite_count',
            'avg_rating', 'rating_count', 'difficulty_level',
            'is_favorited', 'user_rating', 'created_at', 'published_at'
        ]
        read_only_fields = [
            'view_count', 'download_count', 'favorite_count',
            'avg_rating', 'rating_count', 'created_at', 'published_at'
        ]
    
    def get_file_extension(self, obj):
        return obj.get_file_extension()
    
    def get_is_favorited(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        return obj.favorites.filter(user=request.user).exists()
    
    def get_user_rating(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return None
        
        try:
            rating = obj.ratings.get(user=request.user)
            return rating.rating
        except ResourceRating.DoesNotExist:
            return None


class ResourceDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for a single resource."""
    category = ResourceCategorySerializer(read_only=True)
    author = UserMinimalSerializer(read_only=True)
    uploaded_by = UserMinimalSerializer(read_only=True)
    tags = ResourceTagSerializer(many=True, read_only=True)
    file_extension = serializers.SerializerMethodField()
    file_url = serializers.SerializerMethodField()
    is_favorited = serializers.SerializerMethodField()
    user_rating = serializers.SerializerMethodField()
    can_download = serializers.SerializerMethodField()
    related_resources = serializers.SerializerMethodField()
    
    class Meta:
        model = Resource
        fields = '__all__'
        read_only_fields = [
            'view_count', 'download_count', 'favorite_count',
            'avg_rating', 'rating_count', 'created_at',
            'updated_at', 'published_at'
        ]
    
    def get_file_extension(self, obj):
        return obj.get_file_extension()
    
    def get_file_url(self, obj):
        if obj.file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.file.url)
        return None
    
    def get_is_favorited(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        return obj.favorites.filter(user=request.user).exists()
    
    def get_user_rating(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return None
        
        try:
            rating = obj.ratings.get(user=request.user)
            return {
                'rating': rating.rating,
                'review': rating.review,
                'created_at': rating.created_at
            }
        except ResourceRating.DoesNotExist:
            return None
    
    def get_can_download(self, obj):
        request = self.context.get('request')
        if not obj.is_downloadable:
            return False
        
        if obj.access_level == 'public':
            return True
        
        if not request or not request.user.is_authenticated:
            return False
        
        user = request.user
        
        if obj.access_level == 'authenticated':
            return True
        elif obj.access_level == 'instructor' and user.is_staff:
            return True
        elif obj.access_level == 'private' and obj.author == user:
            return True
        
        # TODO: Check enrollment status for 'enrolled' access level
        # TODO: Check premium status for 'premium' access level
        
        return False
    
    def get_related_resources(self, obj):
        # Get related resources by category and tags
        related = Resource.objects.filter(
            status='published',
            category=obj.category
        ).exclude(id=obj.id)
        
        # Add tag-based similarity
        if obj.tags.exists():
            related = related.filter(
                tags__in=obj.tags.all()
            ).distinct()
        
        related = related[:5]
        
        return ResourceListSerializer(
            related,
            many=True,
            context=self.context
        ).data


class ResourceCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating resources."""
    tag_ids = serializers.ListField(
        child=serializers.UUIDField(),
        write_only=True,
        required=False
    )
    
    class Meta:
        model = Resource
        fields = [
            'title', 'slug', 'description', 'category', 'resource_type',
            'file', 'external_url', 'thumbnail', 'access_level', 'status',
            'is_featured', 'is_downloadable', 'duration_minutes', 'page_count',
            'source', 'license_type', 'copyright_info', 'language',
            'difficulty_level', 'meta_description', 'meta_keywords',
            'tag_ids'
        ]
    
    def validate(self, data):
        # Validate that either file or external_url is provided
        resource_type = data.get('resource_type')
        
        if resource_type == 'link':
            if not data.get('external_url'):
                raise serializers.ValidationError(
                    "External URL is required for link resources"
                )
        else:
            if not data.get('file') and not data.get('external_url'):
                raise serializers.ValidationError(
                    "Either file or external URL must be provided"
                )
        
        return data
    
    def create(self, validated_data):
        tag_ids = validated_data.pop('tag_ids', [])
        
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            validated_data['uploaded_by'] = request.user
            if not validated_data.get('author'):
                validated_data['author'] = request.user
        
        # Set file metadata
        if validated_data.get('file'):
            file_obj = validated_data['file']
            validated_data['file_size'] = file_obj.size
            validated_data['file_type'] = file_obj.content_type
        
        resource = Resource.objects.create(**validated_data)
        
        # Add tags
        if tag_ids:
            tags = ResourceTag.objects.filter(id__in=tag_ids)
            resource.tags.set(tags)
        
        # Create analytics
        ResourceAnalytics.objects.create(resource=resource)
        
        return resource


class ResourceUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating resources."""
    tag_ids = serializers.ListField(
        child=serializers.UUIDField(),
        write_only=True,
        required=False
    )
    
    class Meta:
        model = Resource
        fields = [
            'title', 'description', 'category', 'resource_type',
            'thumbnail', 'access_level', 'status', 'is_featured',
            'is_downloadable', 'duration_minutes', 'page_count',
            'source', 'license_type', 'copyright_info', 'language',
            'difficulty_level', 'meta_description', 'meta_keywords',
            'tag_ids'
        ]
    
    def update(self, instance, validated_data):
        tag_ids = validated_data.pop('tag_ids', None)
        
        # Update published date if status changed to published
        if validated_data.get('status') == 'published' and not instance.published_at:
            validated_data['published_at'] = timezone.now()
        
        resource = super().update(instance, validated_data)
        
        # Update tags
        if tag_ids is not None:
            tags = ResourceTag.objects.filter(id__in=tag_ids)
            resource.tags.set(tags)
        
        return resource


# ==================== COLLECTION SERIALIZERS ====================

class ResourceCollectionListSerializer(serializers.ModelSerializer):
    """Serializer for listing collections."""
    created_by_name = serializers.CharField(source='created_by.username', read_only=True)
    is_subscribed = serializers.SerializerMethodField()
    
    class Meta:
        model = ResourceCollection
        fields = [
            'id', 'name', 'slug', 'description', 'created_by',
            'created_by_name', 'is_public', 'is_featured',
            'cover_image', 'resource_count', 'subscriber_count',
            'is_subscribed', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'resource_count', 'subscriber_count', 'created_at', 'updated_at'
        ]
    
    def get_is_subscribed(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        # TODO: Implement subscription tracking
        return False


class CollectionItemSerializer(serializers.ModelSerializer):
    """Serializer for collection items."""
    resource = ResourceListSerializer(read_only=True)
    added_by_name = serializers.CharField(source='added_by.username', read_only=True)
    
    class Meta:
        model = CollectionItem
        fields = [
            'id', 'collection', 'resource', 'order', 'notes',
            'added_by', 'added_by_name', 'added_at'
        ]
        read_only_fields = ['added_at']


class ResourceCollectionDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for a collection."""
    created_by = UserMinimalSerializer(read_only=True)
    items = CollectionItemSerializer(many=True, read_only=True)
    is_subscribed = serializers.SerializerMethodField()
    
    class Meta:
        model = ResourceCollection
        fields = [
            'id', 'name', 'slug', 'description', 'created_by',
            'is_public', 'is_featured', 'cover_image',
            'resource_count', 'subscriber_count', 'items',
            'is_subscribed', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'resource_count', 'subscriber_count', 'created_at', 'updated_at'
        ]
    
    def get_is_subscribed(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        # TODO: Implement subscription tracking
        return False


class ResourceCollectionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating collections."""
    class Meta:
        model = ResourceCollection
        fields = [
            'name', 'slug', 'description', 'is_public',
            'is_featured', 'cover_image'
        ]
    
    def create(self, validated_data):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            validated_data['created_by'] = request.user
        
        return super().create(validated_data)


class AddToCollectionSerializer(serializers.Serializer):
    """Serializer for adding resources to collection."""
    resource_ids = serializers.ListField(
        child=serializers.UUIDField(),
        min_length=1
    )
    notes = serializers.CharField(required=False, allow_blank=True)


# ==================== INTERACTION SERIALIZERS ====================

class ResourceViewSerializer(serializers.ModelSerializer):
    """Serializer for resource views."""
    resource_title = serializers.CharField(source='resource.title', read_only=True)
    user_name = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = ResourceView
        fields = [
            'id', 'resource', 'resource_title', 'user', 'user_name',
            'ip_address', 'duration_seconds', 'viewed_at'
        ]
        read_only_fields = fields


class ResourceDownloadSerializer(serializers.ModelSerializer):
    """Serializer for resource downloads."""
    resource_title = serializers.CharField(source='resource.title', read_only=True)
    user_name = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = ResourceDownload
        fields = [
            'id', 'resource', 'resource_title', 'user', 'user_name',
            'ip_address', 'downloaded_at'
        ]
        read_only_fields = fields


class ResourceRatingSerializer(serializers.ModelSerializer):
    """Serializer for resource ratings."""
    user = UserMinimalSerializer(read_only=True)
    
    class Meta:
        model = ResourceRating
        fields = [
            'id', 'resource', 'user', 'rating', 'review',
            'is_verified_download', 'helpful_count',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'is_verified_download', 'helpful_count', 'created_at', 'updated_at'
        ]


class SubmitRatingSerializer(serializers.Serializer):
    """Serializer for submitting a rating."""
    resource_id = serializers.UUIDField()
    rating = serializers.IntegerField(min_value=1, max_value=5)
    review = serializers.CharField(required=False, allow_blank=True)


class ResourceFavoriteSerializer(serializers.ModelSerializer):
    """Serializer for favorites."""
    resource = ResourceListSerializer(read_only=True)
    
    class Meta:
        model = ResourceFavorite
        fields = [
            'id', 'resource', 'folder', 'notes', 'created_at'
        ]
        read_only_fields = ['created_at']


class AddToFavoritesSerializer(serializers.Serializer):
    """Serializer for adding to favorites."""
    resource_id = serializers.UUIDField()
    folder = serializers.CharField(required=False, default='default')
    notes = serializers.CharField(required=False, allow_blank=True)


# resources/serializers.py - PART 2
"""
Comments, Analytics, Reports & Statistics Serializers
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.utils import timezone

from resources.models import (
    Resource, ResourceComment, CommentLike,
    ResourceShare, ResourceAnalytics, ResourceReport
)

User = get_user_model()


# ==================== COMMENT SERIALIZERS ====================

class ResourceCommentSerializer(serializers.ModelSerializer):
    """Serializer for resource comments."""
    user = serializers.SerializerMethodField()
    replies = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()
    can_edit = serializers.SerializerMethodField()
    
    class Meta:
        model = ResourceComment
        fields = [
            'id', 'resource', 'user', 'parent', 'content',
            'is_edited', 'is_deleted', 'like_count', 'reply_count',
            'replies', 'is_liked', 'can_edit',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'is_edited', 'is_deleted', 'like_count', 'reply_count',
            'created_at', 'updated_at'
        ]
    
    def get_user(self, obj):
        from resources.serializers import UserMinimalSerializer
        return UserMinimalSerializer(obj.user).data
    
    def get_replies(self, obj):
        # Only get direct replies, not nested
        if obj.parent is None:
            replies = obj.replies.filter(is_deleted=False)[:5]
            return ResourceCommentMinimalSerializer(
                replies,
                many=True,
                context=self.context
            ).data
        return []
    
    def get_is_liked(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        return obj.likes.filter(user=request.user).exists()
    
    def get_can_edit(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        return obj.user == request.user or request.user.is_staff


class ResourceCommentMinimalSerializer(serializers.ModelSerializer):
    """Minimal comment serializer for nested replies."""
    user = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()
    
    class Meta:
        model = ResourceComment
        fields = [
            'id', 'user', 'content', 'is_edited', 'like_count',
            'is_liked', 'created_at'
        ]
        read_only_fields = fields
    
    def get_user(self, obj):
        from resources.serializers import UserMinimalSerializer
        return UserMinimalSerializer(obj.user).data
    
    def get_is_liked(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        return obj.likes.filter(user=request.user).exists()


class CreateCommentSerializer(serializers.Serializer):
    """Serializer for creating comments."""
    resource_id = serializers.UUIDField()
    parent_id = serializers.UUIDField(required=False, allow_null=True)
    content = serializers.CharField(min_length=1, max_length=2000)


class UpdateCommentSerializer(serializers.Serializer):
    """Serializer for updating comments."""
    content = serializers.CharField(min_length=1, max_length=2000)


# ==================== SHARE SERIALIZERS ====================

class ResourceShareSerializer(serializers.ModelSerializer):
    """Serializer for resource shares."""
    resource_title = serializers.CharField(source='resource.title', read_only=True)
    user_name = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = ResourceShare
        fields = [
            'id', 'resource', 'resource_title', 'user', 'user_name',
            'platform', 'shared_at'
        ]
        read_only_fields = ['shared_at']


class ShareResourceSerializer(serializers.Serializer):
    """Serializer for sharing a resource."""
    resource_id = serializers.UUIDField()
    platform = serializers.ChoiceField(
        choices=ResourceShare.PLATFORM_CHOICES
    )


# ==================== ANALYTICS SERIALIZERS ====================

class ResourceAnalyticsSerializer(serializers.ModelSerializer):
    """Serializer for resource analytics."""
    resource_title = serializers.CharField(source='resource.title', read_only=True)
    
    class Meta:
        model = ResourceAnalytics
        fields = [
            'id', 'resource', 'resource_title', 'total_views', 'unique_viewers',
            'avg_view_duration', 'total_downloads', 'unique_downloaders',
            'total_favorites', 'total_shares', 'total_comments',
            'avg_rating', 'total_ratings', 'rating_distribution',
            'traffic_sources', 'views_last_7_days', 'views_last_30_days',
            'downloads_last_7_days', 'downloads_last_30_days',
            'last_calculated'
        ]
        read_only_fields = fields


class ResourcePerformanceSerializer(serializers.Serializer):
    """Serializer for resource performance metrics."""
    resource_id = serializers.UUIDField()
    resource_title = serializers.CharField()
    resource_type = serializers.CharField()
    total_views = serializers.IntegerField()
    total_downloads = serializers.IntegerField()
    avg_rating = serializers.FloatField()
    engagement_score = serializers.FloatField()


class CategoryPerformanceSerializer(serializers.Serializer):
    """Serializer for category performance."""
    category_id = serializers.UUIDField()
    category_name = serializers.CharField()
    total_resources = serializers.IntegerField()
    total_views = serializers.IntegerField()
    total_downloads = serializers.IntegerField()
    avg_rating = serializers.FloatField()


class UserActivitySerializer(serializers.Serializer):
    """Serializer for user activity."""
    user_id = serializers.UUIDField()
    user_name = serializers.CharField()
    total_views = serializers.IntegerField()
    total_downloads = serializers.IntegerField()
    total_favorites = serializers.IntegerField()
    total_comments = serializers.IntegerField()


# ==================== REPORT SERIALIZERS ====================

class ResourceReportSerializer(serializers.ModelSerializer):
    """Serializer for resource reports."""
    reported_by = serializers.SerializerMethodField()
    reviewed_by = serializers.SerializerMethodField()
    resource_title = serializers.CharField(source='resource.title', read_only=True)
    
    class Meta:
        model = ResourceReport
        fields = [
            'id', 'resource', 'resource_title', 'reported_by',
            'reason', 'description', 'status', 'reviewed_by',
            'resolution_notes', 'created_at', 'resolved_at'
        ]
        read_only_fields = [
            'status', 'reviewed_by', 'resolution_notes',
            'created_at', 'resolved_at'
        ]
    
    def get_reported_by(self, obj):
        from resources.serializers import UserMinimalSerializer
        return UserMinimalSerializer(obj.reported_by).data
    
    def get_reviewed_by(self, obj):
        if obj.reviewed_by:
            from resources.serializers import UserMinimalSerializer
            return UserMinimalSerializer(obj.reviewed_by).data
        return None


class SubmitReportSerializer(serializers.Serializer):
    """Serializer for submitting a report."""
    resource_id = serializers.UUIDField()
    reason = serializers.ChoiceField(choices=ResourceReport.REASON_CHOICES)
    description = serializers.CharField(min_length=10, max_length=1000)


class ResolveReportSerializer(serializers.Serializer):
    """Serializer for resolving a report."""
    status = serializers.ChoiceField(
        choices=['resolved', 'dismissed']
    )
    resolution_notes = serializers.CharField(required=False, allow_blank=True)


# ==================== STATISTICS SERIALIZERS ====================

class ResourceStatisticsSerializer(serializers.Serializer):
    """Overall resource statistics."""
    total_resources = serializers.IntegerField()
    published_resources = serializers.IntegerField()
    total_downloads = serializers.IntegerField()
    total_views = serializers.IntegerField()
    total_favorites = serializers.IntegerField()
    avg_rating = serializers.FloatField()
    by_type = serializers.DictField()
    by_category = serializers.ListField()
    top_resources = serializers.ListField()
    recent_uploads = serializers.ListField()


class DashboardStatsSerializer(serializers.Serializer):
    """Dashboard statistics for admins."""
    total_resources_uploaded = serializers.IntegerField()
    total_views_today = serializers.IntegerField()
    total_downloads_today = serializers.IntegerField()
    pending_reports = serializers.IntegerField()
    recent_comments = serializers.ListField()
    popular_resources = serializers.ListField()


class UserStatsSerializer(serializers.Serializer):
    """User statistics."""
    total_uploads = serializers.IntegerField()
    total_views_received = serializers.IntegerField()
    total_downloads_received = serializers.IntegerField()
    avg_rating_received = serializers.FloatField()
    total_favorites_given = serializers.IntegerField()
    total_downloads_made = serializers.IntegerField()
    favorite_categories = serializers.ListField()


# ==================== TRENDING SERIALIZERS ====================

class TrendingResourceSerializer(serializers.Serializer):
    """Serializer for trending resources."""
    resource_id = serializers.UUIDField()
    title = serializers.CharField()
    resource_type = serializers.CharField()
    thumbnail = serializers.CharField()
    views_last_7_days = serializers.IntegerField()
    downloads_last_7_days = serializers.IntegerField()
    avg_rating = serializers.FloatField()
    trending_score = serializers.FloatField()


# ==================== SEARCH SERIALIZERS ====================

class AdvancedSearchSerializer(serializers.Serializer):
    """Serializer for advanced search."""
    query = serializers.CharField(required=False, allow_blank=True)
    resource_types = serializers.ListField(
        child=serializers.CharField(),
        required=False
    )
    category_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False
    )
    tag_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False
    )
    difficulty_levels = serializers.ListField(
        child=serializers.CharField(),
        required=False
    )
    access_levels = serializers.ListField(
        child=serializers.CharField(),
        required=False
    )
    min_rating = serializers.FloatField(required=False, min_value=0, max_value=5)
    sort_by = serializers.ChoiceField(
        choices=[
            'newest', 'oldest', 'most_viewed', 'most_downloaded',
            'highest_rated', 'most_favorited', 'title_asc', 'title_desc'
        ],
        default='newest'
    )
    page = serializers.IntegerField(default=1, min_value=1)
    page_size = serializers.IntegerField(default=20, min_value=1, max_value=100)


# ==================== BULK OPERATIONS SERIALIZERS ====================

class BulkUpdateResourcesSerializer(serializers.Serializer):
    """Serializer for bulk updating resources."""
    resource_ids = serializers.ListField(
        child=serializers.UUIDField(),
        min_length=1
    )
    operation = serializers.ChoiceField(
        choices=['publish', 'archive', 'delete', 'change_category', 'add_tag']
    )
    category_id = serializers.UUIDField(required=False)
    tag_id = serializers.UUIDField(required=False)


class BulkDownloadSerializer(serializers.Serializer):
    """Serializer for bulk download."""
    resource_ids = serializers.ListField(
        child=serializers.UUIDField(),
        min_length=1,
        max_length=50  # Limit to 50 resources
    )


# ==================== EXPORT SERIALIZERS ====================

class ExportResourcesSerializer(serializers.Serializer):
    """Serializer for exporting resources."""
    resource_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False
    )
    category_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False
    )
    format = serializers.ChoiceField(
        choices=['csv', 'json', 'xlsx'],
        default='csv'
    )
    include_analytics = serializers.BooleanField(default=False)


# ==================== UPLOAD SERIALIZERS ====================

class UploadResourceSerializer(serializers.Serializer):
    """Serializer for file upload."""
    file = serializers.FileField()
    title = serializers.CharField(max_length=300)
    description = serializers.CharField()
    category_id = serializers.UUIDField(required=False)
    resource_type = serializers.ChoiceField(
        choices=Resource.TYPE_CHOICES
    )
    access_level = serializers.ChoiceField(
        choices=Resource.ACCESS_LEVEL_CHOICES,
        default='authenticated'
    )
    is_downloadable = serializers.BooleanField(default=True)
    tag_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False
    )


class BulkUploadSerializer(serializers.Serializer):
    """Serializer for bulk upload."""
    files = serializers.ListField(
        child=serializers.FileField(),
        min_length=1,
        max_length=10  # Limit to 10 files at once
    )
    category_id = serializers.UUIDField(required=False)
    access_level = serializers.ChoiceField(
        choices=Resource.ACCESS_LEVEL_CHOICES,
        default='authenticated'
    )
    is_downloadable = serializers.BooleanField(default=True)


# ==================== RECOMMENDATION SERIALIZERS ====================

class RecommendedResourceSerializer(serializers.Serializer):
    """Serializer for recommended resources."""
    resource_id = serializers.UUIDField()
    title = serializers.CharField()
    resource_type = serializers.CharField()
    thumbnail = serializers.CharField()
    avg_rating = serializers.FloatField()
    view_count = serializers.IntegerField()
    reason = serializers.CharField()  # Why recommended
    score = serializers.FloatField()  # Recommendation score


# ==================== UTILITY SERIALIZERS ====================

class ResourceQuickStatsSerializer(serializers.Serializer):
    """Quick stats for a resource."""
    view_count = serializers.IntegerField()
    download_count = serializers.IntegerField()
    favorite_count = serializers.IntegerField()
    avg_rating = serializers.FloatField()
    rating_count = serializers.IntegerField()
    comment_count = serializers.IntegerField()


class ResourceHistorySerializer(serializers.Serializer):
    """User's resource interaction history."""
    resource_id = serializers.UUIDField()
    resource_title = serializers.CharField()
    resource_type = serializers.CharField()
    last_viewed = serializers.DateTimeField()
    view_count = serializers.IntegerField()
    downloaded = serializers.BooleanField()
    favorited = serializers.BooleanField()
    rated = serializers.IntegerField(allow_null=True)


class PopularTagSerializer(serializers.Serializer):
    """Popular tags with usage count."""
    tag_id = serializers.UUIDField()
    tag_name = serializers.CharField()
    usage_count = serializers.IntegerField()
    resource_count = serializers.IntegerField()