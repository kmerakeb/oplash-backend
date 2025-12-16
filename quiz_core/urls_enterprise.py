# quiz_core/urls_enterprise.py
"""
Enterprise URL Configuration for Quiz Core
===========================================
Complete URL patterns for all enterprise features.
"""
from django.urls import path
from . import views

#app_name = 'quiz_core'

urlpatterns = [
    # ==================== QUESTION MANAGEMENT ====================
    
    # Question List & CRUD
    path('questions/', views.question_list, name='question_list'),
    path('questions/create/', views.question_create, name='question_create'),
    path('questions/<uuid:question_id>/', views.question_detail, name='question_detail'),
    path('questions/<uuid:question_id>/edit/', views.question_edit, name='question_edit'),
    path('questions/<uuid:question_id>/duplicate/', views.question_duplicate, name='question_duplicate'),
    path('questions/<uuid:question_id>/delete/', views.question_delete, name='question_delete'),
    path('questions/<uuid:question_id>/preview/', views.question_preview, name='question_preview'),
    path('questions/<uuid:question_id>/feedback/', views.question_feedback, name='question_feedback'),
    
    # Question AJAX
    path('questions/<uuid:question_id>/stats/', views.question_quick_stats, name='question_quick_stats'),
    path('questions/<uuid:question_id>/calculate-analytics/', views.calculate_analytics_ajax, name='calculate_analytics_ajax'),
    
    # ==================== ANALYTICS & REPORTING ====================
    
    # Analytics Dashboards
    path('analytics/', views.analytics_dashboard, name='analytics_dashboard'),
    path('analytics/question/<uuid:question_id>/', views.question_analytics_detail, name='question_analytics_detail'),
    path('analytics/category/', views.category_analytics, name='category_analytics_list'),
    path('analytics/category/<uuid:category_id>/', views.category_analytics, name='category_analytics_detail'),
    path('analytics/trends/', views.performance_trends, name='performance_trends'),
    
    # Reports
    path('reports/quality/', views.quality_report, name='quality_report'),
    path('reports/difficulty/', views.difficulty_report, name='difficulty_report'),
    path('reports/feedback/', views.feedback_report, name='feedback_report'),
    
    # Analytics Export/API
    path('analytics/data.json', views.analytics_data_json, name='analytics_data_json'),
    path('analytics/export.csv', views.export_analytics_csv, name='export_analytics_csv'),
    path('analytics/recalculate-all/', views.recalculate_all_analytics, name='recalculate_all_analytics'),
    
    # ==================== REVIEW & COLLABORATION ====================
    
    # Review System
    path('reviews/', views.review_dashboard, name='review_dashboard'),
    path('reviews/list/', views.review_list, name='review_list'),
    path('reviews/<uuid:question_id>/submit/', views.review_question, name='review_question'),
    path('reviews/stats.json', views.review_stats_json, name='review_stats_json'),
    
    # Comments
    path('questions/<uuid:question_id>/comments/', views.comment_list, name='comment_list'),
    path('questions/<uuid:question_id>/comments/add/', views.comment_add, name='comment_add'),
    path('comments/<uuid:comment_id>/resolve/', views.comment_resolve, name='comment_resolve'),
    path('comments/<uuid:comment_id>/vote/', views.comment_vote, name='comment_vote'),
    
    # Feedback Management
    path('feedback/', views.feedback_dashboard, name='feedback_dashboard'),
    path('feedback/<uuid:feedback_id>/resolve/', views.feedback_resolve, name='feedback_resolve'),
    
    # ==================== QUESTION POOLS ====================
    
    # Pool Management
    path('pools/', views.pool_list, name='pool_list'),
    path('pools/create/', views.pool_create, name='pool_create'),
    path('pools/<uuid:pool_id>/', views.pool_detail, name='pool_detail'),
    path('pools/<uuid:pool_id>/edit/', views.pool_edit, name='pool_edit'),
    path('pools/<uuid:pool_id>/add-questions/', views.pool_add_questions, name='pool_add_questions'),
    path('pools/<uuid:pool_id>/remove/<uuid:question_id>/', views.pool_remove_question, name='pool_remove_question'),
    path('pools/<uuid:pool_id>/reorder/', views.pool_reorder, name='pool_reorder'),
    path('pools/<uuid:pool_id>/delete/', views.pool_delete, name='pool_delete'),
    
    # ==================== IMPORT & EXPORT ====================
    
    # Import
    path('import/', views.import_questions, name='import_questions'),
    path('import/<uuid:import_id>/status/', views.import_status, name='import_status'),
    
    # Export
    path('export/', views.export_questions, name='export_questions'),
    path('export/select/', views.select_questions_for_export, name='select_questions_for_export'),
]

"""
URL Pattern Summary
===================

Total URLs: 44

By Category:
- Question Management: 10 URLs
- Analytics & Reporting: 11 URLs
- Review & Collaboration: 10 URLs
- Question Pools: 8 URLs
- Import & Export: 4 URLs

URL Naming Convention:
- List views: {model}_list
- Detail views: {model}_detail
- Create views: {model}_create
- Edit views: {model}_edit
- Delete views: {model}_delete
- AJAX views: {action}_ajax or {view}_json
- Reports: {topic}_report
- Dashboards: {topic}_dashboard

All URLs use UUID-based identifiers for security.
"""
