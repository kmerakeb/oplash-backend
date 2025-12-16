# learning/api_views.py


import os
import tempfile
import logging
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly, AllowAny
from django.shortcuts import get_object_or_404

from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.pagination import PageNumberPagination

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from rest_framework import generics, viewsets, status, filters, views
from rest_framework.decorators import action, api_view, permission_classes
from django_filters.rest_framework import DjangoFilterBackend
from datetime import timedelta
from django.core.cache import cache

from django.conf import settings
from django.db.models import Count, Q, Prefetch, Count, Avg,F, Sum
from django.utils import timezone
from django.http import FileResponse, HttpResponse
from django.template.loader import render_to_string

from quiz_core.utils import notify_user

from quiz_core.models import Category, SubCategory, Topic
from resources.models import Training, TrainingCompletion
from user_profiles.models import UserProfile
from user_profiles.badges import award_badges, award_learning_badges
from quiz_core.websocket import send_ws_notification

from .models import (
    LearningItem, Course, Lesson,
    UserCourseEnrollment, LearningProgress,
    Favorite, Certificate, LearningMedia,
    PronunciationAttempt, TopicLearningItem,
    LearningPath, LearningPathStep, UserLearningPathProgress, Review,
    UserLessonProgress, VoiceSubmission,
)

from .serializers import (
    CategorySerializer, SubCategorySerializer, CategoryDetailSerializer,
    TopicSerializer, TopicDetailSerializer,
    LearningItemSerializer, LearningItemMinimalSerializer,
    CourseSerializer, CourseDetailSerializer,
    LessonSerializer, EnrollmentSerializer,
    LearningProgressSerializer, FavoriteSerializer,
    CertificateSerializer, PronunciationAttemptSerializer,
    LearningPathSerializer, LearningPathDetailSerializer,
    UserLearningPathProgressSerializer,
    UserStatsSerializer, RecentActivitySerializer, LearningItemDetailSerializer
)

from .utils import (
    is_learning_item_unlocked, is_topic_unlocked, is_subcategory_unlocked,
    is_topic_completed, get_script_expected_text
)

from .models import (
    SpacedRepetitionCard, Challenge, ChallengeProgress,
    Forum, Thread, Post, Notification, UserAnalytics
)

from .permissions import (
    IsInstructorOrCoInstructor, CanEditContent,CanModerateContent, CanViewCourse, CanEditCourse, CanPublishCourse, CanDeleteCourse, IsInstructor, IsCoInstructor, IsInstructorOrCoInstructor,
    IsEnrolled, CanEnroll, CanUnenroll
)



# learning/api_views.py - MISSING VIEWS

from rest_framework import views, status, generics
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.utils import timezone

from .models import (
    LearningProgress, UserCourseEnrollment, Course,
    LearningPath, UserLearningPathProgress, Certificate
)
from .serializers import (
    BulkProgressUpdateSerializer, BulkProgressResponseSerializer,
    ProgressAnalyticsSerializer, CourseEnrollmentDetailSerializer,
    LearningPathProgressDetailSerializer, CertificateDetailSerializer,
    RecommendationSerializer
)
from .permissions import (
    CanModifyOwnProgress, IsEnrolledInCourse,
    CanAccessLearningPath, CanGenerateCertificate
)

from .services import (
    ProgressService, EnrollmentService, AnalyticsService,
    RecommendationService, CertificateService
)
from .validators import validate_bulk_progress_update


from .asr.model_manager import get_asr_manager
from .asr.evaluator import is_transcription_acceptable
from .asr.utils_improved import validate_audio_file
from .utils import get_script_expected_text

import torch
import torchaudio
import numpy as np

logger = logging.getLogger(__name__)




# Categories
class CategoryListView(generics.ListAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

class SubCategoryListView(generics.ListAPIView):
    serializer_class = SubCategorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        category_id = self.kwargs['category_id']
        return SubCategory.objects.filter(category_id=category_id)
# ===================== DETAIL VIEWS =====================

class CategoryDetailView(generics.RetrieveAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    lookup_field = 'pk'  # default, can be changed to 'slug' or 'id'

class SubCategoryDetailView(generics.RetrieveAPIView):
    queryset = SubCategory.objects.all()
    serializer_class = SubCategorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    lookup_field = 'pk'  # default, can be changed to 'slug' or 'id'
    
# Topics
class TopicListView(generics.ListAPIView):
    queryset = Topic.objects.filter(is_active=True, is_published=True, is_deleted=False)
    serializer_class = TopicSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

class TopicDetailView(generics.RetrieveAPIView):
    queryset = Topic.objects.filter(is_active=True, is_published=True, is_deleted=False)
    serializer_class = TopicSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

class SubcategoryTopicsView(generics.ListAPIView):
    serializer_class = TopicSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        subcategory_id = self.kwargs['subcategory_id']
        return Topic.objects.filter(
            subcategory_id=subcategory_id,
            is_active=True,
            is_published=True,
            is_deleted=False
        )

# Learning Items
class LearningItemListView(generics.ListAPIView):
    queryset = LearningItem.objects.filter(is_active=True, is_published=True, is_deleted=False)
    serializer_class = LearningItemSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

class LearningItemDetailView(generics.RetrieveAPIView):
    queryset = LearningItem.objects.filter(is_active=True, is_published=True, is_deleted=False)
    serializer_class = LearningItemSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

class TopicItemsView(generics.ListAPIView):
    serializer_class = LearningItemSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        topic_id = self.kwargs['topic_id']
        topic = get_object_or_404(Topic, id=topic_id)
        return topic.items.filter(is_active=True, is_published=True, is_deleted=False).order_by('topiclearningitem__order')

# Courses
class CourseListView(generics.ListAPIView):
    queryset = Course.objects.filter(is_active=True, is_published=True, is_deleted=False)
    serializer_class = CourseSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

class CourseDetailView(generics.RetrieveAPIView):
    queryset = Course.objects.filter(is_active=True, is_published=True, is_deleted=False)
    serializer_class = CourseSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

class CourseLessonsView(generics.ListAPIView):
    serializer_class = LessonSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        course_id = self.kwargs['course_id']
        return Lesson.objects.filter(
            course_id=course_id,
            is_active=True,
            is_published=True,
            is_deleted=False
        ).order_by('order')

class EnrollCourseView(views.APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request, course_id):
        course = get_object_or_404(Course, id=course_id)
        enrollment, created = UserCourseEnrollment.objects.get_or_create(
            user=request.user,
            course=course,
            defaults={'status': 'active'}
        )
        
        if not created:
            return Response(
                {'error': 'Already enrolled'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        return Response(
            EnrollmentSerializer(enrollment).data,
            status=status.HTTP_201_CREATED
        )

# Progress
class MyProgressView(generics.ListAPIView):
    serializer_class = LearningProgressSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return LearningProgress.objects.filter(user=self.request.user)

class ProgressUpdateView(views.APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request, item_id):
        item = get_object_or_404(LearningItem, id=item_id)
        progress, created = LearningProgress.objects.get_or_create(
            user=request.user,
            learning_item=item
        )
        
        progress.progress = request.data.get('progress', 100)
        progress.is_completed = request.data.get('is_completed', True)
        progress.save()
        
        return Response(LearningProgressSerializer(progress).data)

# Favorites
class FavoriteListView(generics.ListAPIView):
    serializer_class = FavoriteSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Favorite.objects.filter(user=self.request.user)

class FavoriteToggleView(views.APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        item_id = request.data.get('item_id')
        item = get_object_or_404(LearningItem, id=item_id)
        
        favorite, created = Favorite.objects.get_or_create(
            user=request.user,
            learning_item=item
        )
        
        if not created:
            favorite.delete()
            return Response({'status': 'removed'})
        
        return Response(
            FavoriteSerializer(favorite).data,
            status=status.HTTP_201_CREATED
        )

# Certificates
class MyCertificatesView(generics.ListAPIView):
    serializer_class = CertificateSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Certificate.objects.filter(user=self.request.user, status='issued')


# learning/api_views.py (IMPROVED)
from django.db.models import Prefetch, Count, Avg, Q
from django.core.cache import cache

class LearningItemViewSet(viewsets.ModelViewSet):
    """Optimized ViewSet with proper query optimization."""
    
    def get_queryset(self):
        """
        Optimized queryset with all necessary joins and prefetches.
        Uses select_related for ForeignKey, prefetch_related for M2M.
        """
        user = self.request.user
        
        # Build cache key
        cache_key = f'learning_items_list_{user.id if user.is_authenticated else "anon"}'
        
        # Try cache first (for authenticated users)
        if user.is_authenticated:
            cached_qs = cache.get(cache_key)
            if cached_qs is not None:
                return cached_qs
        
        queryset = LearningItem.objects.select_related(
            'topic',
            'topic__subcategory',
            'topic__subcategory__category',
            'created_by'
        ).prefetch_related(
            'media',
            'translations',
            'drag_items',
            'dialect_variants',
            Prefetch(
                'learning_progress',
                queryset=LearningProgress.objects.filter(user=user) if user.is_authenticated else LearningProgress.objects.none(),
                to_attr='user_progress'
            )
        ).annotate(
            progress_count=Count('learning_progress'),
            avg_score=Avg('learning_progress__score')
        ).filter(
            is_active=True,
            is_deleted=False
        ).order_by('-created_at')
        
        # Cache for 5 minutes
        if user.is_authenticated:
            cache.set(cache_key, queryset, timeout=300)
        
        return queryset
    
    def list(self, request, *args, **kwargs):
        """Override list to add response caching."""
        cache_key = f'learning_items_response_{request.user.id}_{request.GET.urlencode()}'
        
        cached_response = cache.get(cache_key)
        if cached_response:
            return Response(cached_response)
        
        response = super().list(request, *args, **kwargs)
        
        # Cache successful responses
        if response.status_code == 200:
            cache.set(cache_key, response.data, timeout=180)  # 3 minutes
        
        return response


# ==================== UTILITY FUNCTIONS ====================

def success_response(data=None, message="Success", status_code=status.HTTP_200_OK):
    """Standard success response format."""
    response_data = {
        'success': True,
        'message': message
    }
    if data is not None:
        response_data['data'] = data
    
    return Response(response_data, status=status_code)


def error_response(message="Error occurred", errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    """Standard error response format."""
    response_data = {
        'success': False,
        'message': message
    }
    if errors:
        response_data['errors'] = errors
    
    return Response(response_data, status=status_code)


def paginated_response(queryset, serializer_class, request, context=None):
    """Helper for paginated responses."""
    paginator = PageNumberPagination()
    paginator.page_size = 20
    
    page = paginator.paginate_queryset(queryset, request)
    if page is not None:
        ctx = {'request': request}
        if context:
            ctx.update(context)
        serializer = serializer_class(page, many=True, context=ctx)
        return paginator.get_paginated_response(serializer.data)
    
    ctx = {'request': request}
    if context:
        ctx.update(context)
    serializer = serializer_class(queryset, many=True, context=ctx)
    return Response(serializer.data)


# ==================== HOME & NAVIGATION ====================

class LearningHomeAPIView(views.APIView):
    """
    GET /api/v1/learning/home/
    
    Returns complete learning structure with unlock status.
    This replaces the learning_home() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get learning home page data."""
        
        # Get all categories with prefetched subcategories and topics
        categories = Category.objects.prefetch_related(
            Prefetch(
                'subcategories',
                queryset=SubCategory.objects.filter(
                    is_active=True
                ).order_by('order').prefetch_related(
                    Prefetch(
                        'topics',
                        queryset=Topic.objects.filter(
                            is_active=True,
                            is_published=True
                        ).order_by('order')
                    )
                )
            )
        ).filter(is_active=True).all()
        
        # Build structure with unlock status
        result = []
        total_unlocked_topics = 0
        total_topics = 0
        
        for category in categories:
            category_data = {
                'id': category.id,
                'name': category.name,
                'slug': category.slug,
                'subcategories': []
            }
            
            for subcategory in category.subcategories.all():
                is_subcat_unlocked = is_subcategory_unlocked(request.user, subcategory)
                
                subcat_data = {
                    'id': subcategory.id,
                    'name': subcategory.name,
                    'slug': subcategory.slug,
                    'order': subcategory.order,
                    'is_unlocked': is_subcat_unlocked,
                    'topics': []
                }
                
                if is_subcat_unlocked:
                    for topic in subcategory.topics.all():
                        total_topics += 1
                        is_topic_unlocked_val = is_topic_unlocked(request.user, topic)
                        
                        if is_topic_unlocked_val:
                            total_unlocked_topics += 1
                            
                            # Get progress
                            items_count = topic.topiclearningitem_set.count()
                            completed_count = LearningProgress.objects.filter(
                                user=request.user,
                                learning_item__topiclearningitem__topic=topic,
                                is_completed=True
                            ).count()
                            
                            progress_pct = int((completed_count / items_count * 100)) if items_count > 0 else 0
                            
                            subcat_data['topics'].append({
                                'id': topic.id,
                                'name': topic.name,
                                'slug': topic.slug,
                                'order': topic.order,
                                'is_unlocked': True,
                                'is_completed': is_topic_completed(request.user, topic),
                                'items_total': items_count,
                                'items_completed': completed_count,
                                'progress_percentage': progress_pct,
                                'image_url': request.build_absolute_uri(topic.image.url) if topic.image else None
                            })
                
                if subcat_data['topics']:  # Only include if has unlocked topics
                    category_data['subcategories'].append(subcat_data)
            
            if category_data['subcategories']:  # Only include if has unlocked subcategories
                result.append(category_data)
        
        # Get user stats
        user_stats = {
            'total_items_completed': LearningProgress.objects.filter(
                user=request.user,
                is_completed=True
            ).count(),
            'total_topics_unlocked': total_unlocked_topics,
            'total_topics': total_topics,
            'courses_enrolled': UserCourseEnrollment.objects.filter(
                user=request.user,
                status='active'
            ).count(),
            'certificates_earned': Certificate.objects.filter(
                user=request.user,
                status='issued'
            ).count()
        }
        
        return success_response({
            'categories': result,
            'user_stats': user_stats
        })


class LearningSessionAPIView(views.APIView):
    """
    GET /api/v1/learning/session/<topic_id>/?item_index=0
    
    Returns current item in learning session with navigation.
    This replaces the learning_view() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, topic_id):
        """Get learning session data for a topic."""
        
        item_index = int(request.query_params.get('item_index', 0))
        
        # Get topic
        topic = get_object_or_404(
            Topic.objects.select_related('subcategory__category'),
            id=topic_id
        )
        
        # Check unlock status
        if not is_topic_unlocked(request.user, topic):
            return error_response(
                "This topic is locked. Complete previous topics to unlock.",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        # Get all items for this topic
        topic_items = topic.topiclearningitem_set.select_related(
            'learning_item'
        ).prefetch_related(
            'learning_item__media',
            'learning_item__drag_items',
            'learning_item__suggestions',
            'learning_item__dialect_variants',
            'learning_item__translations'
        ).order_by('order').all()
        
        if not topic_items:
            return error_response("No items found for this topic")
        
        if item_index < 0 or item_index >= len(topic_items):
            item_index = 0
        
        current_topic_item = topic_items[item_index]
        current_item = current_topic_item.learning_item
        
        # Get user's script preference
        user_profile = request.user.userprofile
        script_preference = user_profile.script_preference if hasattr(request.user, 'userprofile') else 'kabyle'
        
        # Serialize current item
        item_serializer = LearningItemSerializer(current_item, context={'request': request})
        
        # Get TTS audio URL based on script preference
        tts_audio_url = None
        if script_preference == 'tifinagh' and current_item.audio_tifinagh:
            tts_audio_url = request.build_absolute_uri(current_item.audio_tifinagh.url)
        elif current_item.audio_kabyle:
            tts_audio_url = request.build_absolute_uri(current_item.audio_kabyle.url)
        elif current_item.audio_file:
            tts_audio_url = request.build_absolute_uri(current_item.audio_file.url)
        
        # Navigation info
        navigation = {
            'current_index': item_index,
            'total_items': len(topic_items),
            'has_previous': item_index > 0,
            'has_next': item_index < len(topic_items) - 1,
            'previous_index': item_index - 1 if item_index > 0 else None,
            'next_index': item_index + 1 if item_index < len(topic_items) - 1 else None
        }
        
        # Progress info
        completed_items = LearningProgress.objects.filter(
            user=request.user,
            learning_item__in=[ti.learning_item for ti in topic_items],
            is_completed=True
        ).count()
        
        progress_info = {
            'completed_items': completed_items,
            'total_items': len(topic_items),
            'progress_percentage': int((completed_items / len(topic_items)) * 100) if len(topic_items) > 0 else 0
        }
        
        return success_response({
            'topic': {
                'id': topic.id,
                'name': topic.name,
                'description': topic.description,
                'category': topic.subcategory.category.name,
                'subcategory': topic.subcategory.name
            },
            'current_item': item_serializer.data,
            'navigation': navigation,
            'progress': progress_info,
            'tts_audio_url': tts_audio_url,
            'script_preference': script_preference
        })


class LearningSessionProgressAPIView(views.APIView):
    """
    POST /api/v1/learning/session/<topic_id>/progress/
    
    Update progress for current item in learning session.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request, topic_id):
        """Mark item as completed and update progress."""
        
        item_id = request.data.get('item_id')
        completed = request.data.get('completed', True)
        
        if not item_id:
            return error_response("item_id is required")
        
        # Get item
        item = get_object_or_404(LearningItem, id=item_id)
        
        # Get or create progress
        progress, created = LearningProgress.objects.get_or_create(
            user=request.user,
            learning_item=item,
            defaults={'progress': 0}
        )
        
        # Update if newly completed
        if completed and not progress.is_completed:
            progress.is_completed = True
            progress.progress = 100
            progress.completed_at = timezone.now()
            progress.save()
            
            # Award badges
            badges_earned = award_learning_badges(request.user, item_id)
            
            # Check if topic is now completed
            topic = get_object_or_404(Topic, id=topic_id)
            topic_completed = is_topic_completed(request.user, topic)
            
            # Check for newly unlocked items/topics
            new_unlocks = self._check_new_unlocks(request.user, topic)
            
            # Send WebSocket notification
            send_ws_notification(request.user.id, {
                'type': 'progress_update',
                'item_id': item_id,
                'badges': badges_earned,
                'topic_completed': topic_completed
            })
            
            return success_response({
                'progress_updated': True,
                'item_completed': True,
                'badges_earned': badges_earned,
                'topic_completed': topic_completed,
                'new_items_unlocked': new_unlocks,
                'message': 'Great job! Item completed!'
            }, status_code=status.HTTP_200_OK)
        
        return success_response({
            'progress_updated': False,
            'item_completed': progress.is_completed,
            'message': 'Item already completed'
        })
    
    def _check_new_unlocks(self, user, current_topic):
        """Check for newly unlocked items after completing current topic."""
        new_unlocks = []
        
        # Check if current topic is completed
        if is_topic_completed(user, current_topic):
            # Get next topic in subcategory
            next_topics = Topic.objects.filter(
                subcategory=current_topic.subcategory,
                order__gt=current_topic.order,
                is_active=True,
                is_published=True
            ).order_by('order')[:3]
            
            for topic in next_topics:
                if is_topic_unlocked(user, topic):
                    new_unlocks.append({
                        'type': 'topic',
                        'id': topic.id,
                        'name': topic.name
                    })
        
        return new_unlocks


class SubcategoryTopicsDetailAPIView(generics.ListAPIView):
    """
    GET /api/v1/learning/subcategory/<subcategory_id>/topics/
    
    Returns all topics for a subcategory with progress.
    This replaces subcategory_topics_view() template view.
    """
    serializer_class = TopicSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        subcategory_id = self.kwargs['subcategory_id']
        
        return Topic.objects.filter(
            subcategory_id=subcategory_id,
            is_active=True,
            is_published=True
        ).select_related(
            'subcategory__category'
        ).order_by('order')
    
    def list(self, request, *args, **kwargs):
        """Override to add subcategory info."""
        subcategory = get_object_or_404(
            SubCategory,
            id=self.kwargs['subcategory_id']
        )
        
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        
        return success_response({
            'subcategory': {
                'id': subcategory.id,
                'name': subcategory.name,
                'category': subcategory.category.name
            },
            'topics': serializer.data
        })


class ContinueLearningAPIView(views.APIView):
    """
    GET /api/v1/learning/continue/
    
    Returns smart recommendation for next learning step.
    This replaces continue_learning() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get next recommended learning item."""
        
        # Find last accessed item
        last_progress = LearningProgress.objects.filter(
            user=request.user
        ).select_related(
            'learning_item__topiclearningitem__topic__subcategory__category'
        ).order_by('-updated_at').first()
        
        if not last_progress:
            # New user - find first topic
            first_topic = Topic.objects.filter(
                is_active=True,
                is_published=True
            ).order_by('subcategory__order', 'order').first()
            
            if first_topic:
                return success_response({
                    'type': 'topic',
                    'topic_id': first_topic.id,
                    'topic_name': first_topic.name,
                    'item_index': 0,
                    'reason': 'start_learning'
                })
            else:
                return error_response("No topics available")
        
        # Find current topic
        topic_item = last_progress.learning_item.topiclearningitem_set.first()
        if not topic_item:
            return error_response("Could not find topic for last item")
        
        topic = topic_item.topic
        
        # If last item not completed, continue there
        if not last_progress.is_completed:
            all_items = topic.topiclearningitem_set.order_by('order').all()
            current_index = next(
                (i for i, ti in enumerate(all_items) if ti.learning_item_id == last_progress.learning_item_id),
                0
            )
            
            return success_response({
                'type': 'topic',
                'topic_id': topic.id,
                'topic_name': topic.name,
                'item_index': current_index,
                'reason': 'incomplete_item'
            })
        
        # Find next uncompleted item in current topic
        all_items = topic.topiclearningitem_set.order_by('order').prefetch_related(
            'learning_item__learning_progress'
        ).all()
        
        for i, topic_item in enumerate(all_items):
            item_progress = LearningProgress.objects.filter(
                user=request.user,
                learning_item=topic_item.learning_item
            ).first()
            
            if not item_progress or not item_progress.is_completed:
                return success_response({
                    'type': 'topic',
                    'topic_id': topic.id,
                    'topic_name': topic.name,
                    'item_index': i,
                    'reason': 'continue_topic'
                })
        
        # Current topic completed - find next topic
        next_topic = Topic.objects.filter(
            subcategory=topic.subcategory,
            order__gt=topic.order,
            is_active=True,
            is_published=True
        ).order_by('order').first()
        
        if next_topic and is_topic_unlocked(request.user, next_topic):
            return success_response({
                'type': 'topic',
                'topic_id': next_topic.id,
                'topic_name': next_topic.name,
                'item_index': 0,
                'reason': 'next_topic'
            })
        
        # Find next subcategory
        next_subcat = SubCategory.objects.filter(
            category=topic.subcategory.category,
            order__gt=topic.subcategory.order,
            is_active=True
        ).order_by('order').first()
        
        if next_subcat:
            first_topic_in_subcat = next_subcat.topics.filter(
                is_active=True,
                is_published=True
            ).order_by('order').first()
            
            if first_topic_in_subcat and is_topic_unlocked(request.user, first_topic_in_subcat):
                return success_response({
                    'type': 'topic',
                    'topic_id': first_topic_in_subcat.id,
                    'topic_name': first_topic_in_subcat.name,
                    'item_index': 0,
                    'reason': 'next_subcategory'
                })
        
        return success_response({
            'type': 'completed',
            'message': 'Congratulations! You have completed all available topics!',
            'reason': 'all_completed'
        })


# ==================== DASHBOARD & ANALYTICS ====================

class LearningDashboardAPIView(views.APIView):
    """
    GET /api/v1/learning/dashboard/
    
    Complete user learning dashboard with statistics and recommendations.
    This replaces learning_dashboard() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get complete dashboard data."""
        
        user = request.user
        
        # Calculate statistics
        stats = self._calculate_stats(user)
        
        # Get recent activity
        recent_activity = self._get_recent_activity(user, limit=10)
        
        # Get badges
        badges = self._get_user_badges(user)
        
        # Get recommendations
        recommendations = self._get_recommendations(user)
        
        # Get progress charts data
        charts = self._get_progress_charts(user)
        
        return success_response({
            'stats': stats,
            'recent_activity': recent_activity,
            'badges': badges,
            'recommendations': recommendations,
            'charts': charts
        })
    
    def _calculate_stats(self, user):
        """Calculate user statistics."""
        
        # Items completed
        items_completed = LearningProgress.objects.filter(
            user=user,
            is_completed=True
        ).count()
        
        # Topics completed
        all_topics = Topic.objects.filter(
            is_active=True,
            is_published=True
        ).prefetch_related('topiclearningitem_set')
        
        topics_completed = sum(
            1 for topic in all_topics
            if is_topic_completed(user, topic)
        )
        
        # Courses
        courses_enrolled = UserCourseEnrollment.objects.filter(
            user=user,
            status='active'
        ).count()
        
        courses_completed = UserCourseEnrollment.objects.filter(
            user=user,
            status='completed'
        ).count()
        
        # Certificates
        certificates = Certificate.objects.filter(
            user=user,
            status='issued'
        ).count()
        
        # Streak calculation (simplified)
        # TODO: Implement proper streak calculation
        current_streak = 0
        longest_streak = 0
        
        # Study time (based on progress records)
        # Assuming avg 2 min per item
        total_study_minutes = items_completed * 2
        
        # This week/month
        from datetime import timedelta
        week_ago = timezone.now() - timedelta(days=7)
        month_ago = timezone.now() - timedelta(days=30)
        
        items_this_week = LearningProgress.objects.filter(
            user=user,
            is_completed=True,
            completed_at__gte=week_ago
        ).count()
        
        items_this_month = LearningProgress.objects.filter(
            user=user,
            is_completed=True,
            completed_at__gte=month_ago
        ).count()
        
        return {
            'total_items_completed': items_completed,
            'total_topics_completed': topics_completed,
            'total_courses_enrolled': courses_enrolled,
            'total_courses_completed': courses_completed,
            'total_certificates': certificates,
            'current_streak': current_streak,
            'longest_streak': longest_streak,
            'total_study_time_minutes': total_study_minutes,
            'items_completed_this_week': items_this_week,
            'items_completed_this_month': items_this_month
        }
    
    def _get_recent_activity(self, user, limit=10):
        """Get recent learning activity."""
        
        recent_progress = LearningProgress.objects.filter(
            user=user,
            is_completed=True
        ).select_related(
            'learning_item'
        ).order_by('-completed_at')[:limit]
        
        activity = []
        for progress in recent_progress:
            activity.append({
                'activity_type': 'item_completed',
                'item_name': progress.learning_item.kabyle_text or progress.learning_item.tifinagh_text,
                'timestamp': progress.completed_at,
                'details': {
                    'item_id': progress.learning_item.id,
                    'content_type': progress.learning_item.content_type
                }
            })
        
        return activity
    
    def _get_user_badges(self, user):
        """Get user's badges."""
        # TODO: Implement badge system
        return []
    
    def _get_recommendations(self, user):
        """Get personalized recommendations."""
        recommendations = {
            'topics': [],
            'courses': [],
            'paths': []
        }
        
        # Recommend next topics
        # Get topics user hasn't started yet but are unlocked
        unlocked_topics = []
        for topic in Topic.objects.filter(is_active=True, is_published=True)[:10]:
            if is_topic_unlocked(user, topic):
                # Check if started
                items_ids = topic.topiclearningitem_set.values_list('learning_item_id', flat=True)
                started = LearningProgress.objects.filter(
                    user=user,
                    learning_item_id__in=items_ids
                ).exists()
                
                if not started:
                    unlocked_topics.append({
                        'id': topic.id,
                        'name': topic.name,
                        'reason': 'Not started yet'
                    })
        
        recommendations['topics'] = unlocked_topics[:5]
        
        # Recommend courses
        featured_courses = Course.objects.filter(
            is_featured=True,
            is_active=True,
            is_published=True
        ).exclude(
            enrollments__user=user
        )[:3]
        
        for course in featured_courses:
            recommendations['courses'].append({
                'id': course.id,
                'name': course.name,
                'reason': 'Featured course'
            })
        
        return recommendations
    
    def _get_progress_charts(self, user):
        """Get data for progress charts."""
        from datetime import timedelta
        from collections import defaultdict
        
        # Last 7 days
        today = timezone.now().date()
        week_data = defaultdict(int)
        
        for i in range(7):
            date = today - timedelta(days=i)
            week_data[str(date)] = 0
        
        # Get completions for last 7 days
        week_ago = timezone.now() - timedelta(days=7)
        recent_completions = LearningProgress.objects.filter(
            user=user,
            is_completed=True,
            completed_at__gte=week_ago
        ).values('completed_at__date').annotate(
            count=Count('id')
        )
        
        for item in recent_completions:
            date_str = str(item['completed_at__date'])
            week_data[date_str] = item['count']
        
        return {
            'daily': [
                {'date': date, 'count': count}
                for date, count in sorted(week_data.items())
            ]
        }
    

# ==================== WHISPER MODEL MANAGER ====================

class WhisperModelManager:
    """
    Lazy-loading manager for Whisper models.
    Prevents memory issues by loading only when needed.
    """
    
    _instance = None
    _lock = None
    
    def __new__(cls):
        import threading
        if cls._instance is None:
            if cls._lock is None:
                cls._lock = threading.Lock()
            
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if not self._initialized:
            self.processor = None
            self.model = None
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
            self._initialized = True
    
    def _load_models(self):
        """Load models only when first needed."""
        if self.model is None:
            from transformers import WhisperProcessor, WhisperModel
            
            logger.info("Loading Whisper models...")
            self.processor = WhisperProcessor.from_pretrained("openai/whisper-small")
            self.model = WhisperModel.from_pretrained("openai/whisper-small")
            self.model.to(self.device)
            self.model.eval()
            logger.info(f"Whisper models loaded on {self.device}")
    
    def get_audio_embedding(self, audio_file_path):
        """
        Get audio embedding with lazy loading.
        
        Args:
            audio_file_path: Path to audio file
            
        Returns:
            numpy array of embeddings
        """
        self._load_models()
        
        try:
            # Load audio
            audio_array, sample_rate = torchaudio.load(audio_file_path)
            
            # Resample if needed (Whisper expects 16kHz)
            if sample_rate != 16000:
                resampler = torchaudio.transforms.Resample(sample_rate, 16000)
                audio_array = resampler(audio_array)
            
            # Convert to numpy
            audio_numpy = audio_array.squeeze().numpy()
            
            # Get embeddings
            inputs = self.processor(
                audio_numpy,
                sampling_rate=16000,
                return_tensors="pt"
            )
            
            # Move to device
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            with torch.no_grad():
                embeddings = self.model(**inputs).last_hidden_state
            
            # Return mean embedding
            return embeddings.mean(dim=1).squeeze().cpu().numpy()
            
        except Exception as e:
            logger.error(f"Error getting audio embedding: {e}")
            raise
    
    def get_status(self):
        """Health check."""
        return {
            "whisper_loaded": self.model is not None,
            "device": self.device,
            "model_type": "whisper-small"
        }


def get_whisper_manager():
    """Get or create Whisper manager instance."""
    return WhisperModelManager()


def cosine_similarity(a, b):
    """Calculate cosine similarity between two vectors."""
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))


# ==================== AUDIO & PRONUNCIATION APIs ====================

class PronunciationCompareAPIView(views.APIView):
    """
    POST /api/v1/learning/pronunciation/compare/
    
    Compare user pronunciation with reference using Whisper embeddings.
    This replaces compare_pronunciation() template view.
    """
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    
    def post(self, request):
        """Compare user audio with reference audio."""
        
        item_id = request.data.get('item_id')
        audio_file = request.FILES.get('audio_file')
        
        if not item_id or not audio_file:
            return Response({
                'success': False,
                'message': 'Both item_id and audio_file are required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Get learning item
        item = get_object_or_404(LearningItem, id=item_id)
        
        # Get reference audio
        user_profile = request.user.userprofile
        script_preference = user_profile.script_preference if hasattr(request.user, 'userprofile') else 'kabyle'
        
        reference_audio = None
        if script_preference == 'tifinagh' and item.audio_tifinagh:
            reference_audio = item.audio_tifinagh
        elif item.audio_kabyle:
            reference_audio = item.audio_kabyle
        elif item.audio_file:
            reference_audio = item.audio_file
        
        if not reference_audio:
            return Response({
                'success': False,
                'message': 'Reference audio not available for this item'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Save user audio to temp file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as user_temp:
                for chunk in audio_file.chunks():
                    user_temp.write(chunk)
                user_temp_path = user_temp.name
            
            # Get Whisper manager
            whisper_manager = get_whisper_manager()
            
            # Get embeddings
            logger.info(f"Getting embedding for reference audio: {reference_audio.path}")
            reference_embedding = whisper_manager.get_audio_embedding(reference_audio.path)
            
            logger.info(f"Getting embedding for user audio: {user_temp_path}")
            user_embedding = whisper_manager.get_audio_embedding(user_temp_path)
            
            # Calculate similarity
            similarity = cosine_similarity(reference_embedding, user_embedding)
            similarity = float(similarity)  # Convert to Python float
            
            # Threshold for passing
            threshold = 0.70
            passed = similarity >= threshold
            
            # Clean up temp file
            os.unlink(user_temp_path)
            
            # Update progress if passed
            if passed:
                progress, created = LearningProgress.objects.get_or_create(
                    user=request.user,
                    learning_item=item,
                    defaults={'progress': 0}
                )
                
                if not progress.pronunciation_passed:
                    progress.pronunciation_passed = True
                    progress.save()
                    
                    # Award badges
                    from user_profiles.badges import award_learning_badges
                    badges = award_learning_badges(request.user, item_id)
                else:
                    badges = []
            else:
                badges = []
            
            # Generate feedback
            if similarity >= 0.90:
                feedback = "Excellent! Your pronunciation is perfect!"
            elif similarity >= 0.80:
                feedback = "Great job! Very close to native pronunciation."
            elif similarity >= 0.70:
                feedback = "Good! You passed, but there's room for improvement."
            elif similarity >= 0.60:
                feedback = "Not bad, but try to match the reference more closely."
            else:
                feedback = "Keep practicing! Listen to the reference audio again."
            
            return Response({
                'success': True,
                'similarity_score': round(similarity, 3),
                'passed': passed,
                'threshold': threshold,
                'feedback': feedback,
                'badges_earned': badges,
                'progress_updated': passed
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Error in pronunciation comparison: {e}", exc_info=True)
            
            # Clean up temp file if it exists
            if 'user_temp_path' in locals():
                try:
                    os.unlink(user_temp_path)
                except:
                    pass
            
            return Response({
                'success': False,
                'message': f'Error processing audio: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class PronunciationSubmitAPIView(views.APIView):
    """
    POST /api/v1/learning/pronunciation/submit/
    
    Transcribe and evaluate pronunciation using ASR.
    This replaces handle_recording_submission() template view.
    """
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    
    def post(self, request):
        """Submit audio for transcription and evaluation."""
        
        item_id = request.data.get('item_id')
        audio_file = request.FILES.get('audio_file')
        dialect = request.data.get('dialect', 'kabyle')
        
        if not item_id or not audio_file:
            return Response({
                'success': False,
                'message': 'Both item_id and audio_file are required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Validate dialect
        if dialect not in ['kabyle', 'tifinagh']:
            return Response({
                'success': False,
                'message': 'Invalid dialect. Must be "kabyle" or "tifinagh"'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Get learning item
        item = get_object_or_404(LearningItem, id=item_id)
        
        # Get expected text based on dialect
        expected_text = get_script_expected_text(item, dialect)
        
        if not expected_text:
            return Response({
                'success': False,
                'message': f'No {dialect} text available for this item'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Validate audio file
            validated_audio = validate_audio_file(audio_file)
            
            # Save to temp file for processing
            with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_file:
                for chunk in validated_audio.chunks():
                    temp_file.write(chunk)
                temp_path = temp_file.name
            
            # Get ASR manager
            asr_manager = get_asr_manager()
            
            # Transcribe
            logger.info(f"Transcribing audio for dialect: {dialect}")
            transcription = asr_manager.transcribe_audio(
                temp_path,
                dialect=dialect
            )
            
            # Clean up temp file
            os.unlink(temp_path)
            
            # Evaluate transcription
            is_acceptable, accuracy = is_transcription_acceptable(
                transcription,
                expected_text
            )
            
            # Save pronunciation attempt
            # Save audio file
            audio_filename = f'pronunciation/{request.user.id}/{item_id}_{timezone.now().timestamp()}.wav'
            audio_path = default_storage.save(audio_filename, validated_audio)
            
            attempt = PronunciationAttempt.objects.create(
                user=request.user,
                learning_item=item,
                uploaded_audio=audio_path,
                recognized_text=transcription,
                expected_text=expected_text,
                accuracy=accuracy,
                is_correct=is_acceptable,
                dialect=dialect
            )
            
            # Update progress if passed
            if is_acceptable:
                progress, created = LearningProgress.objects.get_or_create(
                    user=request.user,
                    learning_item=item,
                    defaults={'progress': 0}
                )
                
                if not progress.pronunciation_passed:
                    progress.pronunciation_passed = True
                    progress.save()
                    
                    # Award badges
                    from user_profiles.badges import award_learning_badges
                    badges = award_learning_badges(request.user, item_id)
                else:
                    badges = []
            else:
                badges = []
            
            # Generate feedback
            if accuracy >= 0.95:
                feedback = "Perfect! You got it exactly right!"
            elif accuracy >= 0.85:
                feedback = "Excellent! Very close to perfect."
            elif accuracy >= 0.75:
                feedback = "Good job! A few minor differences."
            elif accuracy >= 0.60:
                feedback = "Not bad, but needs more practice."
            else:
                feedback = "Keep trying! Listen carefully to the reference."
            
            return Response({
                'success': True,
                'transcription': transcription,
                'expected': expected_text,
                'accuracy': round(accuracy, 3),
                'passed': is_acceptable,
                'attempt_id': attempt.id,
                'feedback': feedback,
                'badges_earned': badges,
                'progress_updated': is_acceptable
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Error in pronunciation submission: {e}", exc_info=True)
            
            # Clean up temp file if it exists
            if 'temp_path' in locals():
                try:
                    os.unlink(temp_path)
                except:
                    pass
            
            return Response({
                'success': False,
                'message': f'Error processing audio: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AudioTranscriptionAPIView(views.APIView):
    """
    POST /api/v1/learning/transcribe/
    
    Generic audio transcription endpoint.
    This replaces transcribe_audio() template view.
    """
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    
    def post(self, request):
        """Transcribe uploaded audio."""
        
        audio_file = request.FILES.get('audio_file')
        dialect = request.data.get('dialect', 'kabyle')
        
        if not audio_file:
            return Response({
                'success': False,
                'message': 'audio_file is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Validate dialect
        if dialect not in ['kabyle', 'tifinagh']:
            return Response({
                'success': False,
                'message': 'Invalid dialect. Must be "kabyle" or "tifinagh"'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Validate audio file
            validated_audio = validate_audio_file(audio_file)
            
            # Save to temp file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_file:
                for chunk in validated_audio.chunks():
                    temp_file.write(chunk)
                temp_path = temp_file.name
            
            # Get ASR manager and transcribe
            asr_manager = get_asr_manager()
            transcription = asr_manager.transcribe_audio(
                temp_path,
                dialect=dialect
            )
            
            # Clean up
            os.unlink(temp_path)
            
            return Response({
                'success': True,
                'transcription': transcription,
                'dialect': dialect
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Error in transcription: {e}", exc_info=True)
            
            # Clean up temp file if it exists
            if 'temp_path' in locals():
                try:
                    os.unlink(temp_path)
                except:
                    pass
            
            return Response({
                'success': False,
                'message': f'Error processing audio: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class LanguagePreferenceAPIView(views.APIView):
    """
    GET /api/v1/learning/preferences/language/
    POST /api/v1/learning/preferences/language/
    
    Get or update user's script preference (Kabyle/Tifinagh).
    This replaces set_language() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get current language preference."""
        
        user_profile = request.user.userprofile
        
        return Response({
            'success': True,
            'script_preference': user_profile.script_preference
        }, status=status.HTTP_200_OK)
    
    def post(self, request):
        """Update language preference."""
        
        script_preference = request.data.get('script_preference')
        
        if not script_preference or script_preference not in ['kabyle', 'tifinagh']:
            return Response({
                'success': False,
                'message': 'Invalid script_preference. Must be "kabyle" or "tifinagh"'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Update user profile
        user_profile = request.user.userprofile
        user_profile.script_preference = script_preference
        user_profile.save()
        
        return Response({
            'success': True,
            'message': 'Language preference updated',
            'script_preference': script_preference
        }, status=status.HTTP_200_OK)


# ==================== WHISPER HEALTH CHECK ====================

class WhisperStatusAPIView(views.APIView):
    """
    GET /api/v1/learning/whisper/status/
    
    Check Whisper model status for debugging.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get Whisper model status."""
        
        try:
            whisper_manager = get_whisper_manager()
            status_info = whisper_manager.get_status()
            
            return Response({
                'success': True,
                **status_info
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Error getting status: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        

# ==================== COURSES ====================

class CourseListAPIView(generics.ListAPIView):
    """
    GET /api/v1/learning/courses/
    
    List all available courses with filtering.
    This replaces course_list() template view.
    """
    serializer_class = CourseSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        """Get courses with optional filtering."""
        
        queryset = Course.objects.filter(
            is_active=True,
            is_published=True
        ).select_related(
            'category',
            'subcategory'
        ).prefetch_related(
            'lessons'
        ).annotate(
            total_lessons_count=Count('lessons', filter=Q(lessons__is_active=True))
        )
        
        # Filter by difficulty
        difficulty = self.request.query_params.get('difficulty')
        if difficulty:
            queryset = queryset.filter(difficulty=difficulty)
        
        # Filter by category
        category_id = self.request.query_params.get('category')
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        
        # Filter by featured
        if self.request.query_params.get('featured') == 'true':
            queryset = queryset.filter(is_featured=True)
        
        # Filter by free
        if self.request.query_params.get('free') == 'true':
            queryset = queryset.filter(is_free=True)
        
        return queryset.order_by('-is_featured', '-created_at')


class CourseDetailAPIView(generics.RetrieveAPIView):
    """
    GET /api/v1/learning/courses/<slug>/
    
    Get detailed course information.
    This replaces course_detail() template view.
    """
    serializer_class = CourseDetailSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    lookup_field = 'slug'
    
    def get_queryset(self):
        return Course.objects.filter(
            is_active=True,
            is_published=True
        ).select_related(
            'category',
            'subcategory'
        ).prefetch_related(
            Prefetch(
                'lessons',
                queryset=Lesson.objects.filter(is_active=True, is_published=True).order_by('order')
            )
        )


class EnrollCourseAPIView(views.APIView):
    """
    POST /api/v1/learning/courses/<slug>/enroll/
    
    Enroll in a course.
    This replaces enroll_in_course() and course_enroll() template views.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request, slug):
        """Enroll user in course."""
        
        course = get_object_or_404(
            Course,
            slug=slug,
            is_active=True,
            is_published=True
        )
        
        # Check if already enrolled
        existing = UserCourseEnrollment.objects.filter(
            user=request.user,
            course=course
        ).first()
        
        if existing:
            if existing.status == 'active':
                return Response({
                    'success': False,
                    'message': 'You are already enrolled in this course'
                }, status=status.HTTP_400_BAD_REQUEST)
            else:
                # Reactivate enrollment
                existing.status = 'active'
                existing.save()
                
                serializer = EnrollmentSerializer(existing, context={'request': request})
                return Response({
                    'success': True,
                    'message': 'Enrollment reactivated',
                    'data': serializer.data
                }, status=status.HTTP_200_OK)
        
        # Create new enrollment
        enrollment = UserCourseEnrollment.objects.create(
            user=request.user,
            course=course,
            status='active'
        )
        
        # Send notification
        notify_user(
            request.user,
            f"You've been enrolled in {course.name}",
            'course_enrollment'
        )
        
        serializer = EnrollmentSerializer(enrollment, context={'request': request})
        return Response({
            'success': True,
            'message': f'Successfully enrolled in {course.name}',
            'data': serializer.data
        }, status=status.HTTP_201_CREATED)


class MyCoursesAPIView(generics.ListAPIView):
    """
    GET /api/v1/learning/courses/my-courses/
    
    List user's enrolled courses.
    """
    serializer_class = EnrollmentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return UserCourseEnrollment.objects.filter(
            user=self.request.user,
            status='active'
        ).select_related(
            'course__category',
            'course__subcategory'
        ).order_by('-enrolled_at')


# ==================== LESSONS ====================

class LessonDetailAPIView(generics.RetrieveAPIView):
    """
    GET /api/v1/learning/lessons/<lesson_id>/
    
    Get detailed lesson information.
    This replaces lesson_detail() template view.
    """
    serializer_class = LessonSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Lesson.objects.filter(
            is_active=True,
            is_published=True
        ).select_related('course')
    
    def retrieve(self, request, *args, **kwargs):
        """Override to check enrollment."""
        
        lesson = self.get_object()
        
        # Check if user is enrolled in course
        is_enrolled = UserCourseEnrollment.objects.filter(
            user=request.user,
            course=lesson.course,
            status='active'
        ).exists()
        
        if not is_enrolled and not lesson.is_preview:
            return Response({
                'success': False,
                'message': 'You must be enrolled in this course to access this lesson'
            }, status=status.HTTP_403_FORBIDDEN)
        
        serializer = self.get_serializer(lesson)
        
        return Response({
            'success': True,
            'data': serializer.data
        }, status=status.HTTP_200_OK)


class LessonCompleteAPIView(views.APIView):
    """
    POST /api/v1/learning/lessons/<lesson_id>/complete/
    
    Mark lesson as complete.
    This replaces mark_lesson_complete() and lesson_complete() template views.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request, lesson_id):
        """Mark lesson as completed."""
        
        lesson = get_object_or_404(
            Lesson,
            id=lesson_id,
            is_active=True,
            is_published=True
        )
        
        # Check enrollment
        enrollment = UserCourseEnrollment.objects.filter(
            user=request.user,
            course=lesson.course,
            status='active'
        ).first()
        
        if not enrollment:
            return Response({
                'success': False,
                'message': 'You must be enrolled in this course'
            }, status=status.HTTP_403_FORBIDDEN)
        
        # Get or create lesson progress
        lesson_progress, created = UserLessonProgress.objects.get_or_create(
            user=request.user,
            lesson=lesson,
            defaults={
                'progress_percentage': 100,
                'is_completed': True,
                'completed_at': timezone.now()
            }
        )
        
        if not created and not lesson_progress.is_completed:
            lesson_progress.progress_percentage = 100
            lesson_progress.is_completed = True
            lesson_progress.completed_at = timezone.now()
            lesson_progress.save()
        
        # Update course progress
        total_lessons = lesson.course.lessons.filter(
            is_active=True,
            is_published=True
        ).count()
        
        completed_lessons = UserLessonProgress.objects.filter(
            user=request.user,
            lesson__course=lesson.course,
            is_completed=True
        ).count()
        
        course_progress = int((completed_lessons / total_lessons) * 100) if total_lessons > 0 else 0
        enrollment.progress = course_progress
        
        # Check if course is completed
        course_completed = False
        certificate_id = None
        
        if course_progress == 100:
            enrollment.status = 'completed'
            enrollment.completed_at = timezone.now()
            course_completed = True
            
            # Generate certificate if available
            if lesson.course.certificate_available:
                certificate, cert_created = Certificate.objects.get_or_create(
                    user=request.user,
                    course=lesson.course,
                    defaults={
                        'status': 'issued',
                        'issued_date': timezone.now()
                    }
                )
                certificate_id = certificate.id
                
                # Award certificate badge
                award_badges(request.user, 'certificate', certificate_id)
        
        enrollment.save()
        
        # Find next lesson
        next_lesson = Lesson.objects.filter(
            course=lesson.course,
            order__gt=lesson.order,
            is_active=True,
            is_published=True
        ).order_by('order').first()
        
        return Response({
            'success': True,
            'message': 'Lesson marked as complete',
            'lesson_completed': True,
            'course_completed': course_completed,
            'course_progress': course_progress,
            'certificate_id': certificate_id,
            'next_lesson_id': next_lesson.id if next_lesson else None
        }, status=status.HTTP_200_OK)


# ==================== CERTIFICATES ====================

class MyCertificatesAPIView(generics.ListAPIView):
    """
    GET /api/v1/learning/certificates/
    
    List user's certificates.
    This replaces my_certificates() template view.
    """
    serializer_class = CertificateSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Certificate.objects.filter(
            user=self.request.user,
            status='issued'
        ).select_related('course').order_by('-issued_date')


class CertificateDetailAPIView(views.APIView):
    """
    GET /api/v1/learning/certificates/<cert_id>/
    GET /api/v1/learning/certificates/<cert_id>/download/
    
    View or download certificate.
    This replaces certificate_detail() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, cert_id):
        """Get certificate details or download PDF."""
        
        certificate = get_object_or_404(
            Certificate,
            id=cert_id,
            user=request.user,
            status='issued'
        )
        
        # Check if download is requested
        if request.query_params.get('download') == 'true':
            return self._download_certificate(certificate)
        
        # Return certificate details
        serializer = CertificateSerializer(certificate, context={'request': request})
        return Response({
            'success': True,
            'data': serializer.data
        }, status=status.HTTP_200_OK)
    
    def _download_certificate(self, certificate):
        """Generate and download certificate PDF."""
        
        # TODO: Implement PDF generation
        # For now, return simple response
        
        from django.http import JsonResponse
        return JsonResponse({
            'success': True,
            'message': 'Certificate PDF generation not yet implemented',
            'certificate_number': certificate.certificate_number
        })


# ==================== LEARNING PATHS ====================

class LearningPathListAPIView(generics.ListAPIView):
    """
    GET /api/v1/learning/paths/
    
    List all learning paths.
    This replaces learning_path_list() template view.
    """
    serializer_class = LearningPathSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        queryset = LearningPath.objects.filter(
            is_active=True,
            is_published=True
        ).select_related('category').prefetch_related('steps')
        
        # Filter by difficulty
        difficulty = self.request.query_params.get('difficulty')
        if difficulty:
            queryset = queryset.filter(difficulty=difficulty)
        
        # Filter by category
        category_id = self.request.query_params.get('category')
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        
        # Filter by featured
        if self.request.query_params.get('featured') == 'true':
            queryset = queryset.filter(is_featured=True)
        
        return queryset.order_by('-is_featured', 'name')


class LearningPathDetailAPIView(generics.RetrieveAPIView):
    """
    GET /api/v1/learning/paths/<path_id>/
    
    Get detailed learning path with steps.
    This replaces LearningPathDetailView template view.
    """
    serializer_class = LearningPathDetailSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        return LearningPath.objects.filter(
            is_active=True,
            is_published=True
        ).select_related('category').prefetch_related(
            Prefetch(
                'steps',
                queryset=LearningPathStep.objects.filter(is_active=True).order_by('order')
            )
        )


class LearningPathProgressAPIView(views.APIView):
    """
    GET /api/v1/learning/paths/<path_id>/progress/
    POST /api/v1/learning/paths/<path_id>/progress/
    
    Get or update user's learning path progress.
    This replaces UserLearningPathProgressView template view.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, path_id):
        """Get user's progress in learning path."""
        
        path = get_object_or_404(
            LearningPath,
            id=path_id,
            is_active=True,
            is_published=True
        )
        
        # Get or create progress
        progress, created = UserLearningPathProgress.objects.get_or_create(
            user=request.user,
            learning_path=path,
            defaults={'status': 'not_started'}
        )
        
        serializer = UserLearningPathProgressSerializer(progress, context={'request': request})
        
        return Response({
            'success': True,
            'data': serializer.data
        }, status=status.HTTP_200_OK)
    
    def post(self, request, path_id):
        """Start or update learning path progress."""
        
        path = get_object_or_404(
            LearningPath,
            id=path_id,
            is_active=True,
            is_published=True
        )
        
        action = request.data.get('action')  # 'start', 'next_step', 'complete'
        
        # Get or create progress
        progress, created = UserLearningPathProgress.objects.get_or_create(
            user=request.user,
            learning_path=path,
            defaults={
                'status': 'active',
                'started_at': timezone.now()
            }
        )
        
        if action == 'start':
            if progress.status == 'not_started':
                progress.status = 'active'
                progress.started_at = timezone.now()
                
                # Set first step as current
                first_step = path.steps.filter(is_active=True).order_by('order').first()
                if first_step:
                    progress.current_step = first_step
                
                progress.save()
                
                message = 'Learning path started'
            else:
                message = 'Learning path already started'
        
        elif action == 'next_step':
            # Move to next step
            if progress.current_step:
                next_step = path.steps.filter(
                    is_active=True,
                    order__gt=progress.current_step.order
                ).order_by('order').first()
                
                if next_step:
                    progress.current_step = next_step
                    progress.save()
                    message = 'Moved to next step'
                else:
                    # No more steps - complete the path
                    progress.status = 'completed'
                    progress.completed_at = timezone.now()
                    progress.save()
                    message = 'Learning path completed!'
            else:
                message = 'No current step set'
        
        elif action == 'complete':
            progress.status = 'completed'
            progress.completed_at = timezone.now()
            progress.progress_percentage = 100
            progress.save()
            
            # Award badge
            award_badges(request.user, 'learning_path', path_id)
            
            message = 'Learning path completed!'
        
        else:
            return Response({
                'success': False,
                'message': 'Invalid action. Must be "start", "next_step", or "complete"'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Recalculate progress percentage
        self._update_progress_percentage(progress)
        
        serializer = UserLearningPathProgressSerializer(progress, context={'request': request})
        
        return Response({
            'success': True,
            'message': message,
            'data': serializer.data
        }, status=status.HTTP_200_OK)
    
    def _update_progress_percentage(self, progress):
        """Calculate and update progress percentage."""
        
        path = progress.learning_path
        total_steps = path.steps.filter(is_active=True).count()
        
        if total_steps == 0:
            return
        
        # Count completed steps
        completed = 0
        for step in path.steps.filter(is_active=True):
            if step.step_type == 'topic' and step.topic:
                from learning.utils import is_topic_completed
                if is_topic_completed(progress.user, step.topic):
                    completed += 1
            elif step.step_type == 'course' and step.course:
                enrollment = UserCourseEnrollment.objects.filter(
                    user=progress.user,
                    course=step.course,
                    status='completed'
                ).exists()
                if enrollment:
                    completed += 1
        
        progress.progress_percentage = int((completed / total_steps) * 100)
        progress.save()


# ==================== TRAINING COMPLETION ====================

class TrainingCompleteAPIView(views.APIView):
    """
    POST /api/v1/learning/training/<training_id>/complete/
    
    Mark training as complete.
    This replaces mark_training_complete() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request, training_id):
        """Mark training as completed."""
        
        training = get_object_or_404(Training, id=training_id)
        
        # Create or get completion record
        completion, created = TrainingCompletion.objects.get_or_create(
            user=request.user,
            training=training,
            defaults={'completed_at': timezone.now()}
        )
        
        if created:
            # Award badge
            award_badges(request.user, 'training', training_id)
            
            # Send notification
            notify_user(
                request.user,
                f"Congratulations! You've completed {training.title}",
                'training_completion'
            )
            
            message = 'Training marked as complete'
        else:
            message = 'Training was already completed'
        
        return Response({
            'success': True,
            'message': message,
            'completed_at': completion.completed_at
        }, status=status.HTTP_200_OK if created else status.HTTP_200_OK)


# ==================== FAVORITES ====================

class FavoriteToggleAPIView(views.APIView):
    """
    POST /api/v1/learning/favorites/toggle/
    
    Toggle favorite status for an item.
    This replaces toggle_favorite() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Toggle favorite."""
        
        from learning.models import Favorite, LearningItem
        
        item_id = request.data.get('item_id')
        topic_id = request.data.get('topic_id')
        
        if item_id:
            item = get_object_or_404(LearningItem, id=item_id)
            favorite, created = Favorite.objects.get_or_create(
                user=request.user,
                learning_item=item
            )
        elif topic_id:
            topic = get_object_or_404(Topic, id=topic_id)
            favorite, created = Favorite.objects.get_or_create(
                user=request.user,
                topic=topic
            )
        else:
            return Response({
                'success': False,
                'message': 'Either item_id or topic_id is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not created:
            favorite.delete()
            return Response({
                'success': True,
                'action': 'removed',
                'message': 'Removed from favorites'
            }, status=status.HTTP_200_OK)
        
        return Response({
            'success': True,
            'action': 'added',
            'message': 'Added to favorites'
        }, status=status.HTTP_201_CREATED)

from learning.serializers import FavoriteSerializer

class FavoriteListAPIView(generics.ListAPIView):
    serializer_class = FavoriteSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Favorite.objects.filter(
            user=self.request.user
        ).select_related('learning_item', 'topic').order_by('-created_at')



# ==================== PAGINATION ====================

class StandardResultsSetPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


# ==================== CATEGORIES & SUBCATEGORIES ====================

class CategoryListView(generics.ListAPIView):
    """
    List all categories with subcategory count.
    
    GET /api/learning/categories/
    """
    queryset = Category.objects.filter(is_active=True).annotate(
        subcategory_count=Count('subcategories')
    ).order_by('order', 'name')
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    pagination_class = StandardResultsSetPagination


class CategoryDetailView(generics.RetrieveAPIView):
    """
    Get category details.
    
    GET /api/learning/categories/{id}/
    """
    queryset = Category.objects.filter(is_active=True)
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]


class CategorySubcategoriesView(generics.ListAPIView):
    """
    List all subcategories for a category.
    
    GET /api/learning/categories/{category_id}/subcategories/
    """
    serializer_class = SubCategorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        category_id = self.kwargs['category_id']
        return SubCategory.objects.filter(
            category_id=category_id,
            is_active=True
        ).annotate(
            topic_count=Count('topics')
        ).order_by('order', 'name')


class SubCategoryListView(generics.ListAPIView):
    """
    List all subcategories.
    
    GET /api/learning/subcategories/
    """
    queryset = SubCategory.objects.filter(is_active=True).select_related('category')
    serializer_class = SubCategorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['category']
    search_fields = ['name', 'description']


class SubCategoryDetailView(generics.RetrieveAPIView):
    """
    Get subcategory details.
    
    GET /api/learning/subcategories/{id}/
    """
    queryset = SubCategory.objects.filter(is_active=True).select_related('category')
    serializer_class = SubCategorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]


# ==================== TOPICS ====================

class TopicViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Topic CRUD operations.
    
    list: GET /api/learning/topics/
    retrieve: GET /api/learning/topics/{id}/
    create: POST /api/learning/topics/
    update: PUT /api/learning/topics/{id}/
    partial_update: PATCH /api/learning/topics/{id}/
    destroy: DELETE /api/learning/topics/{id}/
    """
    serializer_class = TopicSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['subcategory', 'is_active']
    search_fields = ['name', 'description']
    ordering_fields = ['order', 'name', 'created_at']
    ordering = ['order', 'name']
    
    def get_queryset(self):
        queryset = Topic.objects.select_related(
            'subcategory',
            'subcategory__category'
        ).prefetch_related('items')
        
        if not self.request.user.is_staff:
            queryset = queryset.filter(is_active=True, is_published=True)
        
        return queryset
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['user'] = self.request.user if self.request.user.is_authenticated else None
        return context


class TopicListView(generics.ListAPIView):
    """
    List topics with filtering and search.
    
    GET /api/learning/topics/
    """
    serializer_class = TopicSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['subcategory']
    search_fields = ['name', 'description']
    
    def get_queryset(self):
        queryset = Topic.objects.filter(
            is_active=True,
            is_published=True
        ).select_related('subcategory__category')
        
        # Add user progress if authenticated
        if self.request.user.is_authenticated:
            queryset = queryset.prefetch_related(
                Prefetch(
                    'items__learning_progress',
                    queryset=LearningProgress.objects.filter(user=self.request.user),
                    to_attr='user_progress'
                )
            )
        
        return queryset


class TopicDetailView(generics.RetrieveAPIView):
    """
    Get topic details with items.
    
    GET /api/learning/topics/{id}/
    """
    serializer_class = TopicSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        return Topic.objects.select_related(
            'subcategory__category'
        ).prefetch_related(
            'items',
            'items__media',
            'items__translations'
        )


class SubcategoryTopicsView(generics.ListAPIView):
    """
    List all topics for a subcategory.
    
    GET /api/learning/subcategories/{subcategory_id}/topics/
    """
    serializer_class = TopicSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        subcategory_id = self.kwargs['subcategory_id']
        return Topic.objects.filter(
            subcategory_id=subcategory_id,
            is_active=True,
            is_published=True
        ).order_by('order')


class TopicItemsView(generics.ListAPIView):
    """
    List all learning items for a topic.
    
    GET /api/learning/topics/{topic_id}/items/
    """
    serializer_class = LearningItemSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        topic_id = self.kwargs['topic_id']
        return LearningItem.objects.filter(
            topics__id=topic_id,
            is_active=True
        ).prefetch_related('media', 'translations')


class TopicStatusView(generics.RetrieveAPIView):
    """
    Get topic status for current user (completion, unlocked, etc).
    
    GET /api/learning/topics/{topic_id}/status/
    """
    permission_classes = [IsAuthenticated]
    
    def retrieve(self, request, topic_id):
        topic = get_object_or_404(Topic, id=topic_id)
        
        total_items = topic.items.count()
        completed_items = LearningProgress.objects.filter(
            user=request.user,
            learning_item__topics=topic,
            is_completed=True
        ).count()
        
        completion_percentage = (completed_items / total_items * 100) if total_items > 0 else 0
        
        return Response({
            'topic_id': str(topic.id),
            'topic_name': topic.name,
            'is_unlocked': topic.is_unlocked(request.user),
            'total_items': total_items,
            'completed_items': completed_items,
            'completion_percentage': round(completion_percentage, 2),
            'is_completed': completion_percentage == 100
        })


class CompleteTopicView(generics.GenericAPIView):
    """
    Mark topic as complete.
    
    POST /api/learning/topics/{topic_id}/complete/
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request, topic_id):
        topic = get_object_or_404(Topic, id=topic_id)
        
        # Check if all items are completed
        total_items = topic.items.count()
        completed_items = LearningProgress.objects.filter(
            user=request.user,
            learning_item__topics=topic,
            is_completed=True
        ).count()
        
        if completed_items < total_items:
            return Response(
                {'error': 'Not all items in this topic are completed'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Award XP and update profile
        profile = request.user.profile
        profile.xp += 50  # Topic completion bonus
        profile.save()
        
        return Response({
            'message': 'Topic completed successfully',
            'xp_earned': 50,
            'total_xp': profile.xp
        })


class UnlockTopicView(generics.GenericAPIView):
    """
    Unlock a topic (if premium or locked).
    
    POST /api/learning/topics/{topic_id}/unlock/
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request, topic_id):
        topic = get_object_or_404(Topic, id=topic_id)
        
        # Check if user has permission to unlock
        # This is where you'd implement your unlocking logic
        # (e.g., check if user has paid, has enough points, etc.)
        
        return Response({
            'message': 'Topic unlocked successfully',
            'topic_id': str(topic.id)
        })


# ==================== LEARNING ITEMS ====================

class LearningItemViewSet(viewsets.ModelViewSet):
    """
    ViewSet for LearningItem CRUD operations.
    """
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['content_type', 'topics']
    search_fields = ['tifinagh_text', 'latin_text', 'french_text', 'english_text']
    
    def get_queryset(self):
        queryset = LearningItem.objects.filter(is_active=True).prefetch_related(
            'topics',
            'media',
            'translations'
        )
        
        if self.request.user.is_authenticated:
            queryset = queryset.prefetch_related(
                Prefetch(
                    'learning_progress',
                    queryset=LearningProgress.objects.filter(user=self.request.user),
                    to_attr='user_progress'
                )
            )
        
        return queryset
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return LearningItemDetailSerializer
        return LearningItemSerializer


class LearningItemListView(generics.ListAPIView):
    """
    List learning items with filtering.
    
    GET /api/learning/items/
    """
    serializer_class = LearningItemSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['content_type']
    search_fields = ['tifinagh_text', 'latin_text']
    
    def get_queryset(self):
        return LearningItem.objects.filter(is_active=True)


class LearningItemDetailView(generics.RetrieveAPIView):
    """
    Get learning item details.
    
    GET /api/learning/items/{id}/
    """
    queryset = LearningItem.objects.filter(is_active=True).prefetch_related(
        'media',
        'translations',
        'drag_items',
        'dialect_variants'
    )
    serializer_class = LearningItemDetailSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]


class CompleteLearningItemView(generics.GenericAPIView):
    """
    Mark a learning item as complete.
    
    POST /api/learning/items/{item_id}/complete/
    Body: {
        "time_spent": 120,  // seconds
        "score": 100  // optional
    }
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request, item_id):
        item = get_object_or_404(LearningItem, id=item_id)
        time_spent = request.data.get('time_spent', 0)
        score = request.data.get('score', 100)
        
        progress, created = LearningProgress.objects.get_or_create(
            user=request.user,
            learning_item=item,
            defaults={
                'is_completed': True,
                'time_spent': time_spent,
                'score': score
            }
        )
        
        if not created:
            progress.is_completed = True
            progress.time_spent += time_spent
            progress.score = max(progress.score, score)
            progress.save()
        
        # Award XP
        profile = request.user.profile
        xp_earned = 10  # Base XP for item completion
        if score == 100:
            xp_earned += 5  # Bonus for perfect score
        
        profile.xp += xp_earned
        profile.save()
        
        return Response({
            'message': 'Item completed successfully',
            'xp_earned': xp_earned,
            'total_xp': profile.xp,
            'progress': LearningProgressSerializer(progress).data
        })


class LearningItemMediaView(generics.ListAPIView):
    """
    Get all media for a learning item.
    
    GET /api/learning/items/{item_id}/media/
    """
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def list(self, request, item_id):
        item = get_object_or_404(LearningItem, id=item_id)
        media = item.media.all()
        
        media_data = [{
            'id': str(m.id),
            'media_type': m.media_type,
            'file_url': request.build_absolute_uri(m.file.url) if m.file else None,
            'order': m.order
        } for m in media]
        
        return Response(media_data)


class LearningItemTranslationsView(generics.ListAPIView):
    """
    Get all translations for a learning item.
    
    GET /api/learning/items/{item_id}/translations/
    """
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def list(self, request, item_id):
        item = get_object_or_404(LearningItem, id=item_id)
        translations = item.translations.all()
        
        translation_data = [{
            'id': str(t.id),
            'language_code': t.language_code,
            'text': t.text,
            'phonetic': t.phonetic
        } for t in translations]
        
        return Response(translation_data)


# ==================== PRONUNCIATION & VOICE ====================

class ComparePronunciationView(generics.GenericAPIView):
    """
    Compare user's pronunciation with reference.
    
    POST /api/learning/items/{item_id}/pronunciation/compare/
    Body: {
        "audio_data": "base64_encoded_audio"
    }
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request, item_id):
        item = get_object_or_404(LearningItem, id=item_id)
        audio_data = request.data.get('audio_data')
        
        # Here you would implement actual pronunciation comparison
        # using speech recognition / comparison algorithms
        
        # For now, return mock data
        similarity_score = 85.5
        
        # Create pronunciation attempt record
        attempt = PronunciationAttempt.objects.create(
            user=request.user,
            learning_item=item,
            similarity_score=similarity_score
        )
        
        return Response({
            'similarity_score': similarity_score,
            'feedback': 'Good pronunciation!' if similarity_score > 80 else 'Keep practicing',
            'attempt_id': str(attempt.id)
        })


class TranscribePronunciationView(generics.GenericAPIView):
    """
    Transcribe user's audio to text.
    
    POST /api/learning/items/{item_id}/pronunciation/transcribe/
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request, item_id):
        # Implement transcription logic here
        return Response({
            'transcribed_text': 'Sample transcription',
            'confidence': 0.95
        })


class VoiceSubmissionView(generics.CreateAPIView):
    """
    Submit voice recording.
    
    POST /api/learning/items/{item_id}/voice-submit/
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request, item_id):
        item = get_object_or_404(LearningItem, id=item_id)
        
        submission = VoiceSubmission.objects.create(
            user=request.user,
            learning_item=item,
            audio_file=request.FILES.get('audio_file')
        )
        
        return Response({
            'submission_id': str(submission.id),
            'status': 'submitted'
        }, status=status.HTTP_201_CREATED)


class PronunciationAttemptListView(generics.ListAPIView):
    """
    List user's pronunciation attempts.
    
    GET /api/learning/pronunciation/attempts/
    """
    serializer_class = PronunciationAttemptSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        return PronunciationAttempt.objects.filter(
            user=self.request.user
        ).select_related('learning_item').order_by('-created_at')


# ==================== PROGRESS ====================

class LearningProgressViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Learning Progress.
    """
    serializer_class = LearningProgressSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return LearningProgress.objects.filter(
            user=self.request.user
        ).select_related('learning_item')


class MyProgressView(generics.ListAPIView):
    """
    Get current user's learning progress.
    
    GET /api/learning/progress/
    """
    serializer_class = LearningProgressSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        return LearningProgress.objects.filter(
            user=self.request.user
        ).select_related('learning_item').order_by('-updated_at')


class ProgressUpdateView(generics.RetrieveUpdateAPIView):
    """
    Update learning progress for an item.
    
    GET/PATCH /api/learning/progress/{item_id}/
    """
    serializer_class = LearningProgressSerializer
    permission_classes = [IsAuthenticated]
    
    def get_object(self):
        item_id = self.kwargs['item_id']
        progress, _ = LearningProgress.objects.get_or_create(
            user=self.request.user,
            learning_item_id=item_id
        )
        return progress


class ProgressSummaryView(generics.GenericAPIView):
    """
    Get progress summary for user.
    
    GET /api/learning/progress/summary/
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        
        total_items = LearningProgress.objects.filter(user=user).count()
        completed_items = LearningProgress.objects.filter(
            user=user,
            is_completed=True
        ).count()
        
        total_time = LearningProgress.objects.filter(user=user).aggregate(
            total=Sum('time_spent')
        )['total'] or 0
        
        avg_score = LearningProgress.objects.filter(user=user).aggregate(
            avg=Avg('score')
        )['avg'] or 0
        
        return Response({
            'total_items_started': total_items,
            'completed_items': completed_items,
            'completion_rate': (completed_items / total_items * 100) if total_items > 0 else 0,
            'total_time_spent_minutes': total_time // 60,
            'average_score': round(avg_score, 2)
        })


class RecentProgressView(generics.ListAPIView):
    """
    Get recent learning activity.
    
    GET /api/learning/progress/recent/
    """
    serializer_class = LearningProgressSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return LearningProgress.objects.filter(
            user=self.request.user,
            updated_at__gte=timezone.now() - timedelta(days=7)
        ).select_related('learning_item').order_by('-updated_at')[:20]


class ProgressStatsView(generics.GenericAPIView):
    """
    Get detailed progress statistics.
    
    GET /api/learning/progress/stats/
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        
        # Calculate various stats
        today = timezone.now().date()
        week_ago = today - timedelta(days=7)
        month_ago = today - timedelta(days=30)
        
        stats = {
            'today': {
                'items_completed': LearningProgress.objects.filter(
                    user=user,
                    updated_at__date=today,
                    is_completed=True
                ).count()
            },
            'this_week': {
                'items_completed': LearningProgress.objects.filter(
                    user=user,
                    updated_at__date__gte=week_ago,
                    is_completed=True
                ).count()
            },
            'this_month': {
                'items_completed': LearningProgress.objects.filter(
                    user=user,
                    updated_at__date__gte=month_ago,
                    is_completed=True
                ).count()
            },
            'all_time': {
                'total_items': LearningProgress.objects.filter(user=user).count(),
                'completed_items': LearningProgress.objects.filter(
                    user=user,
                    is_completed=True
                ).count()
            }
        }
        
        return Response(stats)


# ==================== FAVORITES ====================

class FavoriteViewSet(viewsets.ModelViewSet):
    """ViewSet for Favorites."""
    serializer_class = FavoriteSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Favorite.objects.filter(
            user=self.request.user
        ).select_related('learning_item')


class FavoriteListView(generics.ListAPIView):
    """
    List user's favorites.
    
    GET /api/learning/favorites/
    """
    serializer_class = FavoriteSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        return Favorite.objects.filter(
            user=self.request.user
        ).select_related('learning_item').order_by('-created_at')


class FavoriteToggleView(generics.GenericAPIView):
    """
    Toggle favorite status for an item.
    
    POST /api/learning/favorites/toggle/
    Body: {
        "item_id": "uuid"
    }
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        item_id = request.data.get('item_id')
        item = get_object_or_404(LearningItem, id=item_id)
        
        favorite, created = Favorite.objects.get_or_create(
            user=request.user,
            learning_item=item
        )
        
        if not created:
            favorite.delete()
            return Response({
                'status': 'removed',
                'is_favorite': False
            })
        
        return Response({
            'status': 'added',
            'is_favorite': True
        }, status=status.HTTP_201_CREATED)


class FavoriteDetailView(generics.DestroyAPIView):
    """
    Remove favorite.
    
    DELETE /api/learning/favorites/{item_id}/
    """
    permission_classes = [IsAuthenticated]
    
    def get_object(self):
        item_id = self.kwargs['item_id']
        return get_object_or_404(
            Favorite,
            user=self.request.user,
            learning_item_id=item_id
        )



# ==================== MISSING: BulkProgressUpdateView ====================

class BulkProgressUpdateView(views.APIView):
    """
    POST /api/v1/learning/progress/bulk-update/
    
    Update progress for multiple items in a single request.
    """
    permission_classes = [IsAuthenticated, CanModifyOwnProgress]
    
    def post(self, request):
        """
        Bulk update progress for multiple items.
        
        Request body:
        {
            "updates": [
                {
                    "learning_item_id": "uuid",
                    "progress": 100,
                    "is_completed": true
                },
                ...
            ]
        }
        """
        updates = request.data.get('updates', [])
        
        # Validate input
        serializer = BulkProgressUpdateSerializer(data=updates, many=True)
        if not serializer.is_valid():
            return Response({
                'success': False,
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Process bulk update
            results = ProgressService.bulk_update_progress(
                request.user,
                serializer.validated_data
            )
            
            # Serialize response
            response_serializer = BulkProgressResponseSerializer({
                **results,
                'total_processed': len(updates)
            })
            
            return Response({
                'success': True,
                'data': response_serializer.data
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Bulk update failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==================== MISSING: CourseAnalyticsView ====================

class CourseAnalyticsView(views.APIView):
    """
    GET /api/v1/learning/courses/<course_id>/analytics/
    
    Get detailed analytics for a course (instructors/admins only).
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, course_id):
        """Get course analytics."""
        course = get_object_or_404(Course, id=course_id)
        
        # Check permission (instructor or admin)
        if not (request.user.is_staff or course.instructor == request.user):
            return Response({
                'success': False,
                'message': 'Permission denied'
            }, status=status.HTTP_403_FORBIDDEN)
        
        try:
            analytics = AnalyticsService.get_course_analytics(course)
            
            return Response({
                'success': True,
                'data': analytics
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Failed to get analytics: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==================== MISSING: LearningPathEnrollmentView ====================

class LearningPathEnrollmentView(views.APIView):
    """
    POST /api/v1/learning/paths/<path_id>/enroll/
    
    Enroll in a learning path.
    """
    permission_classes = [IsAuthenticated, CanAccessLearningPath]
    
    def post(self, request, path_id):
        """Enroll user in learning path."""
        learning_path = get_object_or_404(LearningPath, id=path_id)
        
        # Check permission
        self.check_object_permissions(request, learning_path)
        
        try:
            # Check if already enrolled
            existing = UserLearningPathProgress.objects.filter(
                user=request.user,
                learning_path=learning_path
            ).first()
            
            if existing and existing.status == 'active':
                return Response({
                    'success': False,
                    'message': 'Already enrolled in this learning path'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Create or reactivate enrollment
            if existing:
                existing.status = 'active'
                existing.started_at = timezone.now()
                existing.save()
                progress = existing
            else:
                # Get first step
                first_step = learning_path.steps.filter(
                    is_active=True
                ).order_by('order').first()
                
                progress = UserLearningPathProgress.objects.create(
                    user=request.user,
                    learning_path=learning_path,
                    current_step=first_step,
                    status='active',
                    started_at=timezone.now()
                )
            
            serializer = LearningPathProgressDetailSerializer(
                progress,
                context={'request': request}
            )
            
            return Response({
                'success': True,
                'message': 'Successfully enrolled in learning path',
                'data': serializer.data
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Enrollment failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==================== MISSING: CertificateGenerationView ====================

class CertificateGenerationView(views.APIView):
    """
    POST /api/v1/learning/certificates/generate/
    
    Generate a certificate for a completed course.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """
        Generate certificate.
        
        Request body:
        {
            "course_id": "uuid"
        }
        """
        course_id = request.data.get('course_id')
        
        if not course_id:
            return Response({
                'success': False,
                'message': 'course_id is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        course = get_object_or_404(Course, id=course_id)
        
        # Check permission
        if not CanGenerateCertificate().has_object_permission(request, self, course):
            return Response({
                'success': False,
                'message': 'Course not completed or certificate not available'
            }, status=status.HTTP_403_FORBIDDEN)
        
        try:
            certificate = CertificateService.generate_certificate(
                request.user,
                course
            )
            
            serializer = CertificateDetailSerializer(
                certificate,
                context={'request': request}
            )
            
            return Response({
                'success': True,
                'message': 'Certificate generated successfully',
                'data': serializer.data
            }, status=status.HTTP_201_CREATED)
            
        except ValidationError as e:
            return Response({
                'success': False,
                'message': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Certificate generation failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==================== MISSING: CertificateVerificationView ====================

class CertificateVerificationView(views.APIView):
    """
    GET /api/v1/learning/certificates/verify/<certificate_number>/
    
    Verify certificate authenticity (public endpoint).
    """
    permission_classes = []  # Public endpoint
    
    def get(self, request, certificate_number):
        """Verify certificate by number."""
        is_valid, certificate = CertificateService.verify_certificate(
            certificate_number
        )
        
        if not is_valid:
            return Response({
                'success': False,
                'valid': False,
                'message': 'Certificate not found or has been revoked'
            }, status=status.HTTP_404_NOT_FOUND)
        
        return Response({
            'success': True,
            'valid': True,
            'data': {
                'certificate_number': certificate.certificate_number,
                'user_name': certificate.user.get_full_name(),
                'course_title': certificate.course.title,
                'issued_date': certificate.issued_date,
                'status': certificate.status
            }
        }, status=status.HTTP_200_OK)


# ==================== MISSING: RecommendationEngineView ====================

class RecommendationEngineView(views.APIView):
    """
    GET /api/v1/learning/recommendations/
    
    Get personalized learning recommendations.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get personalized recommendations."""
        # Get query parameters
        recommendation_type = request.query_params.get('type', 'all')
        limit = int(request.query_params.get('limit', 10))
        
        try:
            recommendations = RecommendationService.get_recommendations(
                request.user,
                recommendation_type=recommendation_type,
                limit=limit
            )
            
            serializer = RecommendationSerializer(
                recommendations,
                many=True
            )
            
            return Response({
                'success': True,
                'data': serializer.data
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Failed to get recommendations: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==================== MISSING: ProgressExportView ====================

class ProgressExportView(views.APIView):
    """
    GET /api/v1/learning/progress/export/
    
    Export user progress data (CSV or JSON).
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Export progress data."""
        export_format = request.query_params.get('format', 'json')
        
        if export_format not in ['json', 'csv']:
            return Response({
                'success': False,
                'message': 'Invalid format. Use "json" or "csv"'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Get all user progress
            progress_data = ProgressService.export_user_progress(
                request.user,
                export_format
            )
            
            if export_format == 'csv':
                from django.http import HttpResponse
                
                response = HttpResponse(
                    progress_data,
                    content_type='text/csv'
                )
                response['Content-Disposition'] = (
                    f'attachment; filename="progress_{request.user.id}.csv"'
                )
                return response
            
            # JSON format
            return Response({
                'success': True,
                'data': progress_data
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Export failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==================== MISSING: UserProgressAnalyticsView ====================

class UserProgressAnalyticsView(views.APIView):
    """
    GET /api/v1/learning/progress/analytics/
    
    Get detailed analytics for user's progress.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get user progress analytics."""
        try:
            analytics = AnalyticsService.get_user_analytics(request.user)
            
            serializer = ProgressAnalyticsSerializer(analytics)
            
            return Response({
                'success': True,
                'data': serializer.data
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Failed to get analytics: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==================== MISSING: LearningPathProgressUpdateView ====================

class LearningPathProgressUpdateView(views.APIView):
    """
    POST /api/v1/learning/paths/<path_id>/progress/update/
    
    Update progress in learning path (move to next step).
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request, path_id):
        """
        Update learning path progress.
        
        Request body:
        {
            "action": "next_step" | "complete_step" | "skip_step"
        }
        """
        learning_path = get_object_or_404(LearningPath, id=path_id)
        action = request.data.get('action', 'next_step')
        
        # Get user's progress
        progress = get_object_or_404(
            UserLearningPathProgress,
            user=request.user,
            learning_path=learning_path
        )
        
        try:
            if action == 'next_step':
                # Move to next step
                if progress.current_step:
                    next_step = learning_path.steps.filter(
                        is_active=True,
                        order__gt=progress.current_step.order
                    ).order_by('order').first()
                    
                    if next_step:
                        progress.current_step = next_step
                        progress.save()
                    else:
                        # No more steps - complete the path
                        progress.status = 'completed'
                        progress.completed_at = timezone.now()
                        progress.progress_percentage = 100
                        progress.save()
            
            elif action == 'complete_step':
                # Mark current step as complete and move to next
                # (Step completion is tracked separately)
                pass
            
            elif action == 'skip_step':
                # Skip optional step
                if progress.current_step and progress.current_step.is_optional:
                    next_step = learning_path.steps.filter(
                        is_active=True,
                        order__gt=progress.current_step.order
                    ).order_by('order').first()
                    
                    if next_step:
                        progress.current_step = next_step
                        progress.save()
            
            # Recalculate progress percentage
            # (Implementation in ProgressService)
            
            serializer = LearningPathProgressDetailSerializer(
                progress,
                context={'request': request}
            )
            
            return Response({
                'success': True,
                'message': f'Progress updated: {action}',
                'data': serializer.data
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Failed to update progress: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==================== MISSING: EnrollmentDetailsView ====================

class EnrollmentDetailsView(generics.RetrieveAPIView):
    """
    GET /api/v1/learning/enrollments/<enrollment_id>/
    
    Get detailed enrollment information.
    """
    serializer_class = CourseEnrollmentDetailSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return UserCourseEnrollment.objects.filter(
            user=self.request.user
        ).select_related('course', 'user')


# ==================== MISSING: CompleteCourseView ====================

class CompleteCourseView(views.APIView):
    """
    POST /api/v1/learning/courses/<course_id>/complete/
    
    Mark course as complete and generate certificate if eligible.
    """
    permission_classes = [IsAuthenticated, IsEnrolledInCourse]
    
    def post(self, request, course_id):
        """Mark course as complete."""
        course = get_object_or_404(Course, id=course_id)
        
        # Check enrollment
        enrollment = get_object_or_404(
            UserCourseEnrollment,
            user=request.user,
            course=course,
            status='active'
        )
        
        try:
            # Check if all lessons are completed
            total_lessons = course.lessons.filter(
                is_active=True,
                is_published=True
            ).count()
            
            completed_lessons = UserLessonProgress.objects.filter(
                user=request.user,
                lesson__course=course,
                is_completed=True
            ).count()
            
            if completed_lessons < total_lessons:
                return Response({
                    'success': False,
                    'message': f'Must complete all lessons ({completed_lessons}/{total_lessons})'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Mark as completed
            enrollment.status = 'completed'
            enrollment.completed_at = timezone.now()
            enrollment.progress_percentage = 100
            enrollment.save()
            
            # Generate certificate if available
            certificate = None
            if course.certificate_available:
                certificate = CertificateService.generate_certificate(
                    request.user,
                    course
                )
            
            serializer = CourseEnrollmentDetailSerializer(
                enrollment,
                context={'request': request}
            )
            
            return Response({
                'success': True,
                'message': 'Course completed successfully',
                'data': serializer.data,
                'certificate_generated': certificate is not None
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Failed to complete course: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)