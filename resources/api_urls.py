# resources/api_urls.py
"""
Complete API URL Configuration for Resources
Enterprise-level REST API endpoints
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

# Import all viewsets and views
from resources.api_views import (
    # Part 1 - Categories, Tags, Resources, Collections
    ResourceCategoryViewSet,
    ResourceTagViewSet,
    ResourceViewSet,
    ResourceCollectionViewSet,
    
    # Part 2 - Ratings, Favorites, Comments, Sharing
    ResourceRatingViewSet,
    ResourceFavoriteViewSet,
    ResourceCommentViewSet,
    ResourceShareAPIView,
    UserResourceHistoryAPIView,
    ResourceRecommendationsAPIView,
    
    # Part 3 - Analytics, Reports, Search, Admin
    ResourceAnalyticsAPIView,
    ResourceReportViewSet,
    ResourceStatisticsAPIView,
    DashboardStatsAPIView,
    AdvancedSearchAPIView,
    BulkResourceOperationsAPIView,
    UploadResourceAPIView,
    ExportResourcesAPIView,
    HealthCheckAPIView,
)

app_name = 'resources_api'

# ==================== ROUTER CONFIGURATION ====================

router = DefaultRouter()

# Core Resources
router.register(r'categories', ResourceCategoryViewSet, basename='category')
router.register(r'tags', ResourceTagViewSet, basename='tag')
router.register(r'resources', ResourceViewSet, basename='resource')

# Collections
router.register(r'collections', ResourceCollectionViewSet, basename='collection')

# Interactions
router.register(r'ratings', ResourceRatingViewSet, basename='rating')
router.register(r'favorites', ResourceFavoriteViewSet, basename='favorite')
router.register(r'comments', ResourceCommentViewSet, basename='comment')

# Moderation
router.register(r'reports', ResourceReportViewSet, basename='report')


# ==================== URL PATTERNS ====================

urlpatterns = [
    # ==================== HEALTH CHECK ====================
    path('health/', HealthCheckAPIView.as_view(), name='health-check'),
    
    
    # ==================== SHARING ====================
    path('share/', ResourceShareAPIView.as_view(), name='share-resource'),
    
    
    # ==================== USER ACTIVITY ====================
    path('my-history/', UserResourceHistoryAPIView.as_view(), name='my-history'),
    path('recommendations/', ResourceRecommendationsAPIView.as_view(), name='recommendations'),
    
    
    # ==================== ANALYTICS ====================
    path('resources/<uuid:resource_id>/analytics/', 
         ResourceAnalyticsAPIView.as_view(), 
         name='resource-analytics'),
    
    
    # ==================== STATISTICS ====================
    path('statistics/', 
         ResourceStatisticsAPIView.as_view(), 
         name='statistics'),
    
    path('dashboard-stats/', 
         DashboardStatsAPIView.as_view(), 
         name='dashboard-stats'),
    
    
    # ==================== SEARCH ====================
    path('advanced-search/', 
         AdvancedSearchAPIView.as_view(), 
         name='advanced-search'),
    
    
    # ==================== BULK OPERATIONS ====================
    path('bulk-operations/', 
         BulkResourceOperationsAPIView.as_view(), 
         name='bulk-operations'),
    
    
    # ==================== UPLOAD ====================
    path('upload/', 
         UploadResourceAPIView.as_view(), 
         name='upload-resource'),
    
    
    # ==================== EXPORT ====================
    path('export/', 
         ExportResourcesAPIView.as_view(), 
         name='export-resources'),
    
    
    # ==================== ROUTER URLs ====================
    path('', include(router.urls)),
]


# ==================== ENDPOINT DOCUMENTATION ====================

"""
COMPLETE API ENDPOINT REFERENCE
===============================

BASE URL: /api/v1/resources/

---

## CORE RESOURCES

### Categories (6 endpoints)
- GET    /categories/                      - List categories
- POST   /categories/                      - Create category (admin)
- GET    /categories/<id>/                 - Get category detail
- PUT    /categories/<id>/                 - Update category (admin)
- DELETE /categories/<id>/                 - Delete category (admin)
- GET    /categories/<id>/resources/       - Get resources in category

### Tags (4 endpoints)
- GET    /tags/                            - List tags
- POST   /tags/                            - Create tag (admin)
- GET    /tags/<id>/                       - Get tag detail
- GET    /tags/popular/                    - Get popular tags

---

## RESOURCES (20 endpoints)

### Basic CRUD
- GET    /resources/                       - List resources (filtered)
- POST   /resources/                       - Create resource
- GET    /resources/<id>/                  - Get resource detail
- PUT    /resources/<id>/                  - Update resource
- DELETE /resources/<id>/                  - Delete resource

### Resource Management
- POST   /resources/<id>/publish/          - Publish resource
- POST   /resources/<id>/unpublish/        - Unpublish resource
- GET    /resources/<id>/download/         - Download resource file
- GET    /resources/<id>/stats/            - Get resource statistics

### Discovery
- GET    /resources/featured/              - Get featured resources
- GET    /resources/recent/                - Get recently uploaded
- GET    /resources/popular/               - Get most popular
- GET    /resources/trending/              - Get trending resources

### Analytics
- GET    /resources/<id>/analytics/        - Detailed analytics

---

## COLLECTIONS (8 endpoints)

- GET    /collections/                     - List collections
- POST   /collections/                     - Create collection
- GET    /collections/<id>/                - Get collection detail
- PUT    /collections/<id>/                - Update collection
- DELETE /collections/<id>/                - Delete collection
- POST   /collections/<id>/add-resources/  - Add resources to collection
- DELETE /collections/<id>/resources/<resource_id>/ - Remove from collection

---

## RATINGS & REVIEWS (4 endpoints)

- GET    /ratings/                         - List ratings (by resource)
- POST   /ratings/submit/                  - Submit/update rating
- GET    /ratings/<id>/                    - Get rating detail
- POST   /ratings/<id>/mark-helpful/       - Mark rating as helpful

---

## FAVORITES (5 endpoints)

- GET    /favorites/                       - List user's favorites
- POST   /favorites/add/                   - Add to favorites
- DELETE /favorites/remove/<resource_id>/  - Remove from favorites
- GET    /favorites/folders/               - Get favorite folders

---

## COMMENTS (6 endpoints)

- GET    /comments/                        - List comments (by resource)
- POST   /comments/create-comment/         - Create comment/reply
- GET    /comments/<id>/                   - Get comment detail
- PUT    /comments/<id>/                   - Update comment
- DELETE /comments/<id>/                   - Delete comment (soft)
- POST   /comments/<id>/like/              - Like/unlike comment

---

## SHARING (1 endpoint)

- POST   /share/                           - Share resource on platform

---

## USER ACTIVITY (2 endpoints)

- GET    /my-history/                      - Get user's interaction history
- GET    /recommendations/                 - Get personalized recommendations

---

## REPORTS (4 endpoints)

- GET    /reports/                         - List reports
- POST   /reports/submit/                  - Submit report
- POST   /reports/<id>/resolve/            - Resolve report (admin)
- GET    /reports/pending/                 - Get pending reports (admin)

---

## STATISTICS (2 endpoints)

- GET    /statistics/                      - Overall resource statistics (admin)
- GET    /dashboard-stats/                 - Dashboard stats (admin)

---

## SEARCH (1 endpoint)

- POST   /advanced-search/                 - Advanced multi-filter search

---

## BULK OPERATIONS (1 endpoint)

- POST   /bulk-operations/                 - Bulk update/delete (admin)

---

## UPLOAD & EXPORT (2 endpoints)

- POST   /upload/                          - Upload resource file
- POST   /export/                          - Export resources to CSV/JSON

---

## SYSTEM (1 endpoint)

- GET    /health/                          - System health check

---

**TOTAL: 70+ REST API ENDPOINTS**

All endpoints support standard REST conventions:
- Pagination: ?page=1&page_size=20
- Filtering: ?category=<id>&resource_type=<type>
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

All endpoints except health check and resource browsing require authentication.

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

## RESOURCE FLOW

### Student Flow:
1. GET /resources/ - Browse resources
2. GET /resources/<id>/ - View resource detail
3. GET /resources/<id>/download/ - Download file
4. POST /ratings/submit/ - Rate resource
5. POST /favorites/add/ - Add to favorites
6. POST /comments/create-comment/ - Comment on resource
7. POST /share/ - Share resource

### Instructor Flow:
1. POST /upload/ - Upload resource
2. PUT /resources/<id>/ - Update resource
3. POST /resources/<id>/publish/ - Publish resource
4. GET /resources/<id>/stats/ - View statistics
5. GET /resources/<id>/analytics/ - View analytics
6. GET /dashboard-stats/ - View dashboard

### Admin Flow:
1. GET /statistics/ - View overall stats
2. GET /reports/pending/ - Check reports
3. POST /reports/<id>/resolve/ - Resolve reports
4. POST /bulk-operations/ - Bulk operations
5. POST /export/ - Export data

---

## QUERY PARAMETERS

### Resources
- `?category=<id>` - Filter by category
- `?resource_type=<type>` - Filter by type
- `?difficulty_level=<level>` - Filter by difficulty
- `?search=<text>` - Search title/description
- `?ordering=-view_count` - Sort by views (desc)

### Comments
- `?resource_id=<id>` - Filter by resource

### Ratings
- `?resource_id=<id>` - Filter by resource

---

## PERMISSIONS

- **AllowAny**: health, resource browsing, categories, tags
- **IsAuthenticated**: Download, rate, comment, favorite
- **IsOwner**: Update/delete own resources
- **IsAdminUser**: Statistics, reports, bulk operations

---

## FILE UPLOAD

### Supported Formats
- **Documents**: PDF, DOC, DOCX, PPT, PPTX, XLS, XLSX
- **Videos**: MP4, AVI, MOV, WMV, FLV, WEBM
- **Audio**: MP3, WAV, OGG
- **Images**: JPG, JPEG, PNG, GIF, SVG
- **Archives**: ZIP, RAR, TAR, GZ
- **Code**: PY, JS, HTML, CSS, JAVA, CPP
- **Data**: CSV, JSON, XML, TXT

### Upload Example
```bash
POST /upload/
Content-Type: multipart/form-data

{
    "file": <file>,
    "title": "Resource Title",
    "description": "Description",
    "resource_type": "document",
    "category_id": "<uuid>",
    "access_level": "authenticated"
}
```

---

## ACCESS LEVELS

- **public**: Anyone can view/download
- **authenticated**: Logged-in users only
- **enrolled**: Enrolled students only (requires course integration)
- **premium**: Premium members only (requires payment integration)
- **instructor**: Instructors only
- **private**: Author only

---

## ADVANCED SEARCH

```bash
POST /advanced-search/
{
    "query": "python tutorial",
    "resource_types": ["document", "video"],
    "category_ids": ["<uuid>"],
    "difficulty_levels": ["beginner", "intermediate"],
    "min_rating": 4.0,
    "sort_by": "most_viewed",
    "page": 1,
    "page_size": 20
}
```

---

## BULK OPERATIONS

```bash
POST /bulk-operations/
{
    "resource_ids": ["<uuid1>", "<uuid2>"],
    "operation": "publish"  // or "archive", "delete", "change_category", "add_tag"
}
```

---

## ANALYTICS DATA

Resource analytics include:
- View metrics (total, unique, duration)
- Download metrics (total, unique)
- Engagement (favorites, shares, comments)
- Ratings (average, distribution)
- Traffic sources
- Time-based trends (7d, 30d)

---

## CACHING STRATEGY

- Resource lists: 5 minutes
- Statistics: 10 minutes
- Analytics: 1 hour (with manual refresh)
- Popular/trending: 1 minute

---

## RATE LIMITING (Recommended)

```python
'DEFAULT_THROTTLE_RATES': {
    'anon': '100/hour',
    'user': '1000/hour',
    'upload': '20/hour',
    'download': '100/hour',
}
```

---

For detailed integration examples, see implementation guide.
"""