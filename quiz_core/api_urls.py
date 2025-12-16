# quiz_core/api_urls.py
"""
Complete API URL Configuration for Quiz Core
Enterprise-level REST API endpoints
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

# Import all viewsets and views
from .api_views import (
    # Part 1 - Questions & Categories
    TagViewSet,
    CategoryViewSet,
    SubCategoryViewSet,
    QuestionViewSet,
    AnalyticsDashboardAPIView,
    
    # Part 2 - Pools, Import/Export, Reviews
    QuestionPoolViewSet,
    ImportQuestionsAPIView,
    ImportStatusAPIView,
    ImportHistoryAPIView,
    ExportQuestionsAPIView,
    QuestionReviewViewSet,
    ReviewCommentAPIView,
    PerformanceTrendsAPIView,
    QualityReportAPIView,
    DifficultyReportAPIView,
    CategoryListAPIView,
    SubCategoryListAPIView,
    # Part 3 - Forum & Notifications
    ForumCategoryViewSet,
    ThreadViewSet,
    PostViewSet,
    NotificationViewSet,
    QuestionFeedbackViewSet,
    ForumHomeAPIView,
    RecalculateAllAnalyticsAPIView,
    ExportAnalyticsCSVAPIView,
    
    # Part 4 - Access Logs & Advanced Features
    QuestionAccessLogViewSet,
    QuestionCollaborationViewSet,
    AdvancedQuestionSearchAPIView,
    AnswerPatternAPIView,
    BulkQuestionOperationsAPIView,
    QuestionStatisticsAPIView,
    QuestionSuggestionsAPIView,
    HealthCheckAPIView,
)

app_name = 'quiz_core_api'

# ==================== ROUTER CONFIGURATION ====================

router = DefaultRouter()

# Core Resources
router.register(r'tags', TagViewSet, basename='tag')
router.register(r'categories', CategoryViewSet, basename='category')
router.register(r'subcategories', SubCategoryViewSet, basename='subcategory')
router.register(r'questions', QuestionViewSet, basename='question')

# Question Pools
router.register(r'pools', QuestionPoolViewSet, basename='pool')

# Reviews & Collaboration
router.register(r'reviews', QuestionReviewViewSet, basename='review')
router.register(r'collaborations', QuestionCollaborationViewSet, basename='collaboration')

# Forum
router.register(r'forum/categories', ForumCategoryViewSet, basename='forum-category')
router.register(r'forum/threads', ThreadViewSet, basename='thread')
router.register(r'forum/posts', PostViewSet, basename='post')

# Notifications
router.register(r'notifications', NotificationViewSet, basename='notification')

# Feedback
router.register(r'feedback', QuestionFeedbackViewSet, basename='feedback')

# Access Logs
router.register(r'access-logs', QuestionAccessLogViewSet, basename='access-log')


# ==================== URL PATTERNS ====================

urlpatterns = [
    # ==================== CORE ENDPOINTS ====================
    
    # Health Check
    path('health/', HealthCheckAPIView.as_view(), name='health-check'),
    
    
    # ==================== ANALYTICS ====================
    
    # Main Dashboard
    path('analytics/dashboard/', 
         AnalyticsDashboardAPIView.as_view(), 
         name='analytics-dashboard'),
    
    # Performance Trends
    path('analytics/trends/', 
         PerformanceTrendsAPIView.as_view(), 
         name='analytics-trends'),
    
    # Reports
    path('analytics/quality-report/', 
         QualityReportAPIView.as_view(), 
         name='quality-report'),
    
    path('analytics/difficulty-report/', 
         DifficultyReportAPIView.as_view(), 
         name='difficulty-report'),
    
    # Answer Patterns
    path('analytics/answer-patterns/<uuid:question_id>/', 
         AnswerPatternAPIView.as_view(), 
         name='answer-patterns'),
    
    # Recalculate All
    path('analytics/recalculate-all/', 
         RecalculateAllAnalyticsAPIView.as_view(), 
         name='recalculate-all-analytics'),
    
    # Export Analytics
    path('analytics/export-csv/', 
         ExportAnalyticsCSVAPIView.as_view(), 
         name='export-analytics-csv'),
    
    
    # ==================== IMPORT/EXPORT ====================
    
    # Import
    path('import/', 
         ImportQuestionsAPIView.as_view(), 
         name='import-questions'),
    
    path('import/<uuid:import_id>/status/', 
         ImportStatusAPIView.as_view(), 
         name='import-status'),
    
    path('import/history/', 
         ImportHistoryAPIView.as_view(), 
         name='import-history'),
    
    # Export
    path('export/', 
         ExportQuestionsAPIView.as_view(), 
         name='export-questions'),
    
    
    # ==================== REVIEWS ====================
    
    # Review Comments
    path('reviews/comments/<int:comment_id>/resolve/', 
         ReviewCommentAPIView.as_view(), 
         name='review-comment-resolve'),
    
    
    # ==================== FORUM ====================
    
    # Forum Home
    path('forum/', 
         ForumHomeAPIView.as_view(), 
         name='forum-home'),
    
    
    # ==================== ADVANCED FEATURES ====================
    
    # Advanced Search
    path('questions/advanced-search/', 
         AdvancedQuestionSearchAPIView.as_view(), 
         name='advanced-search'),
    
    # Bulk Operations
    path('questions/bulk-operations/', 
         BulkQuestionOperationsAPIView.as_view(), 
         name='bulk-operations'),
    
    # Suggestions
    path('questions/suggestions/', 
         QuestionSuggestionsAPIView.as_view(), 
         name='question-suggestions'),
    
    # Statistics
    path('statistics/', 
         QuestionStatisticsAPIView.as_view(), 
         name='statistics'),
    
    
    # ==================== ROUTER URLs ====================
    
    # Include all router URLs
    path('', include(router.urls)),
]


# ==================== ENDPOINT DOCUMENTATION ====================

"""
COMPLETE API ENDPOINT REFERENCE
===============================

BASE URL: /api/v1/quiz-core/

---

## CORE RESOURCES

### Tags
- GET    /tags/                          - List all tags
- POST   /tags/                          - Create tag
- GET    /tags/<id>/                     - Get tag detail
- PUT    /tags/<id>/                     - Update tag
- DELETE /tags/<id>/                     - Delete tag

### Categories
- GET    /categories/                    - List all categories
- POST   /categories/                    - Create category
- GET    /categories/<id>/               - Get category detail
- PUT    /categories/<id>/               - Update category
- DELETE /categories/<id>/               - Delete category
- GET    /categories/<id>/analytics/     - Get category analytics

### Subcategories
- GET    /subcategories/                 - List all subcategories
- POST   /subcategories/                 - Create subcategory
- GET    /subcategories/<id>/            - Get subcategory detail
- PUT    /subcategories/<id>/            - Update subcategory
- DELETE /subcategories/<id>/            - Delete subcategory

---

## QUESTIONS (12 endpoints)

- GET    /questions/                     - List questions (with filters)
- POST   /questions/                     - Create question with choices
- GET    /questions/<id>/                - Get question detail
- PUT    /questions/<id>/                - Update question
- DELETE /questions/<id>/                - Delete question
- POST   /questions/<id>/duplicate/      - Duplicate question
- GET    /questions/<id>/preview/        - Preview question (student view)
- POST   /questions/<id>/feedback/       - Submit feedback
- GET    /questions/<id>/stats/          - Get quick stats
- POST   /questions/<id>/calculate-analytics/ - Recalculate analytics
- GET    /questions/<id>/versions/       - Get version history
- POST   /questions/<id>/rollback/<version>/ - Rollback to version

---

## ANALYTICS (8 endpoints)

- GET    /analytics/dashboard/           - Main analytics dashboard
- GET    /analytics/trends/              - Performance trends over time
- GET    /analytics/quality-report/      - Quality metrics report
- GET    /analytics/difficulty-report/   - Difficulty distribution
- GET    /analytics/answer-patterns/<question_id>/ - Answer pattern analysis
- POST   /analytics/recalculate-all/     - Recalculate all analytics (admin)
- GET    /analytics/export-csv/          - Export analytics to CSV

---

## QUESTION POOLS (9 endpoints)

- GET    /pools/                         - List pools
- POST   /pools/                         - Create pool
- GET    /pools/<id>/                    - Get pool detail
- PUT    /pools/<id>/                    - Update pool
- DELETE /pools/<id>/                    - Delete pool
- POST   /pools/<id>/add-questions/      - Add questions to pool
- DELETE /pools/<id>/questions/<question_id>/ - Remove question from pool
- POST   /pools/<id>/reorder/            - Reorder pool questions
- GET    /pools/<id>/export/             - Export pool to CSV

---

## IMPORT/EXPORT (5 endpoints)

- POST   /import/                        - Upload questions file (CSV/JSON/XLSX)
- GET    /import/<id>/status/            - Check import status
- GET    /import/history/                - Get import history
- POST   /export/                        - Export questions (CSV/JSON)
- GET    /questions/suggestions/         - Get question suggestions

---

## REVIEWS & COLLABORATION (7 endpoints)

- GET    /reviews/                       - List reviews
- POST   /reviews/                       - Create review
- GET    /reviews/<id>/                  - Get review detail
- PUT    /reviews/<id>/                  - Update review
- POST   /reviews/<id>/add-comment/      - Add comment to review
- GET    /reviews/pending/               - Get pending reviews
- POST   /reviews/comments/<id>/resolve/ - Resolve comment

- GET    /collaborations/                - List collaborations
- POST   /collaborations/                - Create collaboration
- GET    /collaborations/my-permissions/ - Get my collaboration permissions

---

## FORUM (10 endpoints)

- GET    /forum/                         - Forum home
- GET    /forum/categories/              - List forum categories
- GET    /forum/categories/<slug>/       - Get category detail

- GET    /forum/threads/                 - List threads
- POST   /forum/threads/                 - Create thread
- GET    /forum/threads/<slug>/          - Get thread detail
- PUT    /forum/threads/<slug>/          - Update thread
- POST   /forum/threads/<slug>/subscribe/ - Subscribe to thread
- DELETE /forum/threads/<slug>/unsubscribe/ - Unsubscribe from thread
- POST   /forum/threads/<slug>/change-status/ - Change thread status (admin)
- POST   /forum/threads/<slug>/posts/    - Create post in thread

- GET    /forum/posts/                   - List posts
- GET    /forum/posts/<id>/              - Get post detail
- PUT    /forum/posts/<id>/              - Update post (saves edit history)
- DELETE /forum/posts/<id>/              - Soft delete post
- POST   /forum/posts/<id>/like/         - Like/unlike post

---

## NOTIFICATIONS (3 endpoints)

- GET    /notifications/                 - List notifications
- GET    /notifications/<id>/            - Get notification detail
- POST   /notifications/mark-read/       - Mark notifications as read
- GET    /notifications/unread-count/    - Get unread count

---

## FEEDBACK (3 endpoints)

- GET    /feedback/                      - List feedback
- POST   /feedback/                      - Create feedback
- POST   /feedback/<id>/resolve/         - Resolve feedback (admin)
- GET    /feedback/stats/                - Get feedback statistics

---

## ACCESS LOGS (3 endpoints)

- GET    /access-logs/                   - List all access logs (admin)
- GET    /access-logs/question/<id>/     - Get logs for question
- GET    /access-logs/user/<id>/         - Get logs for user
- GET    /access-logs/summary/           - Get access log summary

---

## ADVANCED FEATURES (5 endpoints)

- POST   /questions/advanced-search/     - Advanced multi-filter search
- POST   /questions/bulk-operations/     - Bulk operations (delete, tag, etc.)
- GET    /questions/suggestions/         - Get AI-powered suggestions
- GET    /statistics/                    - Comprehensive statistics
- GET    /health/                        - System health check

---

TOTAL: 70+ REST API ENDPOINTS

All endpoints support standard REST conventions:
- Pagination: ?page=1&page_size=20
- Filtering: ?category=<id>&type=<type>
- Searching: ?search=<text>
- Ordering: ?ordering=-created_at
- Authentication: Bearer token or Session auth

Response Format:
{
    "success": true,
    "message": "Success message",
    "data": { ... }
}

Error Format:
{
    "success": false,
    "message": "Error message",
    "errors": { ... }
}
"""