# resources/api_urls_complete.py
"""
Resources API URLs - Complete Enterprise Edition
================================================
All endpoints for training materials and articles.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import api_views

# Initialize router for ViewSets
router = DefaultRouter()
router.register(r'trainings', api_views.TrainingViewSet, basename='training')
router.register(r'articles', api_views.ArticleViewSet, basename='article')

app_name = 'resources'

urlpatterns = [
    # ==================== TRAININGS ====================
    path('trainings/', api_views.TrainingListView.as_view(), name='training-list'),
    path('trainings/<uuid:pk>/', api_views.TrainingDetailView.as_view(), name='training-detail'),
    path('trainings/<uuid:training_id>/complete/', api_views.CompleteTrainingView.as_view(), name='training-complete'),
    path('trainings/<uuid:training_id>/progress/', api_views.TrainingProgressView.as_view(), name='training-progress'),
    path('trainings/<uuid:training_id>/start/', api_views.StartTrainingView.as_view(), name='training-start'),
    
    # My trainings
    path('my-trainings/', api_views.MyTrainingsView.as_view(), name='my-trainings'),
    path('my-trainings/in-progress/', api_views.InProgressTrainingsView.as_view(), name='in-progress-trainings'),
    path('my-trainings/completed/', api_views.CompletedTrainingsView.as_view(), name='completed-trainings'),
    
    # Training stats
    path('trainings/<uuid:training_id>/stats/', api_views.TrainingStatsView.as_view(), name='training-stats'),
    
    # Featured & Recommended
    path('trainings/featured/', api_views.FeaturedTrainingsView.as_view(), name='featured-trainings'),
    path('trainings/recommended/', api_views.RecommendedTrainingsView.as_view(), name='recommended-trainings'),
    path('trainings/popular/', api_views.PopularTrainingsView.as_view(), name='popular-trainings'),
    
    # By difficulty
    path('trainings/beginner/', api_views.BeginnerTrainingsView.as_view(), name='beginner-trainings'),
    path('trainings/intermediate/', api_views.IntermediateTrainingsView.as_view(), name='intermediate-trainings'),
    path('trainings/advanced/', api_views.AdvancedTrainingsView.as_view(), name='advanced-trainings'),
    
    # ==================== ARTICLES ====================
    path('articles/', api_views.ArticleListView.as_view(), name='article-list'),
    path('articles/<uuid:pk>/', api_views.ArticleDetailView.as_view(), name='article-detail'),
    
    # Article interactions
    path('articles/<uuid:article_id>/view/', api_views.RecordArticleViewView.as_view(), name='article-view'),
    path('articles/<uuid:article_id>/share/', api_views.ShareArticleView.as_view(), name='article-share'),
    path('articles/<uuid:article_id>/bookmark/', api_views.ToggleBookmarkView.as_view(), name='article-bookmark'),
    path('articles/<uuid:article_id>/like/', api_views.LikeArticleView.as_view(), name='article-like'),
    
    # Reading progress
    path('articles/<uuid:article_id>/progress/', api_views.UpdateReadingProgressView.as_view(), name='reading-progress'),
    
    # My articles
    path('articles/bookmarked/', api_views.BookmarkedArticlesView.as_view(), name='bookmarked-articles'),
    path('articles/reading-list/', api_views.ReadingListView.as_view(), name='reading-list'),
    path('articles/read/', api_views.ReadArticlesView.as_view(), name='read-articles'),
    path('articles/shared-with-me/', api_views.SharedArticlesView.as_view(), name='shared-articles'),
    
    # Article discovery
    path('articles/trending/', api_views.TrendingArticlesView.as_view(), name='trending-articles'),
    path('articles/popular/', api_views.PopularArticlesView.as_view(), name='popular-articles'),
    path('articles/recommended/', api_views.RecommendedArticlesView.as_view(), name='recommended-articles'),
    path('articles/latest/', api_views.LatestArticlesView.as_view(), name='latest-articles'),
    
    # By category
    path('articles/by-category/<uuid:category_id>/', api_views.ArticlesByCategoryView.as_view(), name='articles-by-category'),
    
    # By tags
    path('articles/by-tag/<str:tag>/', api_views.ArticlesByTagView.as_view(), name='articles-by-tag'),
    
    # ==================== SEARCH ====================
    path('search/', api_views.ResourceSearchView.as_view(), name='resource-search'),
    path('search/trainings/', api_views.SearchTrainingsView.as_view(), name='search-trainings'),
    path('search/articles/', api_views.SearchArticlesView.as_view(), name='search-articles'),
    
    # ==================== CATEGORIES & TAGS ====================
    path('categories/', api_views.ResourceCategoriesView.as_view(), name='resource-categories'),
    path('categories/<uuid:category_id>/', api_views.CategoryDetailView.as_view(), name='category-detail'),
    path('categories/<uuid:category_id>/resources/', api_views.CategoryResourcesView.as_view(), name='category-resources'),
    
    path('tags/', api_views.PopularTagsView.as_view(), name='popular-tags'),
    path('tags/search/', api_views.SearchTagsView.as_view(), name='search-tags'),
    
    # ==================== ANALYTICS ====================
    path('analytics/overview/', api_views.ResourceAnalyticsView.as_view(), name='resource-analytics'),
    path('analytics/reading-time/', api_views.ReadingTimeAnalyticsView.as_view(), name='reading-time-analytics'),
    path('analytics/engagement/', api_views.EngagementAnalyticsView.as_view(), name='engagement-analytics'),
    
    # ==================== RECOMMENDATIONS ====================
    path('recommendations/for-you/', api_views.PersonalizedRecommendationsView.as_view(), name='personalized-recommendations'),
    path('recommendations/related/<uuid:resource_id>/', api_views.RelatedResourcesView.as_view(), name='related-resources'),
    
    # ==================== COLLECTIONS ====================
    # Future feature: User-created collections of resources
    # path('collections/', ...),
    
    # ==================== ADMIN/MANAGEMENT ====================
    # These might need admin permissions
    path('manage/trainings/publish/<uuid:training_id>/', api_views.PublishTrainingView.as_view(), name='publish-training'),
    path('manage/articles/publish/<uuid:article_id>/', api_views.PublishArticleView.as_view(), name='publish-article'),
    
    # ==================== ROUTER URLS ====================
    path('', include(router.urls)),
]
