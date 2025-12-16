# resources/api_views.py
"""
Resources Management API Views - Enterprise LMS
Complete REST API implementation
"""

from rest_framework import viewsets, views, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAdminUser
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend

from django.shortcuts import get_object_or_404
from django.db.models import Q, Count, Avg, Sum, F, Max
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.db import transaction
from django.core.cache import cache
from django.http import HttpResponse, FileResponse

from resources.models import (
    ResourceCategory, Resource, ResourceTag,
    ResourceCollection, CollectionItem,
    ResourceView, ResourceDownload, ResourceRating,
    ResourceFavorite, ResourceComment, CommentLike,
    ResourceShare, ResourceAnalytics, ResourceReport
)

from resources.serializers import (
    ResourceCategorySerializer, ResourceTagSerializer,
    ResourceListSerializer, ResourceDetailSerializer,
    ResourceCreateSerializer, ResourceUpdateSerializer,
    ResourceCollectionListSerializer, ResourceCollectionDetailSerializer,
    ResourceCollectionCreateSerializer, AddToCollectionSerializer,
    CollectionItemSerializer
)

import logging
import mimetypes
import os

logger = logging.getLogger(__name__)
User = get_user_model()


# ==================== PAGINATION ====================

class StandardPagination(PageNumberPagination):
    """Standard pagination."""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


# ==================== UTILITY FUNCTIONS ====================

def success_response(data=None, message="Success", status_code=status.HTTP_200_OK):
    """Standard success response."""
    response_data = {'success': True, 'message': message}
    if data is not None:
        response_data['data'] = data
    return Response(response_data, status=status_code)


def error_response(message="Error", errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    """Standard error response."""
    response_data = {'success': False, 'message': message}
    if errors:
        response_data['errors'] = errors
    return Response(response_data, status=status_code)


def check_resource_access(resource, user):
    """Check if user can access resource."""
    if resource.access_level == 'public':
        return True
    
    if not user or not user.is_authenticated:
        return False
    
    if resource.access_level == 'authenticated':
        return True
    elif resource.access_level == 'instructor' and user.is_staff:
        return True
    elif resource.access_level == 'private' and resource.author == user:
        return True
    
    # TODO: Check enrollment for 'enrolled' level
    # TODO: Check premium status for 'premium' level
    
    return False


# ==================== CATEGORIES ====================

class ResourceCategoryViewSet(viewsets.ModelViewSet):
    """
    ViewSet for resource categories.
    
    Provides CRUD operations for resource categories.
    """
    serializer_class = ResourceCategorySerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'description']
    ordering = ['order', 'name']
    
    def get_queryset(self):
        """Get active categories."""
        return ResourceCategory.objects.filter(is_active=True)
    
    def get_permissions(self):
        """Allow anyone to list/retrieve, but only admins to modify."""
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        return [IsAdminUser()]
    
    @action(detail=True, methods=['get'])
    def resources(self, request, pk=None):
        """
        GET /categories/<id>/resources/
        
        Get all resources in a category.
        """
        category = self.get_object()
        
        resources = Resource.objects.filter(
            category=category,
            status='published'
        ).select_related('author', 'category').prefetch_related('tags')
        
        # Apply filters
        resource_type = request.query_params.get('type')
        if resource_type:
            resources = resources.filter(resource_type=resource_type)
        
        # Pagination
        paginator = StandardPagination()
        page = paginator.paginate_queryset(resources, request)
        
        serializer = ResourceListSerializer(
            page,
            many=True,
            context={'request': request}
        )
        
        return paginator.get_paginated_response(serializer.data)


# ==================== TAGS ====================

class ResourceTagViewSet(viewsets.ModelViewSet):
    """
    ViewSet for resource tags.
    
    Manage tags for organizing resources.
    """
    queryset = ResourceTag.objects.all()
    serializer_class = ResourceTagSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name']
    ordering = ['name']
    
    def get_permissions(self):
        """Allow anyone to list/retrieve, but only admins to create/modify."""
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        return [IsAdminUser()]
    
    @action(detail=False, methods=['get'])
    def popular(self, request):
        """
        GET /tags/popular/
        
        Get most popular tags.
        """
        tags = ResourceTag.objects.filter(
            usage_count__gt=0
        ).order_by('-usage_count')[:20]
        
        serializer = self.get_serializer(tags, many=True)
        
        return success_response(serializer.data)


# ==================== RESOURCES CRUD ====================

class ResourceViewSet(viewsets.ModelViewSet):
    """
    ViewSet for resource management.
    
    Provides comprehensive resource CRUD with filtering and analytics.
    """
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['category', 'resource_type', 'access_level', 'difficulty_level']
    search_fields = ['title', 'description', 'meta_keywords']
    ordering_fields = ['created_at', 'title', 'view_count', 'download_count', 'avg_rating']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Get resources based on user role and access level."""
        user = self.request.user
        
        if user.is_staff:
            # Admins see all resources
            return Resource.objects.select_related(
                'category', 'author', 'uploaded_by'
            ).prefetch_related('tags')
        else:
            # Regular users see published resources they have access to
            queryset = Resource.objects.filter(status='published')
            
            # Filter by access level
            queryset = queryset.filter(
                Q(access_level='public') |
                Q(access_level='authenticated') |
                Q(author=user)
            )
            
            return queryset.select_related(
                'category', 'author'
            ).prefetch_related('tags')
    
    def get_serializer_class(self):
        """Return appropriate serializer."""
        if self.action == 'list':
            return ResourceListSerializer
        elif self.action == 'create':
            return ResourceCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return ResourceUpdateSerializer
        return ResourceDetailSerializer
    
    def get_permissions(self):
        """Set permissions based on action."""
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        return [IsAuthenticated()]
    
    def retrieve(self, request, *args, **kwargs):
        """Get resource detail and log view."""
        instance = self.get_object()
        
        # Check access
        if not check_resource_access(instance, request.user):
            return error_response(
                "You don't have access to this resource",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        # Log view
        ResourceView.objects.create(
            resource=instance,
            user=request.user if request.user.is_authenticated else None,
            ip_address=request.META.get('REMOTE_ADDR', ''),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            referrer=request.META.get('HTTP_REFERER', '')
        )
        
        # Update view count
        instance.view_count = F('view_count') + 1
        instance.save(update_fields=['view_count'])
        instance.refresh_from_db()
        
        serializer = self.get_serializer(instance)
        return success_response(serializer.data)
    
    def create(self, request, *args, **kwargs):
        """Create resource with validation."""
        serializer = self.get_serializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Resource creation failed",
                errors=serializer.errors
            )
        
        resource = serializer.save()
        
        detail_serializer = ResourceDetailSerializer(
            resource,
            context={'request': request}
        )
        
        return success_response(
            detail_serializer.data,
            "Resource created successfully",
            status_code=status.HTTP_201_CREATED
        )
    
    def update(self, request, *args, **kwargs):
        """Update resource."""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        
        # Check permission
        if instance.author != request.user and not request.user.is_staff:
            return error_response(
                "Permission denied",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        serializer = self.get_serializer(
            instance,
            data=request.data,
            partial=partial,
            context={'request': request}
        )
        
        if not serializer.is_valid():
            return error_response(
                "Resource update failed",
                errors=serializer.errors
            )
        
        resource = serializer.save()
        
        detail_serializer = ResourceDetailSerializer(
            resource,
            context={'request': request}
        )
        
        return success_response(
            detail_serializer.data,
            "Resource updated successfully"
        )
    
    def destroy(self, request, *args, **kwargs):
        """Delete resource."""
        instance = self.get_object()
        
        # Check permission
        if instance.author != request.user and not request.user.is_staff:
            return error_response(
                "Permission denied",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        instance.delete()
        
        return success_response(
            None,
            "Resource deleted successfully",
            status_code=status.HTTP_204_NO_CONTENT
        )
    
    @action(detail=True, methods=['post'])
    def publish(self, request, pk=None):
        """
        POST /resources/<id>/publish/
        
        Publish a resource.
        """
        resource = self.get_object()
        
        if resource.author != request.user and not request.user.is_staff:
            return error_response(
                "Permission denied",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        if resource.status == 'published':
            return error_response("Resource is already published")
        
        resource.status = 'published'
        resource.published_at = timezone.now()
        resource.save()
        
        serializer = ResourceDetailSerializer(resource, context={'request': request})
        
        return success_response(
            serializer.data,
            "Resource published successfully"
        )
    
    @action(detail=True, methods=['post'])
    def unpublish(self, request, pk=None):
        """
        POST /resources/<id>/unpublish/
        
        Unpublish a resource.
        """
        resource = self.get_object()
        
        if resource.author != request.user and not request.user.is_staff:
            return error_response(
                "Permission denied",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        resource.status = 'draft'
        resource.save()
        
        serializer = ResourceDetailSerializer(resource, context={'request': request})
        
        return success_response(
            serializer.data,
            "Resource unpublished successfully"
        )
    
    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        """
        GET /resources/<id>/download/
        
        Download a resource file.
        """
        resource = self.get_object()
        
        # Check access
        if not check_resource_access(resource, request.user):
            return error_response(
                "You don't have access to this resource",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        if not resource.is_downloadable:
            return error_response("This resource is not downloadable")
        
        if not resource.file:
            return error_response("No file available for download")
        
        # Log download
        if request.user.is_authenticated:
            ResourceDownload.objects.create(
                resource=resource,
                user=request.user,
                ip_address=request.META.get('REMOTE_ADDR', '')
            )
            
            # Update download count
            resource.download_count = F('download_count') + 1
            resource.save(update_fields=['download_count'])
        
        # Serve file
        file_path = resource.file.path
        
        if os.path.exists(file_path):
            # Determine content type
            content_type, _ = mimetypes.guess_type(file_path)
            
            response = FileResponse(
                open(file_path, 'rb'),
                content_type=content_type or 'application/octet-stream'
            )
            response['Content-Disposition'] = f'attachment; filename="{os.path.basename(file_path)}"'
            
            return response
        else:
            return error_response(
                "File not found",
                status_code=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=False, methods=['get'])
    def featured(self, request):
        """
        GET /resources/featured/
        
        Get featured resources.
        """
        resources = self.get_queryset().filter(
            is_featured=True,
            status='published'
        )[:10]
        
        serializer = ResourceListSerializer(
            resources,
            many=True,
            context={'request': request}
        )
        
        return success_response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def recent(self, request):
        """
        GET /resources/recent/
        
        Get recently uploaded resources.
        """
        resources = self.get_queryset().filter(
            status='published'
        ).order_by('-published_at')[:20]
        
        serializer = ResourceListSerializer(
            resources,
            many=True,
            context={'request': request}
        )
        
        return success_response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def popular(self, request):
        """
        GET /resources/popular/
        
        Get most popular resources by views.
        """
        resources = self.get_queryset().filter(
            status='published'
        ).order_by('-view_count')[:20]
        
        serializer = ResourceListSerializer(
            resources,
            many=True,
            context={'request': request}
        )
        
        return success_response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def trending(self, request):
        """
        GET /resources/trending/
        
        Get trending resources (high engagement in last 7 days).
        """
        # Get resources with analytics
        from datetime import timedelta
        week_ago = timezone.now() - timedelta(days=7)
        
        resources = self.get_queryset().filter(
            status='published',
            analytics__views_last_7_days__gt=0
        ).select_related('analytics').order_by(
            '-analytics__views_last_7_days'
        )[:20]
        
        serializer = ResourceListSerializer(
            resources,
            many=True,
            context={'request': request}
        )
        
        return success_response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def stats(self, request, pk=None):
        """
        GET /resources/<id>/stats/
        
        Get resource statistics.
        """
        resource = self.get_object()
        
        try:
            analytics = resource.analytics
            
            stats = {
                'views': {
                    'total': analytics.total_views,
                    'unique': analytics.unique_viewers,
                    'last_7_days': analytics.views_last_7_days,
                    'last_30_days': analytics.views_last_30_days,
                    'avg_duration': analytics.avg_view_duration
                },
                'downloads': {
                    'total': analytics.total_downloads,
                    'unique': analytics.unique_downloaders,
                    'last_7_days': analytics.downloads_last_7_days,
                    'last_30_days': analytics.downloads_last_30_days
                },
                'engagement': {
                    'favorites': analytics.total_favorites,
                    'shares': analytics.total_shares,
                    'comments': analytics.total_comments
                },
                'rating': {
                    'average': float(analytics.avg_rating),
                    'count': analytics.total_ratings,
                    'distribution': analytics.rating_distribution
                },
                'traffic_sources': analytics.traffic_sources
            }
            
        except ResourceAnalytics.DoesNotExist:
            stats = {
                'views': {'total': 0, 'unique': 0, 'last_7_days': 0, 'last_30_days': 0},
                'downloads': {'total': 0, 'unique': 0, 'last_7_days': 0, 'last_30_days': 0},
                'engagement': {'favorites': 0, 'shares': 0, 'comments': 0},
                'rating': {'average': 0, 'count': 0, 'distribution': {}},
                'traffic_sources': {}
            }
        
        return success_response(stats)


# ==================== COLLECTIONS ====================

class ResourceCollectionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for resource collections.
    
    Manage curated collections of resources.
    """
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'description']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Get collections based on user role."""
        user = self.request.user
        
        if user.is_staff:
            return ResourceCollection.objects.select_related(
                'created_by'
            ).prefetch_related('items__resource')
        else:
            return ResourceCollection.objects.filter(
                Q(is_public=True) | Q(created_by=user)
            ).select_related('created_by').prefetch_related('items__resource')
    
    def get_serializer_class(self):
        """Return appropriate serializer."""
        if self.action == 'list':
            return ResourceCollectionListSerializer
        elif self.action == 'create':
            return ResourceCollectionCreateSerializer
        return ResourceCollectionDetailSerializer
    
    def perform_create(self, serializer):
        """Set creator on create."""
        serializer.save(created_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def add_resources(self, request, pk=None):
        """
        POST /collections/<id>/add-resources/
        
        Add resources to collection.
        """
        collection = self.get_object()
        
        if collection.created_by != request.user and not request.user.is_staff:
            return error_response(
                "Permission denied",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        serializer = AddToCollectionSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Invalid data",
                errors=serializer.errors
            )
        
        resource_ids = serializer.validated_data['resource_ids']
        notes = serializer.validated_data.get('notes', '')
        
        added = 0
        for resource_id in resource_ids:
            try:
                resource = Resource.objects.get(id=resource_id, status='published')
                
                # Check if already in collection
                if not CollectionItem.objects.filter(
                    collection=collection,
                    resource=resource
                ).exists():
                    CollectionItem.objects.create(
                        collection=collection,
                        resource=resource,
                        order=collection.items.count(),
                        notes=notes,
                        added_by=request.user
                    )
                    added += 1
            except Resource.DoesNotExist:
                continue
        
        # Update collection count
        collection.resource_count = collection.items.count()
        collection.save()
        
        return success_response(
            {'added': added},
            f"{added} resources added to collection"
        )
    
    @action(detail=True, methods=['delete'], url_path='resources/(?P<resource_id>[^/.]+)')
    def remove_resource(self, request, pk=None, resource_id=None):
        """
        DELETE /collections/<id>/resources/<resource_id>/
        
        Remove resource from collection.
        """
        collection = self.get_object()
        
        if collection.created_by != request.user and not request.user.is_staff:
            return error_response(
                "Permission denied",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        try:
            item = CollectionItem.objects.get(
                collection=collection,
                resource_id=resource_id
            )
            item.delete()
            
            # Update collection count
            collection.resource_count = collection.items.count()
            collection.save()
            
            return success_response(
                None,
                "Resource removed from collection"
            )
            
        except CollectionItem.DoesNotExist:
            return error_response(
                "Resource not in collection",
                status_code=status.HTTP_404_NOT_FOUND
            )
        

# resources/api_views.py - PART 2
"""
Ratings, Favorites, Comments & Interactions
"""

from rest_framework import viewsets, views, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny

from django.shortcuts import get_object_or_404
from django.db.models import Q, Count, Avg
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.db import transaction

from resources.models import (
    Resource, ResourceRating, ResourceFavorite,
    ResourceComment, CommentLike, ResourceShare,
    ResourceAnalytics
)

from resources.serializers import (
    ResourceRatingSerializer, SubmitRatingSerializer,
    ResourceFavoriteSerializer, AddToFavoritesSerializer,
    ResourceCommentSerializer, CreateCommentSerializer,
    UpdateCommentSerializer, ShareResourceSerializer,
    ResourceShareSerializer
)

import logging

logger = logging.getLogger(__name__)
User = get_user_model()


def success_response(data=None, message="Success", status_code=status.HTTP_200_OK):
    response_data = {'success': True, 'message': message}
    if data is not None:
        response_data['data'] = data
    return Response(response_data, status=status_code)


def error_response(message="Error", errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    response_data = {'success': False, 'message': message}
    if errors:
        response_data['errors'] = errors
    return Response(response_data, status=status_code)


# ==================== RATINGS ====================

class ResourceRatingViewSet(viewsets.ModelViewSet):
    """
    ViewSet for resource ratings.
    
    Manage ratings and reviews for resources.
    """
    serializer_class = ResourceRatingSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Get ratings - filtered by resource if specified."""
        resource_id = self.request.query_params.get('resource_id')
        
        if resource_id:
            return ResourceRating.objects.filter(
                resource_id=resource_id
            ).select_related('user', 'resource')
        
        return ResourceRating.objects.select_related('user', 'resource')
    
    @action(detail=False, methods=['post'])
    def submit(self, request):
        """
        POST /ratings/submit/
        
        Submit a rating for a resource.
        """
        serializer = SubmitRatingSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Rating submission failed",
                errors=serializer.errors
            )
        
        resource_id = serializer.validated_data['resource_id']
        rating_value = serializer.validated_data['rating']
        review_text = serializer.validated_data.get('review', '')
        
        try:
            resource = Resource.objects.get(id=resource_id, status='published')
        except Resource.DoesNotExist:
            return error_response("Resource not found")
        
        # Check if user has downloaded the resource
        is_verified = ResourceDownload.objects.filter(
            resource=resource,
            user=request.user
        ).exists()
        
        # Update or create rating
        rating, created = ResourceRating.objects.update_or_create(
            resource=resource,
            user=request.user,
            defaults={
                'rating': rating_value,
                'review': review_text,
                'is_verified_download': is_verified
            }
        )
        
        # Update resource rating
        resource.update_rating()
        
        response_serializer = ResourceRatingSerializer(rating)
        
        message = "Rating submitted successfully" if created else "Rating updated successfully"
        
        return success_response(
            response_serializer.data,
            message,
            status_code=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )
    
    @action(detail=True, methods=['post'])
    def mark_helpful(self, request, pk=None):
        """
        POST /ratings/<id>/mark-helpful/
        
        Mark rating as helpful.
        """
        rating = self.get_object()
        
        # Prevent self-marking
        if rating.user == request.user:
            return error_response("You cannot mark your own rating as helpful")
        
        # Simple increment (could track who marked it helpful)
        rating.helpful_count += 1
        rating.save()
        
        serializer = self.get_serializer(rating)
        
        return success_response(
            serializer.data,
            "Marked as helpful"
        )


# ==================== FAVORITES ====================

class ResourceFavoriteViewSet(viewsets.ModelViewSet):
    """
    ViewSet for user favorites/bookmarks.
    
    Manage user's favorite resources.
    """
    serializer_class = ResourceFavoriteSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Get favorites for current user."""
        return ResourceFavorite.objects.filter(
            user=self.request.user
        ).select_related('resource')
    
    @action(detail=False, methods=['post'])
    def add(self, request):
        """
        POST /favorites/add/
        
        Add resource to favorites.
        """
        serializer = AddToFavoritesSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Invalid data",
                errors=serializer.errors
            )
        
        resource_id = serializer.validated_data['resource_id']
        folder = serializer.validated_data.get('folder', 'default')
        notes = serializer.validated_data.get('notes', '')
        
        try:
            resource = Resource.objects.get(id=resource_id, status='published')
        except Resource.DoesNotExist:
            return error_response("Resource not found")
        
        # Create or update favorite
        favorite, created = ResourceFavorite.objects.update_or_create(
            resource=resource,
            user=request.user,
            defaults={
                'folder': folder,
                'notes': notes
            }
        )
        
        if created:
            # Update resource favorite count
            resource.favorite_count += 1
            resource.save()
        
        response_serializer = ResourceFavoriteSerializer(favorite)
        
        message = "Added to favorites" if created else "Favorite updated"
        
        return success_response(
            response_serializer.data,
            message,
            status_code=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )
    
    @action(detail=False, methods=['delete'], url_path='remove/(?P<resource_id>[^/.]+)')
    def remove(self, request, resource_id=None):
        """
        DELETE /favorites/remove/<resource_id>/
        
        Remove resource from favorites.
        """
        try:
            favorite = ResourceFavorite.objects.get(
                resource_id=resource_id,
                user=request.user
            )
            
            resource = favorite.resource
            favorite.delete()
            
            # Update resource favorite count
            if resource.favorite_count > 0:
                resource.favorite_count -= 1
                resource.save()
            
            return success_response(
                None,
                "Removed from favorites"
            )
            
        except ResourceFavorite.DoesNotExist:
            return error_response(
                "Favorite not found",
                status_code=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=False, methods=['get'])
    def folders(self, request):
        """
        GET /favorites/folders/
        
        Get all folders with favorite counts.
        """
        folders = ResourceFavorite.objects.filter(
            user=request.user
        ).values('folder').annotate(
            count=Count('id')
        ).order_by('folder')
        
        return success_response({
            'folders': [
                {'name': f['folder'], 'count': f['count']}
                for f in folders
            ]
        })


# ==================== COMMENTS ====================

class ResourceCommentViewSet(viewsets.ModelViewSet):
    """
    ViewSet for resource comments.
    
    Manage comments and discussions on resources.
    """
    serializer_class = ResourceCommentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Get comments - filtered by resource if specified."""
        resource_id = self.request.query_params.get('resource_id')
        
        queryset = ResourceComment.objects.filter(
            is_deleted=False
        ).select_related('user', 'resource')
        
        if resource_id:
            queryset = queryset.filter(resource_id=resource_id)
        
        # Only get top-level comments (replies are fetched via serializer)
        queryset = queryset.filter(parent__isnull=True)
        
        return queryset.order_by('-created_at')
    
    @action(detail=False, methods=['post'])
    def create_comment(self, request):
        """
        POST /comments/create-comment/
        
        Create a comment or reply.
        """
        serializer = CreateCommentSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Comment creation failed",
                errors=serializer.errors
            )
        
        resource_id = serializer.validated_data['resource_id']
        parent_id = serializer.validated_data.get('parent_id')
        content = serializer.validated_data['content']
        
        try:
            resource = Resource.objects.get(id=resource_id, status='published')
        except Resource.DoesNotExist:
            return error_response("Resource not found")
        
        parent = None
        if parent_id:
            try:
                parent = ResourceComment.objects.get(id=parent_id)
                
                # Don't allow nested replies (only 1 level deep)
                if parent.parent is not None:
                    return error_response("Cannot reply to a reply")
                
            except ResourceComment.DoesNotExist:
                return error_response("Parent comment not found")
        
        # Create comment
        comment = ResourceComment.objects.create(
            resource=resource,
            user=request.user,
            parent=parent,
            content=content
        )
        
        # Update reply count if it's a reply
        if parent:
            parent.reply_count += 1
            parent.save()
        
        response_serializer = ResourceCommentSerializer(
            comment,
            context={'request': request}
        )
        
        return success_response(
            response_serializer.data,
            "Comment posted successfully",
            status_code=status.HTTP_201_CREATED
        )
    
    def update(self, request, *args, **kwargs):
        """Update comment."""
        comment = self.get_object()
        
        # Check permission
        if comment.user != request.user and not request.user.is_staff:
            return error_response(
                "Permission denied",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        serializer = UpdateCommentSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Update failed",
                errors=serializer.errors
            )
        
        comment.content = serializer.validated_data['content']
        comment.is_edited = True
        comment.save()
        
        response_serializer = ResourceCommentSerializer(
            comment,
            context={'request': request}
        )
        
        return success_response(
            response_serializer.data,
            "Comment updated successfully"
        )
    
    def destroy(self, request, *args, **kwargs):
        """Soft delete comment."""
        comment = self.get_object()
        
        # Check permission
        if comment.user != request.user and not request.user.is_staff:
            return error_response(
                "Permission denied",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        # Soft delete
        comment.is_deleted = True
        comment.content = "[deleted]"
        comment.save()
        
        return success_response(
            None,
            "Comment deleted successfully",
            status_code=status.HTTP_204_NO_CONTENT
        )
    
    @action(detail=True, methods=['post'])
    def like(self, request, pk=None):
        """
        POST /comments/<id>/like/
        
        Like/unlike a comment.
        """
        comment = self.get_object()
        
        # Check if already liked
        like, created = CommentLike.objects.get_or_create(
            comment=comment,
            user=request.user
        )
        
        if created:
            # Liked
            comment.like_count += 1
            comment.save()
            action_taken = 'liked'
        else:
            # Unlike
            like.delete()
            if comment.like_count > 0:
                comment.like_count -= 1
                comment.save()
            action_taken = 'unliked'
        
        return success_response({
            'action': action_taken,
            'like_count': comment.like_count
        })


# ==================== SHARING ====================

class ResourceShareAPIView(views.APIView):
    """
    API view for sharing resources.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """
        POST /api/v1/resources/share/
        
        Share a resource on a platform.
        """
        serializer = ShareResourceSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Share failed",
                errors=serializer.errors
            )
        
        resource_id = serializer.validated_data['resource_id']
        platform = serializer.validated_data['platform']
        
        try:
            resource = Resource.objects.get(id=resource_id, status='published')
        except Resource.DoesNotExist:
            return error_response("Resource not found")
        
        # Log share
        share = ResourceShare.objects.create(
            resource=resource,
            user=request.user,
            platform=platform
        )
        
        response_serializer = ResourceShareSerializer(share)
        
        return success_response(
            response_serializer.data,
            "Resource shared successfully",
            status_code=status.HTTP_201_CREATED
        )


# ==================== USER HISTORY ====================

class UserResourceHistoryAPIView(views.APIView):
    """
    API view for user's resource interaction history.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """
        GET /api/v1/resources/my-history/
        
        Get user's resource viewing/interaction history.
        """
        user = request.user
        
        # Get recent views
        recent_views = ResourceView.objects.filter(
            user=user
        ).select_related('resource').order_by('-viewed_at')[:50]
        
        # Build history
        history = []
        seen_resources = set()
        
        for view in recent_views:
            resource = view.resource
            
            if resource.id in seen_resources:
                continue
            
            seen_resources.add(resource.id)
            
            # Check if downloaded
            downloaded = ResourceDownload.objects.filter(
                resource=resource,
                user=user
            ).exists()
            
            # Check if favorited
            favorited = ResourceFavorite.objects.filter(
                resource=resource,
                user=user
            ).exists()
            
            # Check rating
            rated = None
            try:
                rating = ResourceRating.objects.get(resource=resource, user=user)
                rated = rating.rating
            except ResourceRating.DoesNotExist:
                pass
            
            # Count views
            view_count = ResourceView.objects.filter(
                resource=resource,
                user=user
            ).count()
            
            history.append({
                'resource_id': str(resource.id),
                'resource_title': resource.title,
                'resource_type': resource.resource_type,
                'last_viewed': view.viewed_at,
                'view_count': view_count,
                'downloaded': downloaded,
                'favorited': favorited,
                'rated': rated
            })
        
        from resources.serializers import ResourceHistorySerializer
        serializer = ResourceHistorySerializer(history, many=True)
        
        return success_response({
            'history': serializer.data,
            'total': len(history)
        })


# ==================== RECOMMENDATIONS ====================

class ResourceRecommendationsAPIView(views.APIView):
    """
    API view for personalized resource recommendations.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """
        GET /api/v1/resources/recommendations/
        
        Get personalized resource recommendations.
        """
        user = request.user
        
        # Get user's recent views
        recent_views = ResourceView.objects.filter(
            user=user
        ).values_list('resource__category', flat=True)[:10]
        
        # Get user's favorites
        favorite_categories = ResourceFavorite.objects.filter(
            user=user
        ).values_list('resource__category', flat=True)
        
        # Combine categories
        interested_categories = list(set(list(recent_views) + list(favorite_categories)))
        
        # Get resources from same categories user hasn't viewed
        viewed_ids = ResourceView.objects.filter(
            user=user
        ).values_list('resource_id', flat=True)
        
        recommendations = Resource.objects.filter(
            status='published',
            category__in=interested_categories
        ).exclude(
            id__in=viewed_ids
        ).order_by('-avg_rating', '-view_count')[:10]
        
        # Build recommendation data
        results = []
        for resource in recommendations:
            results.append({
                'resource_id': str(resource.id),
                'title': resource.title,
                'resource_type': resource.resource_type,
                'thumbnail': resource.thumbnail.url if resource.thumbnail else None,
                'avg_rating': float(resource.avg_rating),
                'view_count': resource.view_count,
                'reason': 'Based on your interests',
                'score': float(resource.avg_rating) * 0.7 + (resource.view_count / 1000) * 0.3
            })
        
        from resources.serializers import RecommendedResourceSerializer
        serializer = RecommendedResourceSerializer(results, many=True)
        
        return success_response({
            'recommendations': serializer.data,
            'total': len(results)
        })
    

# resources/api_views.py - PART 3
"""
Analytics, Reports, Search, Upload & Admin Operations
"""

from rest_framework import viewsets, views, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny
from rest_framework.parsers import MultiPartParser, FormParser

from django.shortcuts import get_object_or_404
from django.db.models import Q, Count, Avg, Sum
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.http import HttpResponse

from resources.models import (
    Resource, ResourceCategory, ResourceTag,
    ResourceAnalytics, ResourceReport, ResourceView,
    ResourceDownload, ResourceRating
)

from resources.serializers import (
    ResourceAnalyticsSerializer, ResourceReportSerializer,
    SubmitReportSerializer, ResolveReportSerializer,
    ResourceStatisticsSerializer, DashboardStatsSerializer,
    UserStatsSerializer, AdvancedSearchSerializer,
    BulkUpdateResourcesSerializer, ExportResourcesSerializer,
    UploadResourceSerializer, BulkUploadSerializer,
    ResourceListSerializer
)

import logging
import csv
import io
import json
from datetime import timedelta

logger = logging.getLogger(__name__)
User = get_user_model()


def success_response(data=None, message="Success", status_code=status.HTTP_200_OK):
    response_data = {'success': True, 'message': message}
    if data is not None:
        response_data['data'] = data
    return Response(response_data, status=status_code)


def error_response(message="Error", errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    response_data = {'success': False, 'message': message}
    if errors:
        response_data['errors'] = errors
    return Response(response_data, status=status_code)


# ==================== ANALYTICS ====================

class ResourceAnalyticsAPIView(views.APIView):
    """
    Comprehensive resource analytics.
    """
    permission_classes = [IsAdminUser]
    
    def get(self, request, resource_id):
        """
        GET /api/v1/resources/<resource_id>/analytics/
        
        Get detailed analytics for a resource.
        """
        try:
            resource = Resource.objects.get(id=resource_id)
        except Resource.DoesNotExist:
            return error_response("Resource not found", status_code=status.HTTP_404_NOT_FOUND)
        
        # Get or create analytics
        analytics, created = ResourceAnalytics.objects.get_or_create(resource=resource)
        
        # Recalculate if requested
        if request.query_params.get('refresh', '').lower() == 'true':
            self._recalculate_analytics(analytics)
        
        serializer = ResourceAnalyticsSerializer(analytics)
        
        return success_response(serializer.data)
    
    def _recalculate_analytics(self, analytics):
        """Recalculate resource analytics."""
        resource = analytics.resource
        
        # Views
        views = ResourceView.objects.filter(resource=resource)
        analytics.total_views = views.count()
        analytics.unique_viewers = views.values('user').distinct().count()
        analytics.avg_view_duration = views.aggregate(
            Avg('duration_seconds')
        )['duration_seconds__avg'] or 0
        
        # Downloads
        downloads = ResourceDownload.objects.filter(resource=resource)
        analytics.total_downloads = downloads.count()
        analytics.unique_downloaders = downloads.values('user').distinct().count()
        
        # Engagement
        analytics.total_favorites = resource.favorite_count
        analytics.total_shares = resource.shares.count()
        analytics.total_comments = resource.comments.filter(is_deleted=False).count()
        
        # Ratings
        ratings = resource.ratings.all()
        analytics.total_ratings = ratings.count()
        analytics.avg_rating = ratings.aggregate(Avg('rating'))['rating__avg'] or 0
        
        # Rating distribution
        distribution = {}
        for i in range(1, 6):
            distribution[i] = ratings.filter(rating=i).count()
        analytics.rating_distribution = distribution
        
        # Time-based
        week_ago = timezone.now() - timedelta(days=7)
        month_ago = timezone.now() - timedelta(days=30)
        
        analytics.views_last_7_days = views.filter(viewed_at__gte=week_ago).count()
        analytics.views_last_30_days = views.filter(viewed_at__gte=month_ago).count()
        analytics.downloads_last_7_days = downloads.filter(downloaded_at__gte=week_ago).count()
        analytics.downloads_last_30_days = downloads.filter(downloaded_at__gte=month_ago).count()
        
        analytics.save()


# ==================== REPORTS ====================

class ResourceReportViewSet(viewsets.ModelViewSet):
    """
    ViewSet for resource reports/moderation.
    
    Handle user reports of inappropriate content.
    """
    serializer_class = ResourceReportSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Get reports based on user role."""
        if self.request.user.is_staff:
            return ResourceReport.objects.select_related(
                'resource', 'reported_by', 'reviewed_by'
            ).all()
        else:
            return ResourceReport.objects.filter(
                reported_by=self.request.user
            ).select_related('resource')
    
    @action(detail=False, methods=['post'])
    def submit(self, request):
        """
        POST /reports/submit/
        
        Submit a report for a resource.
        """
        serializer = SubmitReportSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Report submission failed",
                errors=serializer.errors
            )
        
        resource_id = serializer.validated_data['resource_id']
        reason = serializer.validated_data['reason']
        description = serializer.validated_data['description']
        
        try:
            resource = Resource.objects.get(id=resource_id)
        except Resource.DoesNotExist:
            return error_response("Resource not found")
        
        # Check if user already reported this resource
        if ResourceReport.objects.filter(
            resource=resource,
            reported_by=request.user,
            status='pending'
        ).exists():
            return error_response("You have already reported this resource")
        
        # Create report
        report = ResourceReport.objects.create(
            resource=resource,
            reported_by=request.user,
            reason=reason,
            description=description,
            status='pending'
        )
        
        response_serializer = ResourceReportSerializer(report)
        
        return success_response(
            response_serializer.data,
            "Report submitted successfully",
            status_code=status.HTTP_201_CREATED
        )
    
    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def resolve(self, request, pk=None):
        """
        POST /reports/<id>/resolve/
        
        Resolve a report (admin only).
        """
        report = self.get_object()
        
        serializer = ResolveReportSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Resolution failed",
                errors=serializer.errors
            )
        
        report.status = serializer.validated_data['status']
        report.resolution_notes = serializer.validated_data.get('resolution_notes', '')
        report.reviewed_by = request.user
        report.resolved_at = timezone.now()
        report.save()
        
        response_serializer = ResourceReportSerializer(report)
        
        return success_response(
            response_serializer.data,
            "Report resolved successfully"
        )
    
    @action(detail=False, methods=['get'], permission_classes=[IsAdminUser])
    def pending(self, request):
        """
        GET /reports/pending/
        
        Get pending reports.
        """
        pending = self.get_queryset().filter(status='pending')
        
        serializer = self.get_serializer(pending, many=True)
        
        return success_response({
            'reports': serializer.data,
            'count': pending.count()
        })


# ==================== STATISTICS ====================

class ResourceStatisticsAPIView(views.APIView):
    """
    Overall resource statistics.
    """
    permission_classes = [IsAdminUser]
    
    def get(self, request):
        """
        GET /api/v1/resources/statistics/
        
        Get overall resource statistics.
        """
        # Check cache
        cache_key = 'resource_statistics'
        cached = cache.get(cache_key)
        
        if cached and not request.query_params.get('refresh'):
            return success_response(cached)
        
        # Calculate statistics
        total_resources = Resource.objects.count()
        published = Resource.objects.filter(status='published').count()
        
        total_downloads = ResourceDownload.objects.count()
        total_views = ResourceView.objects.count()
        total_favorites = ResourceFavorite.objects.count()
        
        avg_rating = Resource.objects.filter(
            status='published'
        ).aggregate(Avg('avg_rating'))['avg_rating__avg'] or 0
        
        # By type
        by_type = dict(Resource.objects.values('resource_type').annotate(
            count=Count('id')
        ).values_list('resource_type', 'count'))
        
        # By category
        by_category = list(Resource.objects.values(
            'category__name'
        ).annotate(
            count=Count('id')
        ).order_by('-count')[:10].values(
            'category__name', 'count'
        ))
        
        # Top resources
        top_resources = Resource.objects.filter(
            status='published'
        ).order_by('-view_count')[:10]
        
        top_list = [{
            'id': str(r.id),
            'title': r.title,
            'views': r.view_count,
            'downloads': r.download_count,
            'rating': float(r.avg_rating)
        } for r in top_resources]
        
        # Recent uploads
        recent = Resource.objects.filter(
            status='published'
        ).order_by('-published_at')[:10]
        
        recent_list = [{
            'id': str(r.id),
            'title': r.title,
            'type': r.resource_type,
            'published_at': r.published_at
        } for r in recent]
        
        stats = {
            'total_resources': total_resources,
            'published_resources': published,
            'total_downloads': total_downloads,
            'total_views': total_views,
            'total_favorites': total_favorites,
            'avg_rating': float(avg_rating),
            'by_type': by_type,
            'by_category': by_category,
            'top_resources': top_list,
            'recent_uploads': recent_list
        }
        
        serializer = ResourceStatisticsSerializer(stats)
        
        # Cache for 10 minutes
        cache.set(cache_key, serializer.data, 600)
        
        return success_response(serializer.data)


class DashboardStatsAPIView(views.APIView):
    """
    Dashboard statistics for admins.
    """
    permission_classes = [IsAdminUser]
    
    def get(self, request):
        """
        GET /api/v1/resources/dashboard-stats/
        
        Get dashboard statistics.
        """
        user = request.user
        
        # User's uploads
        user_resources = Resource.objects.filter(uploaded_by=user)
        total_uploads = user_resources.count()
        
        # Views/downloads today
        today_start = timezone.now().replace(hour=0, minute=0, second=0)
        
        views_today = ResourceView.objects.filter(
            viewed_at__gte=today_start
        ).count()
        
        downloads_today = ResourceDownload.objects.filter(
            downloaded_at__gte=today_start
        ).count()
        
        # Pending reports
        pending_reports = ResourceReport.objects.filter(
            status='pending'
        ).count()
        
        # Recent comments
        recent_comments = ResourceComment.objects.filter(
            is_deleted=False
        ).select_related('user', 'resource').order_by('-created_at')[:5]
        
        comments_data = [{
            'id': str(c.id),
            'user': c.user.username,
            'resource': c.resource.title,
            'content': c.content[:100],
            'created_at': c.created_at
        } for c in recent_comments]
        
        # Popular resources
        popular = Resource.objects.filter(
            status='published'
        ).order_by('-view_count')[:5]
        
        popular_data = [{
            'id': str(r.id),
            'title': r.title,
            'views': r.view_count,
            'downloads': r.download_count
        } for r in popular]
        
        stats = {
            'total_resources_uploaded': total_uploads,
            'total_views_today': views_today,
            'total_downloads_today': downloads_today,
            'pending_reports': pending_reports,
            'recent_comments': comments_data,
            'popular_resources': popular_data
        }
        
        serializer = DashboardStatsSerializer(stats)
        
        return success_response(serializer.data)


# ==================== ADVANCED SEARCH ====================

class AdvancedSearchAPIView(views.APIView):
    """
    Advanced resource search with multiple filters.
    """
    permission_classes = [AllowAny]
    
    def post(self, request):
        """
        POST /api/v1/resources/advanced-search/
        
        Advanced search with complex filters.
        """
        serializer = AdvancedSearchSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Invalid search parameters",
                errors=serializer.errors
            )
        
        # Build query
        resources = Resource.objects.filter(status='published')
        
        # Text search
        query = serializer.validated_data.get('query')
        if query:
            resources = resources.filter(
                Q(title__icontains=query) |
                Q(description__icontains=query) |
                Q(meta_keywords__icontains=query)
            )
        
        # Resource types
        resource_types = serializer.validated_data.get('resource_types', [])
        if resource_types:
            resources = resources.filter(resource_type__in=resource_types)
        
        # Categories
        category_ids = serializer.validated_data.get('category_ids', [])
        if category_ids:
            resources = resources.filter(category_id__in=category_ids)
        
        # Tags
        tag_ids = serializer.validated_data.get('tag_ids', [])
        if tag_ids:
            resources = resources.filter(tags__id__in=tag_ids).distinct()
        
        # Difficulty levels
        difficulty_levels = serializer.validated_data.get('difficulty_levels', [])
        if difficulty_levels:
            resources = resources.filter(difficulty_level__in=difficulty_levels)
        
        # Access levels
        access_levels = serializer.validated_data.get('access_levels', [])
        if access_levels:
            resources = resources.filter(access_level__in=access_levels)
        
        # Min rating
        min_rating = serializer.validated_data.get('min_rating')
        if min_rating:
            resources = resources.filter(avg_rating__gte=min_rating)
        
        # Sorting
        sort_by = serializer.validated_data['sort_by']
        sort_map = {
            'newest': '-published_at',
            'oldest': 'published_at',
            'most_viewed': '-view_count',
            'most_downloaded': '-download_count',
            'highest_rated': '-avg_rating',
            'most_favorited': '-favorite_count',
            'title_asc': 'title',
            'title_desc': '-title'
        }
        resources = resources.order_by(sort_map.get(sort_by, '-published_at'))
        
        # Pagination
        page = serializer.validated_data['page']
        page_size = serializer.validated_data['page_size']
        
        start = (page - 1) * page_size
        end = start + page_size
        
        total_count = resources.count()
        results = resources[start:end]
        
        from resources.serializers import ResourceListSerializer
        results_serializer = ResourceListSerializer(
            results,
            many=True,
            context={'request': request}
        )
        
        return success_response({
            'resources': results_serializer.data,
            'total': total_count,
            'page': page,
            'page_size': page_size,
            'total_pages': (total_count + page_size - 1) // page_size
        })


# ==================== BULK OPERATIONS ====================

class BulkResourceOperationsAPIView(views.APIView):
    """
    Bulk operations on resources.
    """
    permission_classes = [IsAdminUser]
    
    def post(self, request):
        """
        POST /api/v1/resources/bulk-operations/
        
        Perform bulk operations.
        """
        serializer = BulkUpdateResourcesSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Bulk operation failed",
                errors=serializer.errors
            )
        
        resource_ids = serializer.validated_data['resource_ids']
        operation = serializer.validated_data['operation']
        
        resources = Resource.objects.filter(id__in=resource_ids)
        count = resources.count()
        
        if operation == 'publish':
            resources.update(status='published', published_at=timezone.now())
            return success_response(
                {'updated': count},
                f"{count} resources published"
            )
        
        elif operation == 'archive':
            resources.update(status='archived')
            return success_response(
                {'updated': count},
                f"{count} resources archived"
            )
        
        elif operation == 'delete':
            resources.delete()
            return success_response(
                {'deleted': count},
                f"{count} resources deleted"
            )
        
        elif operation == 'change_category':
            category_id = serializer.validated_data.get('category_id')
            if not category_id:
                return error_response("category_id is required")
            
            resources.update(category_id=category_id)
            return success_response(
                {'updated': count},
                f"{count} resources updated"
            )
        
        elif operation == 'add_tag':
            tag_id = serializer.validated_data.get('tag_id')
            if not tag_id:
                return error_response("tag_id is required")
            
            try:
                tag = ResourceTag.objects.get(id=tag_id)
            except ResourceTag.DoesNotExist:
                return error_response("Tag not found")
            
            for resource in resources:
                resource.tags.add(tag)
            
            return success_response(
                {'updated': count},
                f"Tag added to {count} resources"
            )
        
        else:
            return error_response(f"Unknown operation: {operation}")


# ==================== UPLOAD ====================

class UploadResourceAPIView(views.APIView):
    """
    File upload for resources.
    """
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    
    def post(self, request):
        """
        POST /api/v1/resources/upload/
        
        Upload a resource file.
        """
        serializer = UploadResourceSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Upload failed",
                errors=serializer.errors
            )
        
        # Create resource
        resource = Resource.objects.create(
            title=serializer.validated_data['title'],
            description=serializer.validated_data['description'],
            category_id=serializer.validated_data.get('category_id'),
            resource_type=serializer.validated_data['resource_type'],
            file=serializer.validated_data['file'],
            access_level=serializer.validated_data['access_level'],
            is_downloadable=serializer.validated_data['is_downloadable'],
            author=request.user,
            uploaded_by=request.user,
            status='draft'
        )
        
        # Set file metadata
        resource.file_size = resource.file.size
        resource.file_type = resource.file.file.content_type
        resource.save()
        
        # Add tags
        tag_ids = serializer.validated_data.get('tag_ids', [])
        if tag_ids:
            tags = ResourceTag.objects.filter(id__in=tag_ids)
            resource.tags.set(tags)
        
        # Create analytics
        ResourceAnalytics.objects.create(resource=resource)
        
        from resources.serializers import ResourceDetailSerializer
        response_serializer = ResourceDetailSerializer(
            resource,
            context={'request': request}
        )
        
        return success_response(
            response_serializer.data,
            "Resource uploaded successfully",
            status_code=status.HTTP_201_CREATED
        )


# ==================== EXPORT ====================

class ExportResourcesAPIView(views.APIView):
    """
    Export resources to file.
    """
    permission_classes = [IsAdminUser]
    
    def post(self, request):
        """
        POST /api/v1/resources/export/
        
        Export resources.
        """
        serializer = ExportResourcesSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Export failed",
                errors=serializer.errors
            )
        
        # Build query
        resources = Resource.objects.filter(status='published')
        
        resource_ids = serializer.validated_data.get('resource_ids', [])
        category_ids = serializer.validated_data.get('category_ids', [])
        
        if resource_ids:
            resources = resources.filter(id__in=resource_ids)
        elif category_ids:
            resources = resources.filter(category_id__in=category_ids)
        
        export_format = serializer.validated_data['format']
        include_analytics = serializer.validated_data['include_analytics']
        
        if export_format == 'csv':
            return self._export_csv(resources, include_analytics)
        elif export_format == 'json':
            return self._export_json(resources, include_analytics)
        else:
            return error_response("Format not supported")
    
    def _export_csv(self, resources, include_analytics):
        """Export to CSV."""
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Header
        header = [
            'ID', 'Title', 'Type', 'Category', 'Author',
            'Status', 'Views', 'Downloads', 'Favorites', 'Rating'
        ]
        
        if include_analytics:
            header.extend(['Views 7d', 'Downloads 7d', 'Avg Duration'])
        
        writer.writerow(header)
        
        # Data
        for resource in resources:
            row = [
                str(resource.id),
                resource.title,
                resource.get_resource_type_display(),
                resource.category.name if resource.category else '',
                resource.author.username if resource.author else '',
                resource.status,
                resource.view_count,
                resource.download_count,
                resource.favorite_count,
                float(resource.avg_rating)
            ]
            
            if include_analytics:
                try:
                    analytics = resource.analytics
                    row.extend([
                        analytics.views_last_7_days,
                        analytics.downloads_last_7_days,
                        analytics.avg_view_duration
                    ])
                except:
                    row.extend([0, 0, 0])
            
            writer.writerow(row)
        
        # Return CSV
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="resources_export.csv"'
        
        return response
    
    def _export_json(self, resources, include_analytics):
        """Export to JSON."""
        data = []
        
        for resource in resources:
            item = {
                'id': str(resource.id),
                'title': resource.title,
                'type': resource.resource_type,
                'category': resource.category.name if resource.category else None,
                'author': resource.author.username if resource.author else None,
                'views': resource.view_count,
                'downloads': resource.download_count,
                'rating': float(resource.avg_rating)
            }
            
            if include_analytics and hasattr(resource, 'analytics'):
                analytics = resource.analytics
                item['analytics'] = {
                    'views_7d': analytics.views_last_7_days,
                    'downloads_7d': analytics.downloads_last_7_days,
                    'avg_duration': analytics.avg_view_duration
                }
            
            data.append(item)
        
        # Return JSON
        response = HttpResponse(
            json.dumps(data, indent=2),
            content_type='application/json'
        )
        response['Content-Disposition'] = 'attachment; filename="resources_export.json"'
        
        return response


# ==================== HEALTH CHECK ====================

class HealthCheckAPIView(views.APIView):
    """
    System health check.
    """
    permission_classes = [AllowAny]
    
    def get(self, request):
        """
        GET /api/v1/resources/health/
        
        Check system health.
        """
        try:
            # Check database
            resource_count = Resource.objects.count()
            
            # Check cache
            cache.set('health_check', 'ok', 10)
            cache_ok = cache.get('health_check') == 'ok'
            
            health = {
                'status': 'healthy',
                'database': 'ok',
                'cache': 'ok' if cache_ok else 'degraded',
                'resource_count': resource_count,
                'timestamp': timezone.now().isoformat()
            }
            
            return success_response(health)
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return error_response(
                "System unhealthy",
                errors={'exception': str(e)},
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        
        