# research/api_urls.py
"""
Complete API URL Configuration for Research Management
Enterprise-level REST API endpoints
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

# Import all viewsets and views
from research.api_views import (
    # Part 1 - Projects, Milestones, Collaborations
    ResearchAreaViewSet,
    ResearchProjectViewSet,
    ResearchMilestoneViewSet,
    ResearchCollaborationViewSet,
    
    # Part 2 - Publications, Datasets, Institutions
    PublicationViewSet,
    DatasetViewSet,
    InstitutionViewSet,
    PartnershipViewSet,
    
    # Part 3 - Statistics, Search, Export, Admin
    ProjectStatisticsAPIView,
    PublicationStatisticsAPIView,
    ResearcherStatsAPIView,
    AdvancedProjectSearchAPIView,
    AdvancedPublicationSearchAPIView,
    ExportProjectsAPIView,
    BulkProjectOperationsAPIView,
    HealthCheckAPIView,
)

app_name = 'research_api'

# ==================== ROUTER CONFIGURATION ====================

router = DefaultRouter()

# Core Research
router.register(r'research-areas', ResearchAreaViewSet, basename='research-area')
router.register(r'projects', ResearchProjectViewSet, basename='project')
router.register(r'milestones', ResearchMilestoneViewSet, basename='milestone')
router.register(r'collaborations', ResearchCollaborationViewSet, basename='collaboration')

# Publications & Datasets
router.register(r'publications', PublicationViewSet, basename='publication')
router.register(r'datasets', DatasetViewSet, basename='dataset')

# Institutions & Partnerships
router.register(r'institutions', InstitutionViewSet, basename='institution')
router.register(r'partnerships', PartnershipViewSet, basename='partnership')


# ==================== URL PATTERNS ====================

urlpatterns = [
    # ==================== HEALTH CHECK ====================
    path('health/', HealthCheckAPIView.as_view(), name='health-check'),
    
    
    # ==================== STATISTICS ====================
    path('project-statistics/', 
         ProjectStatisticsAPIView.as_view(), 
         name='project-statistics'),
    
    path('publication-statistics/', 
         PublicationStatisticsAPIView.as_view(), 
         name='publication-statistics'),
    
    path('my-stats/', 
         ResearcherStatsAPIView.as_view(), 
         name='my-stats'),
    
    
    # ==================== ADVANCED SEARCH ====================
    path('advanced-project-search/', 
         AdvancedProjectSearchAPIView.as_view(), 
         name='advanced-project-search'),
    
    path('advanced-publication-search/', 
         AdvancedPublicationSearchAPIView.as_view(), 
         name='advanced-publication-search'),
    
    
    # ==================== EXPORT ====================
    path('export-projects/', 
         ExportProjectsAPIView.as_view(), 
         name='export-projects'),
    
    
    # ==================== BULK OPERATIONS ====================
    path('bulk-project-operations/', 
         BulkProjectOperationsAPIView.as_view(), 
         name='bulk-project-operations'),
    
    
    # ==================== ROUTER URLs ====================
    path('', include(router.urls)),
]


# ==================== ENDPOINT DOCUMENTATION ====================

"""
COMPLETE API ENDPOINT REFERENCE
===============================

BASE URL: /api/v1/research/

---

## RESEARCH AREAS (6 endpoints)

- GET    /research-areas/                  - List research areas
- POST   /research-areas/                  - Create research area (admin)
- GET    /research-areas/<id>/             - Get research area detail
- PUT    /research-areas/<id>/             - Update research area (admin)
- DELETE /research-areas/<id>/             - Delete research area (admin)

---

## RESEARCH PROJECTS (18 endpoints)

### Basic CRUD
- GET    /projects/                        - List projects (filtered by access)
- POST   /projects/                        - Create project
- GET    /projects/<id>/                   - Get project detail
- PUT    /projects/<id>/                   - Update project
- DELETE /projects/<id>/                   - Delete project

### Project Management
- POST   /projects/<id>/publish/           - Publish project
- GET    /projects/<id>/activities/        - Get activity log
- GET    /projects/<id>/metrics/           - Get project metrics
- GET    /projects/my-projects/            - Get current user's projects

---

## MILESTONES (7 endpoints)

- GET    /milestones/                      - List milestones
- POST   /milestones/                      - Create milestone
- GET    /milestones/<id>/                 - Get milestone detail
- PUT    /milestones/<id>/                 - Update milestone
- DELETE /milestones/<id>/                 - Delete milestone
- POST   /milestones/<id>/mark-completed/  - Mark milestone as completed

---

## COLLABORATIONS (4 endpoints)

- GET    /collaborations/                  - List collaborations
- POST   /collaborations/add-collaborator/ - Add team member to project
- GET    /collaborations/<id>/             - Get collaboration detail
- DELETE /collaborations/<id>/             - Remove collaboration

---

## PUBLICATIONS (14 endpoints)

### Basic CRUD
- GET    /publications/                    - List publications
- POST   /publications/                    - Create publication
- GET    /publications/<id>/               - Get publication detail
- PUT    /publications/<id>/               - Update publication
- DELETE /publications/<id>/               - Delete publication

### Publication Management
- GET    /publications/<id>/download/      - Download PDF
- POST   /publications/<id>/add-author/    - Add author to publication
- DELETE /publications/<id>/authors/<author_id>/ - Remove author
- GET    /publications/<id>/citation/?format=apa - Generate citation

---

## DATASETS (7 endpoints)

- GET    /datasets/                        - List datasets
- POST   /datasets/                        - Create/upload dataset
- GET    /datasets/<id>/                   - Get dataset detail
- PUT    /datasets/<id>/                   - Update dataset
- DELETE /datasets/<id>/                   - Delete dataset
- GET    /datasets/<id>/download/          - Download dataset file

---

## INSTITUTIONS (6 endpoints)

- GET    /institutions/                    - List institutions
- POST   /institutions/                    - Create institution (admin)
- GET    /institutions/<id>/               - Get institution detail
- PUT    /institutions/<id>/               - Update institution (admin)
- DELETE /institutions/<id>/               - Delete institution (admin)

---

## PARTNERSHIPS (4 endpoints)

- GET    /partnerships/                    - List partnerships
- POST   /partnerships/add-partnership/    - Add partnership to project
- GET    /partnerships/<id>/               - Get partnership detail
- DELETE /partnerships/<id>/               - Remove partnership

---

## STATISTICS (3 endpoints)

- GET    /project-statistics/              - Overall project statistics (admin)
- GET    /publication-statistics/          - Publication statistics (admin)
- GET    /my-stats/                        - Current user's research stats

---

## SEARCH (2 endpoints)

- POST   /advanced-project-search/         - Advanced multi-filter project search
- POST   /advanced-publication-search/     - Advanced multi-filter publication search

---

## EXPORT & BULK (2 endpoints)

- POST   /export-projects/                 - Export projects to CSV/JSON
- POST   /bulk-project-operations/         - Bulk update/archive (admin)

---

## SYSTEM (1 endpoint)

- GET    /health/                          - System health check

---

**TOTAL: 80+ REST API ENDPOINTS**

All endpoints support standard REST conventions:
- Pagination: ?page=1&page_size=20
- Filtering: ?status=<status>&research_area=<id>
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

Most endpoints require authentication. Public access allowed for:
- Research areas (list/retrieve)
- Published projects (list/retrieve)
- Published publications (list/retrieve)
- Institutions (list/retrieve)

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

## RESEARCH FLOW

### Researcher Flow:
1. POST /projects/ - Create research project
2. POST /collaborations/add-collaborator/ - Add team members
3. POST /milestones/ - Create milestones
4. POST /datasets/ - Upload datasets
5. POST /publications/ - Add publications
6. POST /partnerships/add-partnership/ - Add institutional partners
7. POST /projects/<id>/publish/ - Publish project
8. GET /my-stats/ - View personal statistics

### Admin Flow:
1. GET /project-statistics/ - View overall stats
2. GET /publication-statistics/ - View publication metrics
3. POST /bulk-project-operations/ - Bulk operations
4. POST /export-projects/ - Export data

---

## PROJECT SEARCH

### Example Search Request
```bash
POST /advanced-project-search/
{
    "query": "machine learning",
    "research_area_ids": ["<uuid>"],
    "status": ["in_progress", "completed"],
    "has_funding": true,
    "sort_by": "most_cited",
    "page": 1,
    "page_size": 20
}
```

---

## PUBLICATION SEARCH

### Example Search Request
```bash
POST /advanced-publication-search/
{
    "query": "neural networks",
    "publication_types": ["journal_article", "conference_paper"],
    "year_from": 2020,
    "is_open_access": true,
    "sort_by": "most_cited",
    "page": 1,
    "page_size": 20
}
```

---

## CITATION FORMATS

Generate citations in multiple formats:
- APA
- MLA
- Chicago
- BibTeX

Example:
```bash
GET /publications/<id>/citation/?format=bibtex
```

---

## ACCESS CONTROL

### Project Visibility Levels:
- **public**: Anyone can view
- **institutional**: Members of same institution
- **private**: Team members only
- **confidential**: PI and explicitly granted users

### Dataset Access Levels:
- **public**: Anyone can download
- **registered**: Authenticated users
- **project_members**: Project team only
- **restricted**: Explicit permission required

---

## PERMISSIONS

- **AllowAny**: Health, public research areas/projects/publications
- **IsAuthenticated**: Create projects, view own data, download
- **IsProjectMember**: Edit project, manage team
- **IsPrincipalInvestigator**: Delete project, publish
- **IsAdminUser**: Statistics, bulk operations, all data access

---

## COLLABORATION ROLES

- **pi**: Principal Investigator (full control)
- **co_pi**: Co-Principal Investigator
- **researcher**: Researcher
- **research_assistant**: Research Assistant
- **data_analyst**: Data Analyst
- **statistician**: Statistician
- **consultant**: Consultant
- **advisor**: Advisor

---

## PARTNERSHIP TYPES

- **funding**: Funding Partner
- **collaborative**: Collaborative Partner
- **data**: Data Provider
- **technical**: Technical Support
- **advisory**: Advisory

---

## PROJECT STATUS

- **planning**: Planning phase
- **in_progress**: Active research
- **data_collection**: Collecting data
- **analysis**: Analyzing data
- **writing**: Writing phase
- **review**: Under review
- **completed**: Completed
- **published**: Published
- **archived**: Archived

---

## PUBLICATION TYPES

- **journal_article**: Journal Article
- **conference_paper**: Conference Paper
- **book_chapter**: Book Chapter
- **book**: Book
- **thesis**: Thesis/Dissertation
- **technical_report**: Technical Report
- **working_paper**: Working Paper
- **preprint**: Preprint
- **poster**: Poster
- **presentation**: Presentation

---

## BULK OPERATIONS

```bash
POST /bulk-project-operations/
{
    "project_ids": ["<uuid1>", "<uuid2>"],
    "operation": "publish"  // or "archive", "change_status"
}
```

---

## EXPORT FORMATS

### Projects
- CSV (basic project info + metrics)
- JSON (full data + publications)

### Publications
- CSV (publication details)
- JSON (full metadata)
- BibTeX (citation format)

---

## METRICS TRACKED

### Project Metrics:
- Views, citations, downloads
- Publications, datasets count
- Team size, collaborators
- H-index, impact factor

### Publication Metrics:
- Citations, downloads, views
- By year, by type
- Open access percentage

---

## CACHING STRATEGY

- Project lists: 5 minutes
- Statistics: 30 minutes
- Metrics: 1 hour (with manual refresh)
- Search results: No caching (dynamic)

---

## RATE LIMITING (Recommended)

```python
'DEFAULT_THROTTLE_RATES': {
    'anon': '100/hour',
    'user': '1000/hour',
    'upload': '50/hour',
    'download': '200/hour',
}
```

---

For detailed integration examples, see implementation guide.
"""