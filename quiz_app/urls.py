# quiz_app/api_urls.py
"""
Main URL Configuration - Enterprise Edition
==========================================
Complete API v1 structure with all 7 apps integrated.
"""

from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView
from pathlib import Path
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from django.http import JsonResponse



# Swagger/OpenAPI Schema
schema_view = get_schema_view(
   openapi.Info(
      title="Enterprise LMS API",
      default_version='v1',
      description="Complete REST API for Enterprise Learning Management System",
      terms_of_service="https://oplash.com/terms/",
      contact=openapi.Contact(email="support@oplash.com"),
      license=openapi.License(name="MIT License"),
   ),
   public=True,
   permission_classes=[permissions.AllowAny],
)



BASE_DIR = Path(__file__).resolve().parent.parent

urlpatterns = [
    path(
    "",
    lambda request: JsonResponse({
        "service": "Enterprise LMS API",
        "status": "running",
        "docs": {
            "swagger": "/swagger/",
            "redoc": "/redoc/",
            "api": "/api/v1/"
        }
    })
),

    # ==================== ADMIN ====================
    path('admin/', admin.site.urls),
    
    # ==================== INTERNATIONALIZATION ====================
    path('i18n/', include('django.conf.urls.i18n')),
    
    # ==================== DEV TOOLS ====================
    #path("__reload__/", include("django_browser_reload.urls")) if settings.DEBUG else path('', lambda r: None),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),

    
    # ==================== API v1 (COMPLETE STRUCTURE - ALL 7 APPS) ====================
    path('api/v1/', include([
        # ========== Authentication ==========
        path('auth/', include('dj_rest_auth.urls')),
        path('auth/registration/', include('dj_rest_auth.registration.urls')),
        #path('auth/jwt/', include('auth_api_urls')),
        
        # ========== Core Apps (All 7) ==========
        
        # 1. User Profiles & Gamification
        path('users/', include(('user_profiles.api_urls', 'user_profiles_api'), namespace='user_profiles_api')),
        
        # 2. Learning Content Management
        path('learning/', include(('learning.api_urls', 'learning_api'), namespace='learning_api')),
        
        # 3. AI Tutor (Ollama + ChromaDB)
        #path('ai-tutor/', include('ai_tutor.api_urls')),
        
        # 4. Quiz Core (Question Bank) - FIXED: Use REST API
        path('quiz/', include('quiz_core.api_urls')),
        
        # 5. Exam Management (Comprehensive Assessments)
        path('exams/', include('exam_management.api_urls')),
         # Health check
        path('health/', include('quiz_app.health_urls')),
        
        # 6. Resources (Files, Collections, Analytics)
        path('resources/', include('resources.api_urls')),
        
        # 7. Research (Academic Projects, Publications) - ADDED
        path('research/', include('research.api_urls')),
    ])),
    
    # ==================== LEGACY API ENDPOINTS (BACKWARD COMPATIBILITY) ====================
    #path('api/user/', include(('user_profiles.api_urls', 'user_profiles_api'), namespace='user_profiles_api')),
    path('api/auth/', include('dj_rest_auth.urls')),
    path('api/auth/registration/', include('dj_rest_auth.registration.urls')),
    #path('api/', include('learning.api_urls')),
    #path('api/jwt/', include('auth_api_urls')),
    
    # ==================== HEALTH & MONITORING ====================
    path('metrics/', include('django_prometheus.urls')),  # Prometheus metrics
    
    # ==================== API DOCUMENTATION ====================
    re_path(r'^swagger(?P<format>\.json|\.yaml)$', 
            schema_view.without_ui(cache_timeout=0), 
            name='schema-json'),
    path('swagger/', 
         schema_view.with_ui('swagger', cache_timeout=0), 
         name='schema-swagger-ui'),
    # path('redoc/', 
    #      schema_view.with_ui('redoc', cache_timeout=0), 
    #      name='schema-redoc'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),

    # ==================== WEB VIEWS (Django Templates - Optional) ====================
    # path('quiz/', include('quiz_core.urls', namespace='quiz_core')),
    # path('exams/', include('exam_management.urls', namespace='exam_management')),
    # path('accounts/', include('user_profiles.urls', namespace='user_profiles')),
    # path('resources/', include('resources.urls', namespace='resources')),
    # path('tutor/', include('ai_tutor.urls', namespace='ai_tutor')),
    # path('notebooks/', include('notebook_generator.urls')),
    # path('learn/', include('learning.urls', namespace='learning')),
    # path('research/', include('research.urls')),
    
    # ==================== ADDITIONAL TOOLS ====================
    path('ckeditor/', include('ckeditor_uploader.urls')),
    
]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)


# ==================== URL STRUCTURE DOCUMENTATION ====================
"""
COMPLETE API ENDPOINT MAP
=========================

BASE: /api/v1/

Authentication Endpoints:
- POST   /api/v1/auth/login/                  - User login
- POST   /api/v1/auth/logout/                 - User logout
- POST   /api/v1/auth/registration/           - User registration
- POST   /api/v1/auth/jwt/token/              - Get JWT token
- POST   /api/v1/auth/jwt/token/refresh/      - Refresh JWT

User Profiles (60+ endpoints):
- /api/v1/users/*                             - Complete user management

Learning (35 endpoints):
- /api/v1/learning/*                          - Courses, lessons, progress

AI Tutor (35+ endpoints):
- /api/v1/ai-tutor/*                          - Chat, RAG, sessions

Quiz Core (100+ endpoints):
- /api/v1/quiz/*                              - Question bank, quizzes

Exam Management (60+ endpoints):
- /api/v1/exams/*                             - Comprehensive exams

Resources (70+ endpoints):
- /api/v1/resources/*                         - Files, collections

Research (80+ endpoints):
- /api/v1/research/*                          - Projects, publications

Total: 500+ REST API Endpoints

Documentation:
- /swagger/                                    - Interactive API docs
- /redoc/                                      - Alternative API docs
- /swagger.json                                - OpenAPI spec (JSON)
- /swagger.yaml                                - OpenAPI spec (YAML)

Health & Monitoring:
- /health/                                     - Health check
- /health/readiness/                          - Readiness probe (K8s)
- /health/liveness/                           - Liveness probe (K8s)
- /metrics/                                    - Prometheus metrics
"""