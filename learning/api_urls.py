# learning/api_urls.py - COMPLETE URL CONFIGURATION

"""
Complete API URL Configuration for Learning App
==============================================
All endpoints properly mapped with permissions.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .api_views import (
    # Home & Navigation
    LearningHomeAPIView,
    LearningSessionAPIView,
    LearningSessionProgressAPIView,
    ContinueLearningAPIView,
    SubcategoryTopicsDetailAPIView,
    LearningDashboardAPIView,
    
    # Categories & Topics
    CategoryListView,
    CategoryDetailView,
    SubCategoryListView,
    SubCategoryDetailView,
    TopicListView,
    TopicDetailView,
    SubcategoryTopicsView,
    TopicItemsView,
    
    # Learning Items
    LearningItemListView,
    LearningItemDetailView,
    
    # Audio & Pronunciation
    PronunciationCompareAPIView,
    PronunciationSubmitAPIView,
    AudioTranscriptionAPIView,
    LanguagePreferenceAPIView,
    WhisperStatusAPIView,
    
    # Courses
    CourseListAPIView,
    CourseDetailAPIView,
    EnrollCourseAPIView,
    MyCoursesAPIView,
    CourseAnalyticsView,
    CompleteCourseView,
    
    # Lessons
    LessonDetailAPIView,
    LessonCompleteAPIView,
    CourseLessonsView,
    
    # Progress
    MyProgressView,
    ProgressUpdateView,
    BulkProgressUpdateView,
    UserProgressAnalyticsView,
    ProgressExportView,
    
    # Favorites
    FavoriteListAPIView,
    FavoriteToggleAPIView,
    
    # Certificates
    MyCertificatesAPIView,
    CertificateDetailAPIView,
    CertificateGenerationView,
    CertificateVerificationView,
    
    # Learning Paths
    LearningPathListAPIView,
    LearningPathDetailAPIView,
    LearningPathProgressAPIView,
    LearningPathEnrollmentView,
    LearningPathProgressUpdateView,
    
    # Training
    TrainingCompleteAPIView,
    
    # Recommendations
    RecommendationEngineView,
    
    # Enrollments
    EnrollmentDetailsView,
)

app_name = 'learning_api'

# Router for ViewSets (if any are added later)
router = DefaultRouter()

urlpatterns = [
    # Router URLs
    path('', include(router.urls)),
    
    # ==================== HOME & NAVIGATION ====================
    
    path('home/',
         LearningHomeAPIView.as_view(),
         name='learning-home'),
    
    path('session/<int:topic_id>/',
         LearningSessionAPIView.as_view(),
         name='learning-session'),
    
    path('session/<int:topic_id>/progress/',
         LearningSessionProgressAPIView.as_view(),
         name='learning-session-progress'),
    
    path('continue/',
         ContinueLearningAPIView.as_view(),
         name='continue-learning'),
    
    path('subcategory/<int:subcategory_id>/topics/',
         SubcategoryTopicsDetailAPIView.as_view(),
         name='subcategory-topics'),
    
    path('dashboard/',
         LearningDashboardAPIView.as_view(),
         name='learning-dashboard'),
    
    # ==================== CATEGORIES & TOPICS ====================
    
    path('categories/',
         CategoryListView.as_view(),
         name='category-list'),
    
    path('categories/<int:pk>/',
         CategoryDetailView.as_view(),
         name='category-detail'),
    
    path('categories/<int:category_id>/subcategories/',
         SubCategoryListView.as_view(),
         name='subcategory-list'),
    
    path('subcategories/<int:pk>/',
         SubCategoryDetailView.as_view(),
         name='subcategory-detail'),
    
    path('topics/',
         TopicListView.as_view(),
         name='topic-list'),
    
    path('topics/<int:pk>/',
         TopicDetailView.as_view(),
         name='topic-detail'),
    
    path('subcategories/<int:subcategory_id>/topics/',
         SubcategoryTopicsView.as_view(),
         name='subcategory-topics-list'),
    
    path('topics/<int:topic_id>/items/',
         TopicItemsView.as_view(),
         name='topic-items'),
    
    # ==================== LEARNING ITEMS ====================
    
    path('items/',
         LearningItemListView.as_view(),
         name='item-list'),
    
    path('items/<uuid:pk>/',
         LearningItemDetailView.as_view(),
         name='item-detail'),
    
    # ==================== AUDIO & PRONUNCIATION ====================
    
    path('pronunciation/compare/',
         PronunciationCompareAPIView.as_view(),
         name='pronunciation-compare'),
    
    path('pronunciation/submit/',
         PronunciationSubmitAPIView.as_view(),
         name='pronunciation-submit'),
    
    path('transcribe/',
         AudioTranscriptionAPIView.as_view(),
         name='audio-transcribe'),
    
    path('preferences/language/',
         LanguagePreferenceAPIView.as_view(),
         name='language-preference'),
    
    path('whisper/status/',
         WhisperStatusAPIView.as_view(),
         name='whisper-status'),
    
    # ==================== COURSES ====================
    
    path('courses/',
         CourseListAPIView.as_view(),
         name='course-list'),
    
    path('courses/<slug:slug>/',
         CourseDetailAPIView.as_view(),
         name='course-detail'),
    
    path('courses/<slug:slug>/enroll/',
         EnrollCourseAPIView.as_view(),
         name='course-enroll'),
    
    path('courses/<uuid:course_id>/analytics/',
         CourseAnalyticsView.as_view(),
         name='course-analytics'),
    
    path('courses/<uuid:course_id>/complete/',
         CompleteCourseView.as_view(),
         name='course-complete'),
    
    path('courses/<int:course_id>/lessons/',
         CourseLessonsView.as_view(),
         name='course-lessons'),
    
    path('courses/my-courses/',
         MyCoursesAPIView.as_view(),
         name='my-courses'),
    
    # ==================== LESSONS ====================
    
    path('lessons/<uuid:lesson_id>/',
         LessonDetailAPIView.as_view(),
         name='lesson-detail'),
    
    path('lessons/<uuid:lesson_id>/complete/',
         LessonCompleteAPIView.as_view(),
         name='lesson-complete'),
    
    # ==================== PROGRESS ====================
    
    path('progress/',
         MyProgressView.as_view(),
         name='my-progress'),
    
    path('progress/<uuid:item_id>/',
         ProgressUpdateView.as_view(),
         name='progress-update'),
    
    path('progress/bulk-update/',
         BulkProgressUpdateView.as_view(),
         name='progress-bulk-update'),
    
    path('progress/analytics/',
         UserProgressAnalyticsView.as_view(),
         name='progress-analytics'),
    
    path('progress/export/',
         ProgressExportView.as_view(),
         name='progress-export'),
    
    # ==================== FAVORITES ====================
    
    path('favorites/',
         FavoriteListAPIView.as_view(),
         name='favorite-list'),
    
    path('favorites/toggle/',
         FavoriteToggleAPIView.as_view(),
         name='favorite-toggle'),
    
    # ==================== CERTIFICATES ====================
    
    path('certificates/',
         MyCertificatesAPIView.as_view(),
         name='my-certificates'),
    
    path('certificates/<uuid:cert_id>/',
         CertificateDetailAPIView.as_view(),
         name='certificate-detail'),
    
    path('certificates/generate/',
         CertificateGenerationView.as_view(),
         name='certificate-generate'),
    
    path('certificates/verify/<str:certificate_number>/',
         CertificateVerificationView.as_view(),
         name='certificate-verify'),
    
    # ==================== LEARNING PATHS ====================
    
    path('paths/',
         LearningPathListAPIView.as_view(),
         name='learning-path-list'),
    
    path('paths/<uuid:path_id>/',
         LearningPathDetailAPIView.as_view(),
         name='learning-path-detail'),
    
    path('paths/<uuid:path_id>/progress/',
         LearningPathProgressAPIView.as_view(),
         name='learning-path-progress'),
    
    path('paths/<uuid:path_id>/enroll/',
         LearningPathEnrollmentView.as_view(),
         name='learning-path-enroll'),
    
    path('paths/<uuid:path_id>/progress/update/',
         LearningPathProgressUpdateView.as_view(),
         name='learning-path-progress-update'),
    
    # ==================== ENROLLMENTS ====================
    
    path('enrollments/<uuid:pk>/',
         EnrollmentDetailsView.as_view(),
         name='enrollment-details'),
    
    # ==================== TRAINING ====================
    
    path('training/<uuid:training_id>/complete/',
         TrainingCompleteAPIView.as_view(),
         name='training-complete'),
    
    # ==================== RECOMMENDATIONS ====================
    
    path('recommendations/',
         RecommendationEngineView.as_view(),
         name='recommendations'),
]


# ==================== URL ENDPOINT SUMMARY ====================
"""
COMPLETE URL STRUCTURE (40+ endpoints):
========================================

HOME & NAVIGATION (6 endpoints):
  GET     /api/v1/learning/home/
  GET     /api/v1/learning/session/<topic_id>/
  POST    /api/v1/learning/session/<topic_id>/progress/
  GET     /api/v1/learning/continue/
  GET     /api/v1/learning/subcategory/<id>/topics/
  GET     /api/v1/learning/dashboard/

CATEGORIES & TOPICS (8 endpoints):
  GET     /api/v1/learning/categories/
  GET     /api/v1/learning/categories/<id>/
  GET     /api/v1/learning/categories/<id>/subcategories/
  GET     /api/v1/learning/subcategories/<id>/
  GET     /api/v1/learning/topics/
  GET     /api/v1/learning/topics/<id>/
  GET     /api/v1/learning/subcategories/<id>/topics/
  GET     /api/v1/learning/topics/<id>/items/

LEARNING ITEMS (2 endpoints):
  GET     /api/v1/learning/items/
  GET     /api/v1/learning/items/<id>/

AUDIO & PRONUNCIATION (5 endpoints):
  POST    /api/v1/learning/pronunciation/compare/
  POST    /api/v1/learning/pronunciation/submit/
  POST    /api/v1/learning/transcribe/
  GET/POST /api/v1/learning/preferences/language/
  GET     /api/v1/learning/whisper/status/

COURSES (7 endpoints):
  GET     /api/v1/learning/courses/
  GET     /api/v1/learning/courses/<slug>/
  POST    /api/v1/learning/courses/<slug>/enroll/
  GET     /api/v1/learning/courses/<id>/analytics/
  POST    /api/v1/learning/courses/<id>/complete/
  GET     /api/v1/learning/courses/<id>/lessons/
  GET     /api/v1/learning/courses/my-courses/

LESSONS (2 endpoints):
  GET     /api/v1/learning/lessons/<id>/
  POST    /api/v1/learning/lessons/<id>/complete/

PROGRESS (5 endpoints):
  GET     /api/v1/learning/progress/
  POST    /api/v1/learning/progress/<item_id>/
  POST    /api/v1/learning/progress/bulk-update/
  GET     /api/v1/learning/progress/analytics/
  GET     /api/v1/learning/progress/export/

FAVORITES (2 endpoints):
  GET     /api/v1/learning/favorites/
  POST    /api/v1/learning/favorites/toggle/

CERTIFICATES (4 endpoints):
  GET     /api/v1/learning/certificates/
  GET     /api/v1/learning/certificates/<id>/
  POST    /api/v1/learning/certificates/generate/
  GET     /api/v1/learning/certificates/verify/<number>/

LEARNING PATHS (5 endpoints):
  GET     /api/v1/learning/paths/
  GET     /api/v1/learning/paths/<id>/
  GET     /api/v1/learning/paths/<id>/progress/
  POST    /api/v1/learning/paths/<id>/enroll/
  POST    /api/v1/learning/paths/<id>/progress/update/

ENROLLMENTS (1 endpoint):
  GET     /api/v1/learning/enrollments/<id>/

TRAINING (1 endpoint):
  POST    /api/v1/learning/training/<id>/complete/

RECOMMENDATIONS (1 endpoint):
  GET     /api/v1/learning/recommendations/

TOTAL: 48 API ENDPOINTS

==================== PERMISSION MATRIX ====================

Public (no auth required):
  - GET /certificates/verify/<number>/

Authenticated (any logged-in user):
  - Most GET endpoints for browsing content
  - Progress tracking endpoints
  - Favorites
  - Enrollments
  - Recommendations

Enrolled Users (must be enrolled in course):
  - Course content access
  - Lesson completion
  - Certificate generation

Instructors/Staff:
  - Course analytics
  - Content management

Staff Only:
  - Content moderation
  - User management
"""