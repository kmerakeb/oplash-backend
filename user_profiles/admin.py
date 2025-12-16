# user_profiles/admin.py
"""
Admin Configuration for User Profiles
======================================
Comprehensive admin interfaces for managing users, profiles, badges, and activities.
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from django.db.models import Count, Q
from django.urls import reverse
from django.utils.safestring import mark_safe

from .models import CustomUser, UserProfile, Badge, Activity
from .models import (
    UserSession,
    LoginAttempt,
    TwoFactorAuth,
    UserPreference,
    UserLevel,
    APIToken,
    BlockedUser,
    DataExportRequest,
    ConsentRecord,
)

# ==================== CUSTOM USER ADMIN ====================

@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    """Enhanced admin interface for CustomUser model."""
    
    model = CustomUser
    
    list_display = (
        'username',
        'email',
        'get_full_name_display',
        'role',
        'is_active',
        'is_staff',
        'date_joined',
        'last_login'
    )
    
    list_filter = (
        'role',
        'is_active',
        'is_staff',
        'is_superuser',
        'date_joined',
        'last_login'
    )
    
    search_fields = (
        'username',
        'email',
        'first_name',
        'last_name',
        'uuid'
    )
    
    ordering = ('-date_joined',)
    
    readonly_fields = (
        'uuid',
        'date_joined',
        'last_login',
        'get_profile_link'
    )
    
    fieldsets = (
        (_('Account Information'), {
            'fields': ('uuid', 'username', 'password')
        }),
        (_('Personal Information'), {
            'fields': ('first_name', 'last_name', 'email')
        }),
        (_('Role & Permissions'), {
            'fields': ('role', 'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')
        }),
        (_('Important Dates'), {
            'fields': ('last_login', 'date_joined'),
            'classes': ('collapse',)
        }),
        (_('Related Profile'), {
            'fields': ('get_profile_link',),
            'classes': ('collapse',)
        }),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'role', 'password1', 'password2'),
        }),
    )
    
    def get_full_name_display(self, obj):
        """Display full name or username."""
        return obj.get_full_name()
    get_full_name_display.short_description = _('Full Name')
    
    def get_profile_link(self, obj):
        """Link to user's profile in admin."""
        try:
            profile = obj.userprofile
            url = reverse('admin:user_profiles_userprofile_change', args=[profile.pk])
            return format_html('<a href="{}">{}</a>', url, _('View Profile'))
        except UserProfile.DoesNotExist:
            return _('No profile')
    get_profile_link.short_description = _('Profile')
    
    def get_queryset(self, request):
        """Optimize queryset with related data."""
        queryset = super().get_queryset(request)
        return queryset.select_related('userprofile')


# ==================== USER PROFILE ADMIN ====================

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    """Comprehensive admin interface for UserProfile model."""
    
    list_display = (
        'get_username',
        'get_email',
        'get_profile_image_display',
        'email_verified',
        'mentor_verified',
        'points',
        'badge_count_display',
        'followers_count_display',
        'created_at'
    )
    
    list_filter = (
        'email_verified',
        'mentor_verified',
        'is_profile_public',
        'script_preference',
        'created_at',
        'updated_at'
    )
    
    search_fields = (
        'user__username',
        'user__email',
        'user__first_name',
        'user__last_name',
        'country',
        'bio'
    )
    
    readonly_fields = (
        'uuid',
        'created_at',
        'updated_at',
        'get_user_link',
        'get_profile_image_display',
        'badge_count_display',
        'followers_count_display',
        'following_count_display'
    )
    
    filter_horizontal = ('badges', 'followers')
    
    fieldsets = (
        (_('User Account'), {
            'fields': ('uuid', 'get_user_link', 'user')
        }),
        (_('Personal Information'), {
            'fields': (
                'bio',
                'get_profile_image_display',
                'profile_image',
                'date_of_birth',
                'country'
            )
        }),
        (_('Preferences'), {
            'fields': ('script_preference',)
        }),
        (_('Gamification'), {
            'fields': ('points', 'badges', 'badge_count_display'),
            'classes': ('collapse',)
        }),
        (_('Verification'), {
            'fields': ('email_verified', 'mentor_verified')
        }),
        (_('Social'), {
            'fields': (
                'followers',
                'followers_count_display',
                'following_count_display'
            ),
            'classes': ('collapse',)
        }),
        (_('Privacy Settings'), {
            'fields': (
                'is_profile_public',
                'show_email_publicly',
                'show_phone_publicly',
                'show_birthday',
                'show_location',
                'allow_search_engines'
            ),
            'classes': ('collapse',)
        }),
        (_('Timestamps'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_username(self, obj):
        """Get username from related user."""
        return obj.user.username
    get_username.short_description = _('Username')
    get_username.admin_order_field = 'user__username'
    
    def get_email(self, obj):
        """Get email from related user."""
        return obj.user.email
    get_email.short_description = _('Email')
    get_email.admin_order_field = 'user__email'
    
    def get_user_link(self, obj):
        """Link to user's account in admin."""
        url = reverse('admin:user_profiles_customuser_change', args=[obj.user.pk])
        return format_html('<a href="{}">{}</a>', url, obj.user.username)
    get_user_link.short_description = _('User Account')
    
    def get_profile_image_display(self, obj):
        """Display profile image thumbnail."""
        if obj.profile_image:
            return mark_safe(
                f'<img src="{obj.profile_image.url}" '
                f'style="max-height: 100px; max-width: 100px; border-radius: 50%;" />'
            )
        return _('No image')
    get_profile_image_display.short_description = _('Profile Picture')
    
    def badge_count_display(self, obj):
        """Display badge count."""
        count = obj.badges.count()
        return format_html('<strong>{}</strong> badges', count)
    badge_count_display.short_description = _('Badges')
    
    def followers_count_display(self, obj):
        """Display followers count."""
        return obj.followers_count
    followers_count_display.short_description = _('Followers')
    
    def following_count_display(self, obj):
        """Display following count."""
        return obj.following_count
    following_count_display.short_description = _('Following')
    
    def get_queryset(self, request):
        """Optimize queryset with related data."""
        queryset = super().get_queryset(request)
        return queryset.select_related('user').prefetch_related('badges', 'followers')
    
    actions = ['verify_email', 'verify_mentor', 'reset_points']
    
    def verify_email(self, request, queryset):
        """Bulk action to verify emails."""
        updated = queryset.update(email_verified=True)
        self.message_user(request, _(f'{updated} profiles verified.'))
    verify_email.short_description = _('Verify email for selected profiles')
    
    def verify_mentor(self, request, queryset):
        """Bulk action to verify mentors."""
        updated = queryset.update(mentor_verified=True)
        self.message_user(request, _(f'{updated} mentors verified.'))
    verify_mentor.short_description = _('Verify as mentor for selected profiles')
    
    def reset_points(self, request, queryset):
        """Bulk action to reset points."""
        updated = queryset.update(points=0)
        self.message_user(request, _(f'Points reset for {updated} profiles.'))
    reset_points.short_description = _('Reset points for selected profiles')


# ==================== BADGE ADMIN ====================

@admin.register(Badge)
class BadgeAdmin(admin.ModelAdmin):
    """Comprehensive admin interface for Badge model."""
    
    list_display = (
        'name',
        'badge_type',
        'get_icon_display',
        'is_active',
        'awarded_count',
        'created_at'
    )
    
    list_filter = (
        'badge_type',
        'is_active',
        'created_at'
    )
    
    search_fields = (
        'name',
        'description',
        'uuid'
    )
    
    readonly_fields = (
        'uuid',
        'created_at',
        'updated_at',
        'get_icon_display',
        'awarded_count'
    )
    
    filter_horizontal = ('specific_topics',)
    
    raw_id_fields = ('specific_exam', 'specific_topic', 'category')
    
    fieldsets = (
        (_('Basic Information'), {
            'fields': (
                'uuid',
                'name',
                'badge_type',
                'description',
                'get_icon_display',
                'icon',
                'is_active'
            )
        }),
        (_('Basic Requirements'), {
            'fields': (
                'required_min_score',
                'required_attempts'
            ),
            'classes': ('collapse',)
        }),
        (_('Learning Criteria'), {
            'fields': (
                'min_topics_completed',
                'min_subcategories_completed'
            ),
            'classes': ('collapse',)
        }),
        (_('Exam Criteria'), {
            'fields': (
                'min_score_percent',
                'min_exams_required',
                'specific_exam'
            ),
            'classes': ('collapse',)
        }),
        (_('Topic Criteria'), {
            'fields': (
                'specific_topic',
                'specific_topics'
            ),
            'classes': ('collapse',)
        }),
        (_('Categorization'), {
            'fields': ('category',),
            'classes': ('collapse',)
        }),
        (_('Statistics'), {
            'fields': ('awarded_count',),
            'classes': ('collapse',)
        }),
        (_('Timestamps'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_icon_display(self, obj):
        """Display badge icon."""
        if obj.icon:
            return mark_safe(
                f'<img src="{obj.icon.url}" '
                f'style="max-height: 50px; max-width: 50px;" />'
            )
        return _('No icon')
    get_icon_display.short_description = _('Icon')
    
    def awarded_count(self, obj):
        """Count of users who have this badge."""
        count = obj.user_profiles.count()
        return format_html('<strong>{}</strong> users', count)
    awarded_count.short_description = _('Awarded To')
    
    def get_queryset(self, request):
        """Optimize queryset with annotations."""
        queryset = super().get_queryset(request)
        return queryset.annotate(
            awarded_to_count=Count('user_profiles')
        ).select_related('category', 'specific_exam', 'specific_topic')
    
    actions = ['activate_badges', 'deactivate_badges']
    
    def activate_badges(self, request, queryset):
        """Bulk action to activate badges."""
        updated = queryset.update(is_active=True)
        self.message_user(request, _(f'{updated} badges activated.'))
    activate_badges.short_description = _('Activate selected badges')
    
    def deactivate_badges(self, request, queryset):
        """Bulk action to deactivate badges."""
        updated = queryset.update(is_active=False)
        self.message_user(request, _(f'{updated} badges deactivated.'))
    deactivate_badges.short_description = _('Deactivate selected badges')


# ==================== ACTIVITY ADMIN ====================

@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    """Admin interface for Activity model."""
    
    list_display = (
        'get_username',
        'activity_type',
        'description',
        'get_category',
        'timestamp'
    )
    
    list_filter = (
        'activity_type',
        'timestamp',
        'category'
    )
    
    search_fields = (
        'user__username',
        'user__email',
        'description',
        'id'
    )
    
    readonly_fields = ('id', 'timestamp', 'get_user_link')
    
    date_hierarchy = 'timestamp'
    
    fieldsets = (
        (_('Activity Details'), {
            'fields': ('id', 'get_user_link', 'user', 'activity_type', 'description')
        }),
        (_('Related Data'), {
            'fields': ('category',)
        }),
        (_('Timestamp'), {
            'fields': ('timestamp',)
        }),
    )
    
    def get_username(self, obj):
        """Get username from related user."""
        return obj.user.username
    get_username.short_description = _('User')
    get_username.admin_order_field = 'user__username'
    
    def get_category(self, obj):
        """Get category name."""
        return obj.category.name if obj.category else '-'
    get_category.short_description = _('Category')
    get_category.admin_order_field = 'category__name'
    
    def get_user_link(self, obj):
        """Link to user's account in admin."""
        url = reverse('admin:user_profiles_customuser_change', args=[obj.user.pk])
        return format_html('<a href="{}">{}</a>', url, obj.user.username)
    get_user_link.short_description = _('User Account')
    
    def get_queryset(self, request):
        """Optimize queryset with related data."""
        queryset = super().get_queryset(request)
        return queryset.select_related('user', 'category')
    
    def has_add_permission(self, request):
        """Disable manual creation of activities."""
        return False

# user_profiles/admin_extended.py
"""
Admin Configuration for Extended Models
========================================
Admin interfaces for security, preferences, and advanced features.
"""



# ==================== USER SESSION ADMIN ====================

@admin.register(UserSession)
class UserSessionAdmin(admin.ModelAdmin):
    """Admin interface for user sessions."""
    
    list_display = (
        'get_username',
        'device_type',
        'ip_address',
        'get_location',
        'is_current',
        'is_active',
        'last_activity',
        'expires_at',
    )
    
    list_filter = (
        'device_type',
        'is_current',
        'created_at',
        'last_activity',
    )
    
    search_fields = (
        'user__username',
        'user__email',
        'ip_address',
        'session_key',
    )
    
    readonly_fields = (
        'id',
        'session_key',
        'ip_address',
        'user_agent',
        'device_type',
        'browser',
        'operating_system',
        'country',
        'city',
        'created_at',
        'last_activity',
    )
    
    date_hierarchy = 'created_at'
    
    fieldsets = (
        (_('Session Information'), {
            'fields': ('id', 'user', 'session_key', 'is_current', 'expires_at')
        }),
        (_('Device Details'), {
            'fields': ('device_type', 'browser', 'operating_system', 'user_agent')
        }),
        (_('Location'), {
            'fields': ('ip_address', 'country', 'city')
        }),
        (_('Timestamps'), {
            'fields': ('created_at', 'last_activity'),
            'classes': ('collapse',)
        }),
    )
    
    def get_username(self, obj):
        """Get username with link."""
        url = reverse('admin:user_profiles_customuser_change', args=[obj.user.pk])
        return format_html('<a href="{}">{}</a>', url, obj.user.username)
    get_username.short_description = _('User')
    get_username.admin_order_field = 'user__username'
    
    def get_location(self, obj):
        """Format location display."""
        if obj.country and obj.city:
            return f"{obj.city}, {obj.country}"
        return obj.country or '-'
    get_location.short_description = _('Location')
    
    def get_queryset(self, request):
        """Optimize queryset."""
        return super().get_queryset(request).select_related('user')
    
    actions = ['revoke_sessions']
    
    def revoke_sessions(self, request, queryset):
        """Bulk revoke sessions."""
        count = queryset.delete()[0]
        self.message_user(request, _(f'{count} sessions revoked.'))
    revoke_sessions.short_description = _('Revoke selected sessions')


# ==================== LOGIN ATTEMPT ADMIN ====================

@admin.register(LoginAttempt)
class LoginAttemptAdmin(admin.ModelAdmin):
    """Admin interface for login attempts."""
    
    list_display = (
        'get_username',
        'status',
        'ip_address',
        'get_location',
        'is_suspicious',
        'timestamp',
    )
    
    list_filter = (
        'status',
        'is_suspicious',
        'timestamp',
    )
    
    search_fields = (
        'username',
        'user__username',
        'user__email',
        'ip_address',
    )
    
    readonly_fields = (
        'id',
        'user',
        'username',
        'status',
        'ip_address',
        'user_agent',
        'country',
        'city',
        'failure_reason',
        'is_suspicious',
        'timestamp',
    )
    
    date_hierarchy = 'timestamp'
    
    fieldsets = (
        (_('Attempt Information'), {
            'fields': ('id', 'user', 'username', 'status', 'failure_reason', 'is_suspicious')
        }),
        (_('Location & Device'), {
            'fields': ('ip_address', 'country', 'city', 'user_agent')
        }),
        (_('Timestamp'), {
            'fields': ('timestamp',)
        }),
    )
    
    def get_username(self, obj):
        """Get username."""
        return obj.username
    get_username.short_description = _('Username')
    get_username.admin_order_field = 'username'
    
    def get_location(self, obj):
        """Format location display."""
        if obj.country and obj.city:
            return f"{obj.city}, {obj.country}"
        return obj.country or '-'
    get_location.short_description = _('Location')
    
    def has_add_permission(self, request):
        """Disable manual creation."""
        return False


# ==================== TWO-FACTOR AUTH ADMIN ====================

@admin.register(TwoFactorAuth)
class TwoFactorAuthAdmin(admin.ModelAdmin):
    """Admin interface for two-factor authentication."""
    
    list_display = (
        'get_username',
        'is_enabled',
        'method',
        'enabled_at',
        'last_used',
        'backup_codes_count',
    )
    
    list_filter = (
        'is_enabled',
        'method',
        'enabled_at',
    )
    
    search_fields = (
        'user__username',
        'user__email',
    )
    
    readonly_fields = (
        'id',
        'secret_key',
        'enabled_at',
        'last_used',
        'backup_codes_count',
    )
    
    fieldsets = (
        (_('User'), {
            'fields': ('id', 'user')
        }),
        (_('2FA Settings'), {
            'fields': ('is_enabled', 'method', 'enabled_at', 'last_used')
        }),
        (_('Security'), {
            'fields': ('secret_key', 'backup_codes_count'),
            'classes': ('collapse',)
        }),
    )
    
    def get_username(self, obj):
        """Get username with link."""
        url = reverse('admin:user_profiles_customuser_change', args=[obj.user.pk])
        return format_html('<a href="{}">{}</a>', url, obj.user.username)
    get_username.short_description = _('User')
    get_username.admin_order_field = 'user__username'
    
    def backup_codes_count(self, obj):
        """Count remaining backup codes."""
        return len(obj.backup_codes)
    backup_codes_count.short_description = _('Backup Codes Remaining')
    
    def get_queryset(self, request):
        """Optimize queryset."""
        return super().get_queryset(request).select_related('user')


# ==================== USER PREFERENCE ADMIN ====================

@admin.register(UserPreference)
class UserPreferenceAdmin(admin.ModelAdmin):
    """Admin interface for user preferences."""
    
    list_display = (
        'get_username',
        'theme',
        'language',
        'timezone',
        'email_notifications',
        'updated_at',
    )
    
    list_filter = (
        'theme',
        'language',
        'email_notifications',
        'push_notifications',
        'updated_at',
    )
    
    search_fields = (
        'user__username',
        'user__email',
    )
    
    readonly_fields = (
        'id',
        'created_at',
        'updated_at',
    )
    
    fieldsets = (
        (_('User'), {
            'fields': ('id', 'user')
        }),
        (_('Display Preferences'), {
            'fields': ('theme', 'language', 'timezone', 'items_per_page', 'show_profile_tips')
        }),
        (_('Notifications'), {
            'fields': (
                'email_notifications',
                'push_notifications',
                'sms_notifications',
                'marketing_emails',
                'email_digest',
            )
        }),
        (_('Timestamps'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_username(self, obj):
        """Get username with link."""
        url = reverse('admin:user_profiles_customuser_change', args=[obj.user.pk])
        return format_html('<a href="{}">{}</a>', url, obj.user.username)
    get_username.short_description = _('User')
    get_username.admin_order_field = 'user__username'
    
    def get_queryset(self, request):
        """Optimize queryset."""
        return super().get_queryset(request).select_related('user')


# ==================== USER LEVEL ADMIN ====================

@admin.register(UserLevel)
class UserLevelAdmin(admin.ModelAdmin):
    """Admin interface for user levels."""
    
    list_display = (
        'get_username',
        'level',
        'tier',
        'experience_points',
        'current_streak',
        'longest_streak',
        'total_achievements',
    )
    
    list_filter = (
        'tier',
        'level',
    )
    
    search_fields = (
        'user__username',
        'user__email',
    )
    
    readonly_fields = (
        'id',
        'created_at',
        'updated_at',
    )
    
    fieldsets = (
        (_('User'), {
            'fields': ('id', 'user')
        }),
        (_('Level & Tier'), {
            'fields': ('level', 'tier', 'experience_points')
        }),
        (_('Streaks'), {
            'fields': ('current_streak', 'longest_streak', 'last_activity_date')
        }),
        (_('Achievements'), {
            'fields': ('total_achievements',)
        }),
        (_('Timestamps'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_username(self, obj):
        """Get username with link."""
        url = reverse('admin:user_profiles_customuser_change', args=[obj.user.pk])
        return format_html('<a href="{}">{}</a>', url, obj.user.username)
    get_username.short_description = _('User')
    get_username.admin_order_field = 'user__username'
    
    def get_queryset(self, request):
        """Optimize queryset."""
        return super().get_queryset(request).select_related('user')


# ==================== API TOKEN ADMIN ====================

@admin.register(APIToken)
class APITokenAdmin(admin.ModelAdmin):
    """Admin interface for API tokens."""
    
    list_display = (
        'get_username',
        'name',
        'get_token_preview',
        'is_active',
        'get_status',
        'usage_count',
        'last_used',
        'created_at',
    )
    
    list_filter = (
        'is_active',
        'created_at',
    )
    
    search_fields = (
        'user__username',
        'user__email',
        'name',
        'key',
    )
    
    readonly_fields = (
        'id',
        'key',
        'usage_count',
        'last_used',
        'created_at',
    )
    
    fieldsets = (
        (_('Token Information'), {
            'fields': ('id', 'user', 'name', 'key')
        }),
        (_('Permissions'), {
            'fields': ('scopes',)
        }),
        (_('Status'), {
            'fields': ('is_active', 'expires_at')
        }),
        (_('Usage'), {
            'fields': ('usage_count', 'last_used', 'created_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_username(self, obj):
        """Get username with link."""
        url = reverse('admin:user_profiles_customuser_change', args=[obj.user.pk])
        return format_html('<a href="{}">{}</a>', url, obj.user.username)
    get_username.short_description = _('User')
    get_username.admin_order_field = 'user__username'
    
    def get_token_preview(self, obj):
        """Show token preview."""
        return f"{obj.key[:8]}...{obj.key[-4:]}"
    get_token_preview.short_description = _('Token')
    
    def get_status(self, obj):
        """Get token status with color."""
        if not obj.is_active:
            return format_html('<span style="color: red;">●</span> Inactive')
        if obj.is_expired():
            return format_html('<span style="color: orange;">●</span> Expired')
        return format_html('<span style="color: green;">●</span> Active')
    get_status.short_description = _('Status')
    
    def get_queryset(self, request):
        """Optimize queryset."""
        return super().get_queryset(request).select_related('user')
    
    actions = ['deactivate_tokens']
    
    def deactivate_tokens(self, request, queryset):
        """Bulk deactivate tokens."""
        count = queryset.update(is_active=False)
        self.message_user(request, _(f'{count} tokens deactivated.'))
    deactivate_tokens.short_description = _('Deactivate selected tokens')


# ==================== BLOCKED USER ADMIN ====================

@admin.register(BlockedUser)
class BlockedUserAdmin(admin.ModelAdmin):
    """Admin interface for blocked users."""
    
    list_display = (
        'get_blocker',
        'get_blocked',
        'get_reason_preview',
        'blocked_at',
    )
    
    list_filter = (
        'blocked_at',
    )
    
    search_fields = (
        'blocker__username',
        'blocked__username',
        'reason',
    )
    
    readonly_fields = (
        'id',
        'blocker',
        'blocked',
        'blocked_at',
    )
    
    fieldsets = (
        (_('Block Relationship'), {
            'fields': ('id', 'blocker', 'blocked', 'reason', 'blocked_at')
        }),
    )
    
    def get_blocker(self, obj):
        """Get blocker username with link."""
        url = reverse('admin:user_profiles_customuser_change', args=[obj.blocker.pk])
        return format_html('<a href="{}">{}</a>', url, obj.blocker.username)
    get_blocker.short_description = _('Blocker')
    get_blocker.admin_order_field = 'blocker__username'
    
    def get_blocked(self, obj):
        """Get blocked username with link."""
        url = reverse('admin:user_profiles_customuser_change', args=[obj.blocked.pk])
        return format_html('<a href="{}">{}</a>', url, obj.blocked.username)
    get_blocked.short_description = _('Blocked User')
    get_blocked.admin_order_field = 'blocked__username'
    
    def get_reason_preview(self, obj):
        """Show reason preview."""
        if obj.reason:
            return obj.reason[:50] + '...' if len(obj.reason) > 50 else obj.reason
        return '-'
    get_reason_preview.short_description = _('Reason')
    
    def get_queryset(self, request):
        """Optimize queryset."""
        return super().get_queryset(request).select_related('blocker', 'blocked')


# ==================== DATA EXPORT REQUEST ADMIN ====================

@admin.register(DataExportRequest)
class DataExportRequestAdmin(admin.ModelAdmin):
    """Admin interface for data export requests."""
    
    list_display = (
        'get_username',
        'status',
        'get_file_size',
        'requested_at',
        'completed_at',
        'expires_at',
    )
    
    list_filter = (
        'status',
        'requested_at',
        'completed_at',
    )
    
    search_fields = (
        'user__username',
        'user__email',
    )
    
    readonly_fields = (
        'id',
        'user',
        'requested_at',
        'completed_at',
    )
    
    date_hierarchy = 'requested_at'
    
    fieldsets = (
        (_('Request Information'), {
            'fields': ('id', 'user', 'status')
        }),
        (_('File Details'), {
            'fields': ('file_path', 'file_size', 'expires_at')
        }),
        (_('Timestamps'), {
            'fields': ('requested_at', 'completed_at')
        }),
    )
    
    def get_username(self, obj):
        """Get username with link."""
        url = reverse('admin:user_profiles_customuser_change', args=[obj.user.pk])
        return format_html('<a href="{}">{}</a>', url, obj.user.username)
    get_username.short_description = _('User')
    get_username.admin_order_field = 'user__username'
    
    def get_file_size(self, obj):
        """Format file size."""
        if not obj.file_size:
            return '-'
        # Convert bytes to human-readable format
        size = obj.file_size
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"
    get_file_size.short_description = _('File Size')
    
    def get_queryset(self, request):
        """Optimize queryset."""
        return super().get_queryset(request).select_related('user')


# ==================== CONSENT RECORD ADMIN ====================

@admin.register(ConsentRecord)
class ConsentRecordAdmin(admin.ModelAdmin):
    """Admin interface for consent records."""
    
    list_display = (
        'get_username',
        'consent_type',
        'accepted',
        'version',
        'timestamp',
    )
    
    list_filter = (
        'consent_type',
        'accepted',
        'timestamp',
    )
    
    search_fields = (
        'user__username',
        'user__email',
    )
    
    readonly_fields = (
        'id',
        'user',
        'consent_type',
        'accepted',
        'version',
        'ip_address',
        'timestamp',
    )
    
    date_hierarchy = 'timestamp'
    
    fieldsets = (
        (_('Consent Information'), {
            'fields': ('id', 'user', 'consent_type', 'accepted', 'version')
        }),
        (_('Details'), {
            'fields': ('ip_address', 'timestamp')
        }),
    )
    
    def get_username(self, obj):
        """Get username with link."""
        url = reverse('admin:user_profiles_customuser_change', args=[obj.user.pk])
        return format_html('<a href="{}">{}</a>', url, obj.user.username)
    get_username.short_description = _('User')
    get_username.admin_order_field = 'user__username'
    
    def get_queryset(self, request):
        """Optimize queryset."""
        return super().get_queryset(request).select_related('user')
    
    def has_add_permission(self, request):
        """Disable manual creation."""
        return False
    
    def has_delete_permission(self, request, obj=None):
        """Disable deletion for legal compliance."""
        return False

# user_profiles/admin_advanced.py
"""
Admin Configuration for Advanced Models
========================================
Admin interfaces for social auth, notifications, verification, webhooks, etc.
"""
from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from django.urls import reverse
from django.db.models import Count

from .models import (
    SocialAccount,
    Notification,
    UserVerification,
    AuditLog,
    Webhook,
    WebhookDelivery,
    FeatureFlag,
    Organization,
    OrganizationMembership,
    DirectMessage,
)


# ==================== SOCIAL ACCOUNT ADMIN ====================

@admin.register(SocialAccount)
class SocialAccountAdmin(admin.ModelAdmin):
    """Admin interface for social accounts."""
    
    list_display = (
        'get_username',
        'provider',
        'email',
        'is_primary',
        'get_token_status',
        'connected_at',
    )
    
    list_filter = (
        'provider',
        'is_primary',
        'connected_at',
    )
    
    search_fields = (
        'user__username',
        'user__email',
        'email',
        'username',
        'provider_user_id',
    )
    
    readonly_fields = (
        'id',
        'provider_user_id',
        'access_token',
        'refresh_token',
        'connected_at',
        'updated_at',
    )
    
    fieldsets = (
        (_('User'), {
            'fields': ('id', 'user', 'provider', 'provider_user_id')
        }),
        (_('Profile Data'), {
            'fields': ('email', 'username', 'full_name', 'avatar_url')
        }),
        (_('Tokens'), {
            'fields': ('access_token', 'refresh_token', 'token_expires_at'),
            'classes': ('collapse',)
        }),
        (_('Status'), {
            'fields': ('is_primary',)
        }),
        (_('Timestamps'), {
            'fields': ('connected_at', 'updated_at')
        }),
    )
    
    def get_username(self, obj):
        """Get username with link."""
        url = reverse('admin:user_profiles_customuser_change', args=[obj.user.pk])
        return format_html('<a href="{}">{}</a>', url, obj.user.username)
    get_username.short_description = _('User')
    get_username.admin_order_field = 'user__username'
    
    def get_token_status(self, obj):
        """Show token expiration status."""
        if not obj.token_expires_at:
            return format_html('<span style="color: green;">●</span> No expiration')
        if obj.is_token_expired():
            return format_html('<span style="color: red;">●</span> Expired')
        return format_html('<span style="color: green;">●</span> Valid')
    get_token_status.short_description = _('Token Status')
    
    def get_queryset(self, request):
        """Optimize queryset."""
        return super().get_queryset(request).select_related('user')


# ==================== NOTIFICATION ADMIN ====================

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    """Admin interface for notifications."""
    
    list_display = (
        'get_username',
        'type',
        'title',
        'is_read',
        'created_at',
        'display_action_link',
    )
    
    list_filter = (
        'type',
        'is_read',
        'created_at',
    )
    
    search_fields = (
        'user__username',
        'title',
        'message',
    )
    
    readonly_fields = (
        'id',
        'created_at',
        'read_at',
    )
    
    date_hierarchy = 'created_at'
    
    fieldsets = (
        (_('Notification'), {
            'fields': ('id', 'user', 'type', 'title', 'message')
        }),
        (_('Action'), {
            'fields': ('action_url', 'action_text')
        }),
        (_('Status'), {
            'fields': ('is_read', 'read_at')
        }),
        (_('Related Object'), {
            'fields': ('related_object_type', 'related_object_id'),
            'classes': ('collapse',)
        }),
        (_('Timestamps'), {
            'fields': ('created_at', 'expires_at')
        }),
    )
    
    def get_username(self, obj):
        """Get username with link."""
        url = reverse('admin:user_profiles_customuser_change', args=[obj.user.pk])
        return format_html('<a href="{}">{}</a>', url, obj.user.username)
    get_username.short_description = _('User')
    get_username.admin_order_field = 'user__username'
    
    def display_action_link(self, obj):
        if obj.action_url:
            return format_html('<a href="{}">{}</a>', obj.action_url, obj.action_text or 'View')
        return '-'

    display_action_link.short_description = _('Action')

    
    def get_queryset(self, request):
        """Optimize queryset."""
        return super().get_queryset(request).select_related('user')
    
    actions = ['mark_as_read', 'delete_read_notifications']
    
    def mark_as_read(self, request, queryset):
        """Bulk mark as read."""
        count = queryset.filter(is_read=False).update(
            is_read=True,
            read_at=timezone.now()
        )
        self.message_user(request, _(f'{count} notifications marked as read.'))
    mark_as_read.short_description = _('Mark selected as read')
    
    def delete_read_notifications(self, request, queryset):
        """Delete read notifications."""
        count = queryset.filter(is_read=True).delete()[0]
        self.message_user(request, _(f'{count} read notifications deleted.'))
    delete_read_notifications.short_description = _('Delete read notifications')


# ==================== USER VERIFICATION ADMIN ====================

@admin.register(UserVerification)
class UserVerificationAdmin(admin.ModelAdmin):
    """Admin interface for user verifications."""
    
    list_display = (
        'get_username',
        'verification_type',
        'status',
        'get_documents',
        'submitted_at',
        'reviewed_by',
    )
    
    list_filter = (
        'verification_type',
        'status',
        'submitted_at',
    )
    
    search_fields = (
        'user__username',
        'user__email',
        'review_notes',
    )
    
    readonly_fields = (
        'id',
        'submitted_at',
        'reviewed_at',
        'get_document_preview',
    )
    
    date_hierarchy = 'submitted_at'
    
    fieldsets = (
        (_('Verification Request'), {
            'fields': ('id', 'user', 'verification_type', 'status')
        }),
        (_('Documents'), {
            'fields': ('document_front', 'document_back', 'selfie', 'get_document_preview')
        }),
        (_('Review'), {
            'fields': ('reviewed_by', 'review_notes', 'reviewed_at')
        }),
        (_('Timestamps'), {
            'fields': ('submitted_at', 'expires_at')
        }),
    )
    
    def get_username(self, obj):
        """Get username with link."""
        url = reverse('admin:user_profiles_customuser_change', args=[obj.user.pk])
        return format_html('<a href="{}">{}</a>', url, obj.user.username)
    get_username.short_description = _('User')
    get_username.admin_order_field = 'user__username'
    
    def get_documents(self, obj):
        """Show document count."""
        count = sum([
            bool(obj.document_front),
            bool(obj.document_back),
            bool(obj.selfie)
        ])
        return f"{count} document(s)"
    get_documents.short_description = _('Documents')
    
    def get_document_preview(self, obj):
        """Show document preview."""
        html = []
        if obj.document_front:
            html.append(f'<img src="{obj.document_front.url}" style="max-width: 200px; margin: 5px;"/>')
        if obj.document_back:
            html.append(f'<img src="{obj.document_back.url}" style="max-width: 200px; margin: 5px;"/>')
        if obj.selfie:
            html.append(f'<img src="{obj.selfie.url}" style="max-width: 200px; margin: 5px;"/>')
        return format_html(''.join(html)) if html else '-'
    get_document_preview.short_description = _('Document Preview')
    
    def get_queryset(self, request):
        """Optimize queryset."""
        return super().get_queryset(request).select_related('user', 'reviewed_by')
    
    actions = ['approve_verifications', 'reject_verifications']
    
    def approve_verifications(self, request, queryset):
        """Bulk approve verifications."""
        from django.utils import timezone
        count = queryset.filter(status=UserVerification.Status.PENDING).update(
            status=UserVerification.Status.APPROVED,
            reviewed_by=request.user,
            reviewed_at=timezone.now()
        )
        self.message_user(request, _(f'{count} verifications approved.'))
    approve_verifications.short_description = _('Approve selected verifications')
    
    def reject_verifications(self, request, queryset):
        """Bulk reject verifications."""
        from django.utils import timezone
        count = queryset.filter(status=UserVerification.Status.PENDING).update(
            status=UserVerification.Status.REJECTED,
            reviewed_by=request.user,
            reviewed_at=timezone.now()
        )
        self.message_user(request, _(f'{count} verifications rejected.'))
    reject_verifications.short_description = _('Reject selected verifications')


# ==================== AUDIT LOG ADMIN ====================

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    """Admin interface for audit logs."""
    
    list_display = (
        'get_username',
        'action',
        'resource_type',
        'resource_id',
        'success',
        'timestamp',
    )
    
    list_filter = (
        'action',
        'resource_type',
        'success',
        'timestamp',
    )
    
    search_fields = (
        'user__username',
        'resource_type',
        'resource_id',
        'ip_address',
    )
    
    readonly_fields = (
        'id',
        'user',
        'action',
        'resource_type',
        'resource_id',
        'changes',
        'ip_address',
        'user_agent',
        'success',
        'error_message',
        'timestamp',
    )
    
    date_hierarchy = 'timestamp'
    
    fieldsets = (
        (_('Who'), {
            'fields': ('id', 'user')
        }),
        (_('What'), {
            'fields': ('action', 'resource_type', 'resource_id', 'changes')
        }),
        (_('Context'), {
            'fields': ('ip_address', 'user_agent')
        }),
        (_('Result'), {
            'fields': ('success', 'error_message')
        }),
        (_('When'), {
            'fields': ('timestamp',)
        }),
    )
    
    def get_username(self, obj):
        """Get username."""
        if obj.user:
            url = reverse('admin:user_profiles_customuser_change', args=[obj.user.pk])
            return format_html('<a href="{}">{}</a>', url, obj.user.username)
        return _('Anonymous')
    get_username.short_description = _('User')
    get_username.admin_order_field = 'user__username'
    
    def has_add_permission(self, request):
        """Disable manual creation."""
        return False
    
    def has_delete_permission(self, request, obj=None):
        """Disable deletion for compliance."""
        return request.user.is_superuser


# ==================== WEBHOOK ADMIN ====================

@admin.register(Webhook)
class WebhookAdmin(admin.ModelAdmin):
    """Admin interface for webhooks."""
    
    list_display = (
        'get_username',
        'name',
        'url',
        'is_active',
        'get_success_rate',
        'last_delivery_at',
    )
    
    list_filter = (
        'is_active',
        'created_at',
    )
    
    search_fields = (
        'user__username',
        'name',
        'url',
    )
    
    readonly_fields = (
        'id',
        'secret',
        'total_deliveries',
        'successful_deliveries',
        'failed_deliveries',
        'last_delivery_at',
        'created_at',
    )
    
    fieldsets = (
        (_('Webhook'), {
            'fields': ('id', 'user', 'name', 'url')
        }),
        (_('Events'), {
            'fields': ('events',)
        }),
        (_('Security'), {
            'fields': ('secret',)
        }),
        (_('Status'), {
            'fields': ('is_active',)
        }),
        (_('Statistics'), {
            'fields': (
                'total_deliveries',
                'successful_deliveries',
                'failed_deliveries',
                'last_delivery_at'
            ),
            'classes': ('collapse',)
        }),
        (_('Timestamps'), {
            'fields': ('created_at',)
        }),
    )
    
    def get_username(self, obj):
        """Get username with link."""
        url = reverse('admin:user_profiles_customuser_change', args=[obj.user.pk])
        return format_html('<a href="{}">{}</a>', url, obj.user.username)
    get_username.short_description = _('User')
    get_username.admin_order_field = 'user__username'
    
    def get_success_rate(self, obj):
        """Calculate success rate."""
        if obj.total_deliveries == 0:
            return '-'
        rate = (obj.successful_deliveries / obj.total_deliveries) * 100
        color = 'green' if rate > 80 else 'orange' if rate > 50 else 'red'
        return format_html(
            '<span style="color: {};">{:.1f}%</span>',
            color, rate
        )
    get_success_rate.short_description = _('Success Rate')
    
    def get_queryset(self, request):
        """Optimize queryset."""
        return super().get_queryset(request).select_related('user')


# ==================== FEATURE FLAG ADMIN ====================

@admin.register(FeatureFlag)
class FeatureFlagAdmin(admin.ModelAdmin):
    """Admin interface for feature flags."""
    
    list_display = (
        'key',
        'name',
        'is_active',
        'rollout_type',
        'rollout_percentage',
        'get_user_count',
    )
    
    list_filter = (
        'is_active',
        'rollout_type',
    )
    
    search_fields = (
        'key',
        'name',
        'description',
    )
    
    readonly_fields = (
        'id',
        'created_at',
        'updated_at',
    )
    
    filter_horizontal = ('whitelisted_users',)
    
    fieldsets = (
        (_('Feature Flag'), {
            'fields': ('id', 'key', 'name', 'description')
        }),
        (_('Status'), {
            'fields': ('is_active',)
        }),
        (_('Rollout'), {
            'fields': ('rollout_type', 'rollout_percentage')
        }),
        (_('Whitelist'), {
            'fields': ('whitelisted_users',),
            'classes': ('collapse',)
        }),
        (_('Timestamps'), {
            'fields': ('created_at', 'updated_at')
        }),
    )
    
    def get_user_count(self, obj):
        """Get whitelisted user count."""
        if obj.rollout_type == FeatureFlag.RolloutType.WHITELIST:
            return obj.whitelisted_users.count()
        return '-'
    get_user_count.short_description = _('Whitelisted Users')


# ==================== ORGANIZATION ADMIN ====================

@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    """Admin interface for organizations."""
    
    list_display = (
        'name',
        'slug',
        'get_owner',
        'get_member_count',
        'max_members',
        'is_active',
        'created_at',
    )
    
    list_filter = (
        'is_active',
        'created_at',
    )
    
    search_fields = (
        'name',
        'slug',
        'owner__username',
    )
    
    readonly_fields = (
        'id',
        'created_at',
        'updated_at',
    )
    
    prepopulated_fields = {'slug': ('name',)}
    
    fieldsets = (
        (_('Organization'), {
            'fields': ('id', 'name', 'slug', 'description')
        }),
        (_('Branding'), {
            'fields': ('logo', 'website')
        }),
        (_('Owner'), {
            'fields': ('owner',)
        }),
        (_('Settings'), {
            'fields': ('is_active', 'max_members')
        }),
        (_('Timestamps'), {
            'fields': ('created_at', 'updated_at')
        }),
    )
    
    def get_owner(self, obj):
        """Get owner with link."""
        url = reverse('admin:user_profiles_customuser_change', args=[obj.owner.pk])
        return format_html('<a href="{}">{}</a>', url, obj.owner.username)
    get_owner.short_description = _('Owner')
    get_owner.admin_order_field = 'owner__username'
    
    def get_member_count(self, obj):
        """Get member count."""
        return obj.members.count()
    get_member_count.short_description = _('Members')
    
    def get_queryset(self, request):
        """Optimize queryset."""
        return super().get_queryset(request).select_related('owner').annotate(
            member_count=Count('members')
        )


# ==================== DIRECT MESSAGE ADMIN ====================

@admin.register(DirectMessage)
class DirectMessageAdmin(admin.ModelAdmin):
    """Admin interface for direct messages."""
    
    list_display = (
        'get_sender',
        'get_recipient',
        'subject',
        'is_read',
        'sent_at',
    )
    
    list_filter = (
        'is_read',
        'sent_at',
    )
    
    search_fields = (
        'sender__username',
        'recipient__username',
        'subject',
        'body',
    )
    
    readonly_fields = (
        'id',
        'sender',
        'recipient',
        'sent_at',
        'read_at',
    )
    
    date_hierarchy = 'sent_at'
    
    fieldsets = (
        (_('Message'), {
            'fields': ('id', 'sender', 'recipient', 'subject', 'body')
        }),
        (_('Attachment'), {
            'fields': ('attachment',)
        }),
        (_('Thread'), {
            'fields': ('thread_id', 'parent_message'),
            'classes': ('collapse',)
        }),
        (_('Status'), {
            'fields': ('is_read', 'read_at')
        }),
        (_('Timestamps'), {
            'fields': ('sent_at',)
        }),
    )
    
    def get_sender(self, obj):
        """Get sender with link."""
        url = reverse('admin:user_profiles_customuser_change', args=[obj.sender.pk])
        return format_html('<a href="{}">{}</a>', url, obj.sender.username)
    get_sender.short_description = _('Sender')
    get_sender.admin_order_field = 'sender__username'
    
    def get_recipient(self, obj):
        """Get recipient with link."""
        url = reverse('admin:user_profiles_customuser_change', args=[obj.recipient.pk])
        return format_html('<a href="{}">{}</a>', url, obj.recipient.username)
    get_recipient.short_description = _('Recipient')
    get_recipient.admin_order_field = 'recipient__username'
    
    def get_queryset(self, request):
        """Optimize queryset."""
        return super().get_queryset(request).select_related('sender', 'recipient')
    
    def has_add_permission(self, request):
        """Disable manual creation."""
        return False
# ==================== ADMIN SITE CUSTOMIZATION ====================

# Customize admin site header and title
admin.site.site_header = _('Quiz App Administration')
admin.site.site_title = _('Quiz App Admin')
admin.site.index_title = _('Welcome to Quiz App Administration')