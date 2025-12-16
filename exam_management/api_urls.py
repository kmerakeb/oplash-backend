# exam_management/api_urls.py
"""
Complete API URL Configuration for Exam Management
Enterprise-level REST API endpoints
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

# Import all viewsets and views
from .api_views import (
    # Part 1 - Exams & Categories
    ExamCategoryViewSet,
    ExamViewSet,
    ExamSectionViewSet,
    ExamQuestionViewSet,
    
    # Part 2 - Enrollments & Attempts
    ExamEnrollmentViewSet,
    ExamAttemptViewSet,
    ExamAnswerAPIView,
    ManualGradingAPIView,
    
    # Part 3 - Certificates, Analytics, Feedback
    ExamCertificateViewSet,
    ExamAnalyticsAPIView,
    ExamFeedbackViewSet,
    ExamReportAPIView,
    StudentReportAPIView,
    LeaderboardAPIView,
    ExamStatisticsAPIView,
    DashboardStatsAPIView,
    ExportExamDataAPIView,
    HealthCheckAPIView,
    DictionaryEntryListCreateView,
    DictionaryEntryDetailView,
    ExamListView,
    ExamDetailView,
    StartExamView,
)

from . import api_views
app_name = 'exam_management_api'

# ==================== ROUTER CONFIGURATION ====================

router = DefaultRouter()

# Core Resources
router.register(r'categories', ExamCategoryViewSet, basename='exam-category')
router.register(r'exams', ExamViewSet, basename='exam')
router.register(r'sections', ExamSectionViewSet, basename='exam-section')
router.register(r'exam-questions', ExamQuestionViewSet, basename='exam-question')

# Enrollments & Attempts
router.register(r'enrollments', ExamEnrollmentViewSet, basename='enrollment')
router.register(r'attempts', ExamAttemptViewSet, basename='attempt')

# Certificates
router.register(r'certificates', ExamCertificateViewSet, basename='certificate')

# Feedback
router.register(r'feedback', ExamFeedbackViewSet, basename='feedback')


# ==================== URL PATTERNS ====================

urlpatterns = [
    # ==================== HEALTH CHECK ====================
    path('health/', HealthCheckAPIView.as_view(), name='health-check'),
    
    
    # ==================== ANSWERS ====================
    path('answers/submit/', ExamAnswerAPIView.as_view(), name='submit-answer'),
    
    
    # ==================== MANUAL GRADING ====================
    path('grading/manual/', ManualGradingAPIView.as_view(), name='manual-grading'),
    path('grading/pending/', ManualGradingAPIView.as_view(), name='pending-gradings'),
    
    
    # ==================== ANALYTICS ====================
    path('exams/<uuid:exam_id>/analytics/', 
         ExamAnalyticsAPIView.as_view(), 
         name='exam-analytics'),
    
    
    # ==================== REPORTS ====================
    path('exams/<uuid:exam_id>/report/', 
         ExamReportAPIView.as_view(), 
         name='exam-report'),
    
    path('student-report/', 
         StudentReportAPIView.as_view(), 
         name='student-report'),
    
    
    # ==================== LEADERBOARD ====================
    path('exams/<uuid:exam_id>/leaderboard/', 
         LeaderboardAPIView.as_view(), 
         name='leaderboard'),
    
    
    # ==================== STATISTICS ====================
    path('statistics/', 
         ExamStatisticsAPIView.as_view(), 
         name='statistics'),
    
    path('dashboard-stats/', 
         DashboardStatsAPIView.as_view(), 
         name='dashboard-stats'),
    
    
    # ==================== EXPORT ====================
    path('exams/<uuid:exam_id>/export/', 
         ExportExamDataAPIView.as_view(), 
         name='export-exam-data'),
    
    path("entries/", DictionaryEntryListCreateView.as_view(), name="entries-list"),
    path("entries/<int:pk>/", DictionaryEntryDetailView.as_view(), name="entries-detail"),


      path('exams/', ExamListView.as_view(), name='exam-list'),
    path('exams/<uuid:pk>/', ExamDetailView.as_view(), name='exam-detail'),
    
    # Exam lifecycle
    path('exams/<uuid:exam_id>/start/', StartExamView.as_view(), name='exam-start'),
    path('exams/<uuid:exam_id>/submit/', api_views.SubmitExamView.as_view(), name='exam-submit'),
    path('exams/<uuid:exam_id>/preview/', api_views.ExamPreviewView.as_view(), name='exam-preview'),
    path('exams/<uuid:exam_id>/questions/', api_views.ExamQuestionsView.as_view(), name='exam-questions'),
    
    # Exam discovery
    path('exams/available/', api_views.AvailableExamsView.as_view(), name='available-exams'),
    path('exams/upcoming/', api_views.UpcomingExamsView.as_view(), name='upcoming-exams'),
    path('exams/completed/', api_views.CompletedExamsView.as_view(), name='completed-exams'),
    path('exams/in-progress/', api_views.InProgressExamsView.as_view(), name='in-progress-exams'),
    
    # Exam categories
    path('exams/featured/', api_views.FeaturedExamsView.as_view(), name='featured-exams'),
    path('exams/popular/', api_views.PopularExamsView.as_view(), name='popular-exams'),
    path('exams/by-category/<uuid:category_id>/', api_views.ExamsByCategoryView.as_view(), name='exams-by-category'),
    path('exams/by-difficulty/<str:difficulty>/', api_views.ExamsByDifficultyView.as_view(), name='exams-by-difficulty'),
    
    # Exam analytics
    path('exams/<uuid:exam_id>/analytics/', api_views.ExamAnalyticsView.as_view(), name='exam-analytics'),
    path('exams/<uuid:exam_id>/statistics/', api_views.ExamStatisticsView.as_view(), name='exam-statistics'),
    
    # ==================== EXAM ATTEMPTS ====================
    path('attempts/', api_views.MyAttemptsView.as_view(), name='my-attempts'),
    path('attempts/<uuid:pk>/', api_views.AttemptDetailView.as_view(), name='attempt-detail'),
    path('attempts/<uuid:attempt_id>/resume/', api_views.ResumeAttemptView.as_view(), name='attempt-resume'),
    path('attempts/<uuid:attempt_id>/pause/', api_views.PauseAttemptView.as_view(), name='attempt-pause'),
    path('attempts/<uuid:attempt_id>/abandon/', api_views.AbandonAttemptView.as_view(), name='attempt-abandon'),
    
    # Answer submission
    path('attempts/<uuid:attempt_id>/answers/', api_views.SubmitAnswersView.as_view(), name='submit-answers'),
    path('attempts/<uuid:attempt_id>/answer/<uuid:question_id>/', api_views.SubmitSingleAnswerView.as_view(), name='submit-single-answer'),
    path('attempts/<uuid:attempt_id>/save-progress/', api_views.SaveProgressView.as_view(), name='save-progress'),
    
    # Attempt review
    path('attempts/<uuid:attempt_id>/review/', api_views.ReviewAttemptView.as_view(), name='review-attempt'),
    path('attempts/<uuid:attempt_id>/feedback/', api_views.AttemptFeedbackView.as_view(), name='attempt-feedback'),
    
    # ==================== EXAM RESULTS ====================
    path('results/', api_views.MyResultsView.as_view(), name='my-results'),
    path('results/<uuid:pk>/', api_views.ResultDetailView.as_view(), name='result-detail'),
    path('results/<uuid:result_id>/review/', api_views.ReviewResultView.as_view(), name='review-result'),
    path('results/<uuid:result_id>/certificate/', api_views.GenerateCertificateView.as_view(), name='result-certificate'),
    path('results/<uuid:result_id>/share/', api_views.ShareResultView.as_view(), name='share-result'),
    path('results/<uuid:result_id>/export/', api_views.ExportResultView.as_view(), name='export-result'),
    
    # Result analytics
    path('results/analytics/', api_views.ResultAnalyticsView.as_view(), name='result-analytics'),
    path('results/performance-trends/', api_views.PerformanceTrendsView.as_view(), name='performance-trends'),
    
    # ==================== QUESTION POOLS ====================
    path('question-pools/', api_views.QuestionPoolListView.as_view(), name='question-pool-list'),
    path('question-pools/<uuid:pk>/', api_views.QuestionPoolDetailView.as_view(), name='question-pool-detail'),
    path('question-pools/<uuid:pool_id>/questions/', api_views.PoolQuestionsView.as_view(), name='pool-questions'),
    path('question-pools/<uuid:pool_id>/add-questions/', api_views.AddQuestionsToPoolView.as_view(), name='add-questions-to-pool'),
    path('question-pools/<uuid:pool_id>/remove-questions/', api_views.RemoveQuestionsFromPoolView.as_view(), name='remove-questions-from-pool'),
    
    # ==================== QUESTIONS ====================
    path('questions/', api_views.QuestionListView.as_view(), name='question-list'),
    path('questions/<uuid:pk>/', api_views.QuestionDetailView.as_view(), name='question-detail'),
    path('questions/random/', api_views.RandomQuestionsView.as_view(), name='random-questions'),
    path('questions/by-category/<uuid:category_id>/', api_views.QuestionsByCategoryView.as_view(), name='questions-by-category'),
    path('questions/by-type/<str:question_type>/', api_views.QuestionsByTypeView.as_view(), name='questions-by-type'),
    path('questions/by-difficulty/<str:difficulty>/', api_views.QuestionsByDifficultyView.as_view(), name='questions-by-difficulty'),
    
    # ==================== LEADERBOARDS ====================
    path('leaderboard/', api_views.ExamLeaderboardView.as_view(), name='exam-leaderboard'),
    path('leaderboard/<uuid:exam_id>/', api_views.ExamSpecificLeaderboardView.as_view(), name='exam-specific-leaderboard'),
    path('leaderboard/category/<uuid:category_id>/', api_views.CategoryLeaderboardView.as_view(), name='category-leaderboard'),
    
    # ==================== CERTIFICATES ====================
    path('certificates/', api_views.MyCertificatesView.as_view(), name='my-certificates'),
    path('certificates/<uuid:certificate_id>/', api_views.CertificateDetailView.as_view(), name='certificate-detail'),
    path('certificates/<uuid:certificate_id>/download/', api_views.DownloadCertificateView.as_view(), name='download-certificate'),
    path('certificates/<uuid:certificate_id>/verify/', api_views.VerifyCertificateView.as_view(), name='verify-certificate'),
    
    # ==================== PROCTORING ====================
    # Future feature: Online proctoring
    # path('proctoring/setup/<uuid:attempt_id>/', ...),
    # path('proctoring/events/', ...),
    # path('proctoring/violations/', ...),
    
    # ==================== SCHEDULING ====================
    path('schedule/', api_views.MyScheduledExamsView.as_view(), name='my-scheduled-exams'),
    path('schedule/<uuid:exam_id>/', api_views.ScheduleExamView.as_view(), name='schedule-exam'),
    path('schedule/<uuid:schedule_id>/cancel/', api_views.CancelScheduledExamView.as_view(), name='cancel-scheduled-exam'),
    path('schedule/<uuid:schedule_id>/reschedule/', api_views.RescheduleExamView.as_view(), name='reschedule-exam'),
    
    # ==================== ANALYTICS ====================
    path('analytics/', api_views.ExamAnalyticsDashboardView.as_view(), name='analytics-dashboard'),
    path('analytics/overview/', api_views.AnalyticsOverviewView.as_view(), name='analytics-overview'),
    path('analytics/performance/', api_views.PerformanceAnalyticsView.as_view(), name='performance-analytics'),
    path('analytics/time-analysis/', api_views.TimeAnalysisView.as_view(), name='time-analysis'),
    path('analytics/question-analysis/', api_views.QuestionAnalysisView.as_view(), name='question-analysis'),
    path('analytics/difficulty-analysis/', api_views.DifficultyAnalysisView.as_view(), name='difficulty-analysis'),
    
    # ==================== RECOMMENDATIONS ====================
    path('recommendations/', api_views.ExamRecommendationsView.as_view(), name='exam-recommendations'),
    path('recommendations/next-exam/', api_views.NextExamRecommendationView.as_view(), name='next-exam-recommendation'),
    path('recommendations/weak-areas/', api_views.WeakAreasView.as_view(), name='weak-areas'),
    path('recommendations/practice/', api_views.PracticeRecommendationsView.as_view(), name='practice-recommendations'),
    
    # ==================== SEARCH ====================
    path('search/', api_views.ExamSearchView.as_view(), name='exam-search'),
    path('search/questions/', api_views.QuestionSearchView.as_view(), name='question-search'),
    
    # ==================== BULK OPERATIONS ====================
    # For admin/instructor use
    path('bulk/import-questions/', api_views.BulkImportQuestionsView.as_view(), name='bulk-import-questions'),
    path('bulk/export-questions/', api_views.BulkExportQuestionsView.as_view(), name='bulk-export-questions'),
    path('bulk/update-questions/', api_views.BulkUpdateQuestionsView.as_view(), name='bulk-update-questions'),
    
    # ==================== FEEDBACK ====================
    path('feedback/exam/<uuid:exam_id>/', api_views.ExamFeedbackView.as_view(), name='exam-feedback'),
    path('feedback/question/<uuid:question_id>/', api_views.QuestionFeedbackView.as_view(), name='question-feedback'),
    
    # ==================== ADMIN/MANAGEMENT ====================
    # Requires admin/instructor permissions
    path('manage/exams/publish/<uuid:exam_id>/', api_views.PublishExamView.as_view(), name='publish-exam'),
    path('manage/exams/archive/<uuid:exam_id>/', api_views.ArchiveExamView.as_view(), name='archive-exam'),
    path('manage/exams/duplicate/<uuid:exam_id>/', api_views.DuplicateExamView.as_view(), name='duplicate-exam'),
    path('manage/questions/validate/', api_views.ValidateQuestionsView.as_view(), name='validate-questions'),
    # ==================== ROUTER URLs ====================
    path('', include(router.urls)),
]


# ==================== ENDPOINT DOCUMENTATION ====================

"""
COMPLETE API ENDPOINT REFERENCE
===============================

BASE URL: /api/v1/exams/

---

## CORE RESOURCES

### Categories (4 endpoints)
- GET    /categories/                      - List exam categories
- POST   /categories/                      - Create category (admin)
- GET    /categories/<id>/                 - Get category detail
- PUT    /categories/<id>/                 - Update category (admin)
- DELETE /categories/<id>/                 - Delete category (admin)

---

## EXAMS (15 endpoints)

### Basic CRUD
- GET    /exams/                           - List exams (filtered by role)
- POST   /exams/                           - Create exam (admin)
- GET    /exams/<id>/                      - Get exam detail
- PUT    /exams/<id>/                      - Update exam (admin)
- DELETE /exams/<id>/                      - Delete exam (admin)

### Exam Management
- POST   /exams/<id>/publish/              - Publish exam
- POST   /exams/<id>/unpublish/            - Unpublish exam
- POST   /exams/<id>/duplicate/            - Duplicate exam with all questions
- GET    /exams/<id>/preview/              - Preview exam
- GET    /exams/<id>/statistics/           - Get exam statistics

### Analytics & Reports
- GET    /exams/<id>/analytics/            - Detailed analytics
- GET    /exams/<id>/report/               - Comprehensive report
- GET    /exams/<id>/leaderboard/          - Exam leaderboard
- GET    /exams/<id>/export/               - Export attempts to CSV

---

## SECTIONS (6 endpoints)

- GET    /sections/                        - List sections (by exam)
- POST   /sections/                        - Create section
- GET    /sections/<id>/                   - Get section detail
- PUT    /sections/<id>/                   - Update section
- DELETE /sections/<id>/                   - Delete section
- POST   /sections/<id>/reorder/           - Reorder section

---

## QUESTIONS (6 endpoints)

- GET    /exam-questions/                  - List exam questions (by exam)
- POST   /exam-questions/                  - Add question to exam
- GET    /exam-questions/<id>/             - Get question detail
- PUT    /exam-questions/<id>/             - Update question settings
- DELETE /exam-questions/<id>/             - Remove question from exam
- POST   /exam-questions/bulk-add/         - Bulk add questions

---

## ENROLLMENTS (4 endpoints)

- GET    /enrollments/                     - List enrollments
- POST   /enrollments/enroll/              - Enroll in exam
- GET    /enrollments/<id>/                - Get enrollment detail
- POST   /enrollments/<id>/unenroll/       - Unenroll from exam

---

## ATTEMPTS (9 endpoints)

### Attempt Management
- GET    /attempts/                        - List attempts
- GET    /attempts/<id>/                   - Get attempt detail
- POST   /attempts/start/                  - Start new attempt
- POST   /attempts/<id>/submit/            - Submit exam
- GET    /attempts/<id>/result/            - Get result

### Attempt Control
- POST   /attempts/<id>/pause/             - Pause attempt
- POST   /attempts/<id>/resume/            - Resume paused attempt

---

## ANSWERS (2 endpoints)

- POST   /answers/submit/                  - Submit answer for question
- POST   /answers/bulk-submit/             - Submit multiple answers

---

## CERTIFICATES (4 endpoints)

- GET    /certificates/                    - List certificates
- GET    /certificates/<id>/               - Get certificate detail
- GET    /certificates/<id>/download/      - Download certificate PDF
- POST   /certificates/verify/             - Verify certificate (public)

---

## FEEDBACK (4 endpoints)

- GET    /feedback/                        - List feedback
- POST   /feedback/submit/                 - Submit feedback
- GET    /feedback/<id>/                   - Get feedback detail
- GET    /feedback/stats/                  - Feedback statistics

---

## MANUAL GRADING (2 endpoints)

- POST   /grading/manual/                  - Grade answer manually
- GET    /grading/pending/                 - Get pending gradings

---

## REPORTS & STATISTICS (3 endpoints)

- GET    /statistics/                      - Overall system statistics
- GET    /dashboard-stats/                 - Instructor dashboard stats
- GET    /student-report/                  - Student performance report

---

## SYSTEM (1 endpoint)

- GET    /health/                          - System health check

---

**TOTAL: 60+ REST API ENDPOINTS**

All endpoints support standard REST conventions:
- Pagination: ?page=1&page_size=20
- Filtering: ?category=<id>&exam_type=<type>&status=<status>
- Searching: ?search=<text>
- Ordering: ?ordering=-created_at
- Authentication: Bearer token or Session auth

---

## REQUEST/RESPONSE FORMATS

### Success Response
```json
{
    "success": true,
    "message": "Success message",
    "data": { ... }
}
```

### Error Response
```json
{
    "success": false,
    "message": "Error message",
    "errors": { ... }
}
```

---

## AUTHENTICATION

All endpoints except health check and certificate verification require authentication.

### JWT Token
```bash
# Get token
POST /api/token/
{
    "username": "user",
    "password": "password"
}

# Use token
Authorization: Bearer <token>
```

---

## EXAM FLOW

### Student Flow:
1. GET /exams/ - Browse available exams
2. POST /enrollments/enroll/ - Enroll in exam
3. POST /attempts/start/ - Start attempt
4. POST /answers/submit/ - Submit answers
5. POST /attempts/<id>/submit/ - Submit exam
6. GET /attempts/<id>/result/ - View result
7. POST /feedback/submit/ - Submit feedback
8. GET /certificates/<id>/ - View certificate (if passed)

### Instructor Flow:
1. POST /exams/ - Create exam
2. POST /exam-questions/bulk-add/ - Add questions
3. POST /exams/<id>/publish/ - Publish exam
4. GET /exams/<id>/statistics/ - Monitor performance
5. GET /grading/pending/ - Check pending gradings
6. POST /grading/manual/ - Grade essays
7. GET /exams/<id>/report/ - Generate report
8. GET /dashboard-stats/ - View dashboard

---

## QUERY PARAMETERS

### Exams
- `?category=<id>` - Filter by category
- `?exam_type=<type>` - Filter by type
- `?difficulty=<level>` - Filter by difficulty
- `?status=<status>` - Filter by status
- `?search=<text>` - Search title/description

### Attempts
- `?exam=<id>` - Filter by exam
- `?student=<id>` - Filter by student
- `?status=<status>` - Filter by status

### Enrollments
- `?exam=<id>` - Filter by exam
- `?status=<status>` - Filter by status

---

## PERMISSIONS

- **AllowAny**: health, certificate verification
- **IsAuthenticated**: All student endpoints
- **IsAdminUser**: CRUD operations, analytics, reports

---

## RATE LIMITING (Recommended)

```python
'DEFAULT_THROTTLE_RATES': {
    'anon': '100/hour',
    'user': '1000/hour',
    'exam_start': '10/hour',  # Starting exams
    'answer_submit': '500/hour',  # Submitting answers
}
```

---

## CACHING STRATEGY

- Exam list: 5 minutes
- Exam detail: 2 minutes
- Statistics: 10 minutes
- Leaderboard: 1 minute
- Analytics: 1 hour (with manual refresh)

---

## PROCTORING FEATURES

When proctoring is enabled:
- Tab switch detection
- IP tracking
- Time tracking
- Suspicious activity logging

Access via attempt detail:
```json
{
    "tab_switches": 5,
    "suspicious_activity": true,
    "proctoring_notes": "Multiple tab switches detected"
}
```

---

## CERTIFICATE VERIFICATION

Public endpoint for verifying certificates:

```bash
POST /certificates/verify/
{
    "certificate_number": "CERT-ABC123",
    "verification_code": "abc123xyz"
}

Response:
{
    "success": true,
    "data": {
        "valid": true,
        "certificate": { ... }
    }
}
```

---

## EXPORT FORMATS

### CSV Export
- Exam attempts: GET /exams/<id>/export/
- Includes: student, scores, timing, answers

---

## WEBHOOK SUPPORT (Future)

Planned webhooks for:
- Exam started
- Exam submitted
- Certificate issued
- Manual grading needed

---

## ERROR CODES

- 400: Bad Request (validation errors)
- 401: Unauthorized (not authenticated)
- 403: Forbidden (insufficient permissions)
- 404: Not Found
- 503: Service Unavailable (health check failed)

---

For detailed integration examples, see implementation guide.
"""