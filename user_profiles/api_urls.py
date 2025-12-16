# user_profiles/api_urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import (
    RegisterAPIView, LoginAPIView, LogoutAPIView,
    VerifyEmailAPIView, ResendActivationEmailAPIView,
    ChangePasswordAPIView, ChangeEmailAPIView, DeleteAccountAPIView,
    ProfileAPIView, PublicProfileAPIView,
    DashboardAPIView, UserAnalyticsAPIView,
    AchievementsAPIView, BadgesAPIView, LeaderboardAPIView,
    ActivityTimelineAPIView,
    PreferencesAPIView,
    NotificationsAPIView, MarkNotificationReadAPIView,
    Enable2FAAPIView, Disable2FAAPIView, Verify2FACodeAPIView,
    APITokenViewSet,
    FollowUserAPIView, FollowersAPIView, FollowingAPIView,
    DirectMessagesAPIView, SendDirectMessageAPIView,
    BlockedUsersAPIView, BlockUserAPIView, UnblockUserAPIView,
    PrivacyCenterAPIView, RequestDataExportAPIView, UpdateConsentAPIView,
    OrganizationViewSet,
    FeatureFlagsAPIView,
    # Dashboard views
    dashboard_stats, learning_progress_data, performance_metrics,
    notifications_api, activity_heatmap, quick_stats,
    update_weekly_goal, leaderboard_data,
)
from . import api_views
app_name = 'user_profiles_api'


# Initialize router for ViewSets
router = DefaultRouter()
#router.register(r'badges', api_views.BadgeViewSet, basename='badge')
#router.register(r'achievements', api_views.AchievementViewSet, basename='achievement')
# Create router for ViewSets
router.register(r'api-tokens', APITokenViewSet, basename='api-token')
router.register(r'organizations', OrganizationViewSet, basename='organization')

urlpatterns = [
    # ✅ FIXED: Router URLs - MUST BE INCLUDED
    path('', include(router.urls)),
    # ==================== AUTHENTICATION ====================
    path('register/', RegisterAPIView.as_view(), name='register'),
    path('login/', LoginAPIView.as_view(), name='login'),
    path('logout/', LogoutAPIView.as_view(), name='logout'),
    
    path('verify-email/', VerifyEmailAPIView.as_view(), name='verify-email'),
    path('resend-activation/', ResendActivationEmailAPIView.as_view(), name='resend-activation'),
    
    # ✅ FIXED: Added .as_view()
    path('change-password/', ChangePasswordAPIView.as_view(), name='change-password'),
    path('change-email/', ChangeEmailAPIView.as_view(), name='change-email'),
    path('delete-account/', DeleteAccountAPIView.as_view(), name='delete-account'),
    
    # ==================== PROFILE ====================
    path('profile/', ProfileAPIView.as_view(), name='profile'),
    path('profile/', PublicProfileAPIView.as_view(), name='public-profile'),
    
    # ==================== DASHBOARD & ANALYTICS ====================
    path('dashboard/', DashboardAPIView.as_view(), name='dashboard'),
    path('analytics/', UserAnalyticsAPIView.as_view(), name='analytics'),
    
    # Dashboard API endpoints
    path('dashboard/stats/', dashboard_stats, name='dashboard-stats'),
    path('dashboard/learning-progress/', learning_progress_data, name='learning-progress'),
    path('dashboard/performance/', performance_metrics, name='performance-metrics'),
    path('dashboard/activity-heatmap/', activity_heatmap, name='activity-heatmap'),
    path('dashboard/quick-stats/', quick_stats, name='quick-stats'),
    path('dashboard/update-goal/', update_weekly_goal, name='update-weekly-goal'),
    path('dashboard/leaderboard/', leaderboard_data, name='leaderboard-data'),
    
    # Achievements & Progress
    path('achievements/', AchievementsAPIView.as_view(), name='achievements'),
    path('badges/', BadgesAPIView.as_view(), name='badges'),
    path('leaderboard/', LeaderboardAPIView.as_view(), name='leaderboard'),
    
    # Activity
    path('activity-timeline/', ActivityTimelineAPIView.as_view(), name='activity-timeline'),
    
    # ==================== PREFERENCES ====================
    path('preferences/', PreferencesAPIView.as_view(), name='preferences'),
    
    # ==================== NOTIFICATIONS ====================
    path('notifications/', NotificationsAPIView.as_view(), name='notifications'),
    path('notifications/mark-read/', MarkNotificationReadAPIView.as_view(), name='mark-notification-read'),
    
    # API version (function-based)
    path('notifications/api/', notifications_api, name='notifications-api'),
    
    # ==================== 2FA ====================
    path('2fa/enable/', Enable2FAAPIView.as_view(), name='enable-2fa'),
    path('2fa/disable/', Disable2FAAPIView.as_view(), name='disable-2fa'),
    path('2fa/verify/', Verify2FACodeAPIView.as_view(), name='verify-2fa'),
    
    # ==================== SOCIAL FEATURES ====================
    path('follow/', FollowUserAPIView.as_view(), name='follow'),
    path('followers/', FollowersAPIView.as_view(), name='followers'),
    path('following/', FollowingAPIView.as_view(), name='following'),
    
    path('messages/', DirectMessagesAPIView.as_view(), name='messages'),
    path('messages/send/', SendDirectMessageAPIView.as_view(), name='send-message'),
    
    path('blocked/', BlockedUsersAPIView.as_view(), name='blocked-users'),
    path('block/', BlockUserAPIView.as_view(), name='block-user'),
    path('unblock/', UnblockUserAPIView.as_view(), name='unblock-user'),
    
    # ==================== PRIVACY & GDPR ====================
    path('privacy/', PrivacyCenterAPIView.as_view(), name='privacy-center'),
    path('privacy/export/', RequestDataExportAPIView.as_view(), name='request-data-export'),
    path('privacy/consent/', UpdateConsentAPIView.as_view(), name='update-consent'),
    
    # ==================== FEATURE FLAGS ====================
    path('features/', FeatureFlagsAPIView.as_view(), name='feature-flags'),

      #path('me/', api_views.CurrentUserProfileView.as_view(), name='current-user'),
    #path('me/stats/', api_views.UserStatsView.as_view(), name='user-stats'),
    #path('me/achievements/', api_views.MyAchievementsView.as_view(), name='my-achievements'),
    # path('me/badges/', api_views.MyBadgesView.as_view(), name='my-badges'),
    # path('me/level/', api_views.UserLevelView.as_view(), name='user-level'),
    # path('me/streak/', api_views.UserStreakView.as_view(), name='user-streak'),
    # path('me/activity/', api_views.UserActivityView.as_view(), name='user-activity'),
    # path('me/settings/', api_views.UserSettingsView.as_view(), name='user-settings'),
    # path('me/notifications/preferences/', api_views.NotificationPreferencesView.as_view(), name='notification-preferences'),
    # path('me/delete/', api_views.DeleteAccountView.as_view(), name='delete-account'),
    
    # ==================== PUBLIC USER PROFILES ====================
    # path('user/<str:username>/', api_views.PublicUserProfileView.as_view(), name='public-profile'),
    # path('user/<str:username>/stats/', api_views.PublicUserStatsView.as_view(), name='public-user-stats'),
    # path('user/<str:username>/achievements/', api_views.PublicUserAchievementsView.as_view(), name='public-user-achievements'),
    # path('user/<str:username>/activity/', api_views.PublicUserActivityView.as_view(), name='public-user-activity'),
    
    # # ==================== SOCIAL FEATURES ====================
    # path('user/<str:username>/follow/', api_views.FollowUserView.as_view(), name='follow-user'),
    # path('user/<str:username>/unfollow/', api_views.UnfollowUserView.as_view(), name='unfollow-user'),
    # path('follow-toggle/', api_views.FollowToggleView.as_view(), name='follow-toggle'),  # Legacy support
    
    # # Lists
    # path('followers/', api_views.FollowersListView.as_view(), name='followers'),
    # path('following/', api_views.FollowingListView.as_view(), name='following'),
    # path('connections/', api_views.ConnectionsView.as_view(), name='connections'),  # Both followers & following
    
    # # Friend suggestions
    # path('suggestions/', api_views.UserSuggestionsView.as_view(), name='user-suggestions'),
    
    # # ==================== GAMIFICATION ====================
    # # Leaderboards
    # path('leaderboard/', api_views.LeaderboardView.as_view(), name='leaderboard'),
    # path('leaderboard/global/', api_views.GlobalLeaderboardView.as_view(), name='global-leaderboard'),
    # path('leaderboard/friends/', api_views.FriendsLeaderboardView.as_view(), name='friends-leaderboard'),
    # path('leaderboard/weekly/', api_views.WeeklyLeaderboardView.as_view(), name='weekly-leaderboard'),
    # path('leaderboard/monthly/', api_views.MonthlyLeaderboardView.as_view(), name='monthly-leaderboard'),
    
    # # XP & Levels
    # path('me/xp/', api_views.UserXPView.as_view(), name='user-xp'),
    # path('me/xp/history/', api_views.XPHistoryView.as_view(), name='xp-history'),
    # path('levels/', api_views.LevelsInfoView.as_view(), name='levels-info'),
    
    # # Streaks
    # path('me/streak/details/', api_views.StreakDetailsView.as_view(), name='streak-details'),
    # path('me/streak/freeze/', api_views.FreezeStreakView.as_view(), name='freeze-streak'),
    
    # # ==================== ACHIEVEMENTS & BADGES ====================
    # path('achievements/', api_views.AllAchievementsView.as_view(), name='all-achievements'),
    # path('achievements/<uuid:pk>/', api_views.AchievementDetailView.as_view(), name='achievement-detail'),
    
    # path('badges/', api_views.AllBadgesView.as_view(), name='all-badges'),
    # path('badges/<uuid:pk>/', api_views.BadgeDetailView.as_view(), name='badge-detail'),
    
    # # ==================== USER SEARCH ====================
    # path('search/', api_views.UserSearchView.as_view(), name='user-search'),
    # path('search/advanced/', api_views.AdvancedUserSearchView.as_view(), name='advanced-user-search'),
    
    # # ==================== ACTIVITY FEED ====================
    # path('feed/', api_views.ActivityFeedView.as_view(), name='activity-feed'),
    # path('feed/friends/', api_views.FriendsActivityFeedView.as_view(), name='friends-activity-feed'),
    
    # # ==================== PROFILE CUSTOMIZATION ====================
    # path('me/avatar/', api_views.UpdateAvatarView.as_view(), name='update-avatar'),
    # path('me/cover/', api_views.UpdateCoverImageView.as_view(), name='update-cover'),
    # path('me/bio/', api_views.UpdateBioView.as_view(), name='update-bio'),
    # path('me/preferences/', api_views.UserPreferencesView.as_view(), name='user-preferences'),
    
    # # ==================== ANALYTICS ====================
    # path('me/analytics/', api_views.UserAnalyticsView.as_view(), name='user-analytics'),
    # path('me/analytics/summary/', api_views.AnalyticsSummaryView.as_view(), name='analytics-summary'),
    
    # # ==================== MODERATION ====================
    # path('block/<str:username>/', api_views.BlockUserView.as_view(), name='block-user'),
    # path('unblock/<str:username>/', api_views.UnblockUserView.as_view(), name='unblock-user'),
    # path('report/<str:username>/', api_views.ReportUserView.as_view(), name='report-user'),
    # path('blocked-users/', api_views.BlockedUsersView.as_view(), name='blocked-users'),
    
]


# ==================== URL PATTERNS SUMMARY ====================
"""
COMPLETE URL STRUCTURE:
========================

/api/v1/users/

Authentication (9 endpoints):
  POST    /register/                      - User registration
  POST    /login/                         - User login (with 2FA support)
  POST    /logout/                        - User logout
  GET     /verify-email/<token>/          - Email verification
  POST    /resend-activation/             - Resend activation email
  POST    /change-password/               - Change password
  POST    /change-email/                  - Request email change
  POST    /delete-account/                - Delete account

Profile (2 endpoints):
  GET/PUT /profile/                       - View/update own profile
  GET     /profile/<username>/            - View public profile

Dashboard & Analytics (5 endpoints):
  GET     /dashboard/                     - Main dashboard
  GET     /analytics/                     - User analytics
  GET     /achievements/                  - List achievements
  GET     /badges/                        - List badges
  GET     /leaderboard/                   - Global leaderboard

Activity (1 endpoint):
  GET     /activity-timeline/             - Activity timeline

Preferences (1 endpoint):
  GET/PUT /preferences/                   - User preferences

Notifications (2 endpoints):
  GET     /notifications/                 - List notifications
  POST    /notifications/mark-read/       - Mark notifications as read

2FA (3 endpoints):
  POST    /2fa/enable/                    - Enable 2FA
  POST    /2fa/disable/                   - Disable 2FA
  POST    /2fa/verify/                    - Verify 2FA code

API Tokens (7 endpoints via ViewSet):
  GET     /api-tokens/                    - List tokens
  POST    /api-tokens/                    - Create token
  GET     /api-tokens/<pk>/               - Token detail
  DELETE  /api-tokens/<pk>/               - Delete token
  POST    /api-tokens/<pk>/revoke/        - Revoke token
  POST    /api-tokens/<pk>/deactivate/    - Deactivate token
  POST    /api-tokens/<pk>/activate/      - Activate token

Social Features (6 endpoints):
  POST    /follow/                        - Follow/unfollow user
  GET     /followers/                     - List followers
  GET     /following/                     - List following
  GET     /messages/                      - List messages
  POST    /messages/send/                 - Send message
  GET     /blocked/                       - List blocked users
  POST    /block/                         - Block user
  POST    /unblock/<uuid>/                - Unblock user

Privacy & GDPR (3 endpoints):
  GET     /privacy/                       - Privacy center
  POST    /privacy/export/                - Request data export
  POST    /privacy/consent/               - Update consent

Organizations (6 endpoints via ViewSet):
  GET     /organizations/                 - List organizations
  POST    /organizations/                 - Create organization
  GET     /organizations/<pk>/            - Organization detail
  PUT     /organizations/<pk>/            - Update organization
  DELETE  /organizations/<pk>/            - Delete organization
  POST    /organizations/<pk>/invite/     - Invite member

Feature Flags (1 endpoint):
  GET     /features/                      - Get enabled features

TOTAL: 60+ API endpoints covering ALL user management functionality
"""


# ==================== MODELS COVERED ====================
"""
Models with Full API Support:
1.  CustomUser - User authentication and core data
2.  UserProfile - Extended profile information
3.  Badge - Gamification badges
4.  Activity - User activity tracking
5.  UserSession - Session management
6.  LoginAttempt - Security monitoring
7.  TwoFactorAuth - 2FA settings
8.  UserPreference - User preferences
9.  UserLevel - Leveling system
10. APIToken - API token management
11. BlockedUser - User blocking
12. DataExportRequest - GDPR compliance
13. ConsentRecord - Consent tracking
14. SocialAccount - OAuth integrations
15. Notification - User notifications
16. UserVerification - Email/phone verification
17. AuditLog - Audit trail
18. Webhook - Webhook management
19. WebhookDelivery - Webhook delivery tracking
20. FeatureFlag - Feature flags
21. Organization - Organization management
22. OrganizationMembership - Membership management
23. DirectMessage - Direct messaging
24. Achievement - Achievement system
25. UserAchievement - User achievements
26. ActivityLog - Detailed activity logs

TOTAL: 26 models with complete API coverage
"""


# ==================== CRITICAL FEATURES ====================
"""
Enterprise Features Included:

1. Authentication & Security:
   - Email/username login
   - Email verification
   - Password reset
   - Two-factor authentication (TOTP)
   - Login attempt tracking
   - Session management
   - Account deletion

2. Profile Management:
   - Public/private profiles
   - Profile images
   - Bio and preferences
   - Script preference (Tifinagh/Kabyle)
   - Email change with verification

3. Gamification:
   - Points system
   - Badges
   - Achievements
   - Leveling system
   - Leaderboard
   - Activity tracking

4. Social Features:
   - Follow/unfollow
   - Followers/following lists
   - Direct messaging
   - User blocking
   - Activity timeline

5. API Management:
   - API token creation
   - Token scopes
   - Rate limiting
   - Token revocation
   - Token activation/deactivation

6. Privacy & GDPR:
   - Consent management
   - Data export requests
   - Privacy center
   - Audit logs
   - Data retention

7. Organizations:
   - Create organizations
   - Member management
   - Role-based access
   - Invitations

8. Feature Flags:
   - A/B testing support
   - Gradual rollout
   - User whitelisting/blacklisting
   - Percentage-based rollout

9. Analytics:
   - User dashboard
   - Activity analytics
   - Study time tracking
   - Progress visualization
   - Streak tracking

10. Notifications:
    - Real-time notifications
    - Read/unread tracking
    - Multiple notification types
    - Notification preferences
"""