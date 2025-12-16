# user_profiles/serializers.py
"""
Complete User Profiles Serializers
Comprehensive serializers for all 28 models with validation and relationships
"""
from django.utils import timezone
from datetime import timedelta
from rest_framework import serializers
from django.contrib.auth import get_user_model
from dj_rest_auth.serializers import UserDetailsSerializer, LoginSerializer
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from .validators import PasswordStrengthValidator

from .models import (
    CustomUser, UserProfile, Badge, Activity, UserSession,
    LoginAttempt, TwoFactorAuth, UserPreference, UserLevel,
    APIToken, BlockedUser, DataExportRequest, ConsentRecord,
    SocialAccount, Notification, UserVerification, AuditLog,
    Webhook, WebhookDelivery, FeatureFlag, Organization,
    OrganizationMembership, DirectMessage, Achievement,
    UserAchievement, ActivityLog
)


User = get_user_model()


# ==================== USER & AUTHENTICATION ====================

class CustomUserDetailsSerializer(UserDetailsSerializer):
    """Enhanced user details with role information."""
    
    class Meta(UserDetailsSerializer.Meta):
        model = CustomUser
        fields = (
            'uuid', 'email', 'username', 'first_name', 'last_name', 
            'role', 'date_joined', 'is_active'
        )
        read_only_fields = ('uuid', 'date_joined')


class CustomLoginSerializer(LoginSerializer):
    """Custom login supporting email or username."""
    
    def validate(self, attrs):
        email_or_username = attrs.get('username')
        if '@' in email_or_username:
            try:
                user = User.objects.get(email=email_or_username)
                attrs['username'] = user.username
            except User.DoesNotExist:
                pass
        return super().validate(attrs)


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Enhanced user registration with strong password validation."""
    
    password = serializers.CharField(
        write_only=True,
        min_length=12,  # Enforced minimum
        style={'input_type': 'password'}
    )
    password_confirm = serializers.CharField(
        write_only=True,
        style={'input_type': 'password'}
    )
    
    class Meta:
        model = User
        fields = [
            'username', 'email', 'password', 'password_confirm',
            'first_name', 'last_name', 'role'
        ]
    
    def validate_email(self, value):
        """Ensure email is unique and valid."""
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError(
                "This email address is already registered."
            )
        
        # Email domain validation is handled by model validator
        return value.lower()  # Normalize email
    
    def validate_username(self, value):
        """Ensure username is unique and valid."""
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError(
                "This username is already taken."
            )
        
        # Username format validation is handled by model validator
        return value
    
    def validate_password(self, value):
        """Validate password strength."""
        # Use Django's built-in validators
        try:
            validate_password(value)
        except DjangoValidationError as e:
            raise serializers.ValidationError(list(e.messages))
        
        # Additional custom validation
        validator = PasswordStrengthValidator()
        try:
            validator.validate(value)
        except DjangoValidationError as e:
            raise serializers.ValidationError(list(e.messages))
        
        return value
    
    def validate(self, data):
        """Cross-field validation."""
        # Check passwords match
        if data['password'] != data['password_confirm']:
            raise serializers.ValidationError({
                'password_confirm': "Passwords do not match."
            })
        
        # Check password doesn't contain username
        if data['username'].lower() in data['password'].lower():
            raise serializers.ValidationError({
                'password': "Password cannot contain your username."
            })
        
        # Check password doesn't contain email parts
        email_parts = data['email'].split('@')[0].lower()
        if email_parts in data['password'].lower():
            raise serializers.ValidationError({
                'password': "Password cannot contain parts of your email."
            })
        
        return data
    
    def create(self, validated_data):
        """Create user with hashed password."""
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        
        user = User.objects.create_user(
            password=password,
            **validated_data
        )
        return user


class ChangePasswordSerializer(serializers.Serializer):
    """Enhanced password change with validation."""
    
    old_password = serializers.CharField(
        required=True,
        write_only=True
    )
    new_password = serializers.CharField(
        required=True,
        min_length=12,
        write_only=True
    )
    new_password_confirm = serializers.CharField(
        required=True,
        write_only=True
    )
    
    def validate_new_password(self, value):
        """Validate new password strength."""
        # Get user from context
        user = self.context.get('user')
        
        # Use Django's validators
        try:
            validate_password(value, user=user)
        except DjangoValidationError as e:
            raise serializers.ValidationError(list(e.messages))
        
        # Custom validation
        validator = PasswordStrengthValidator()
        try:
            validator.validate(value, user=user)
        except DjangoValidationError as e:
            raise serializers.ValidationError(list(e.messages))
        
        return value
    
    def validate(self, data):
        """Cross-field validation."""
        # Check new passwords match
        if data['new_password'] != data['new_password_confirm']:
            raise serializers.ValidationError({
                'new_password_confirm': "New passwords do not match."
            })
        
        # Check new password is different from old
        if data['old_password'] == data['new_password']:
            raise serializers.ValidationError({
                'new_password': "New password must be different from old password."
            })
        
        return data


class ChangeEmailSerializer(serializers.Serializer):
    """Serializer for email change request."""
    new_email = serializers.EmailField(required=True)
    password = serializers.CharField(required=True)
    
    def validate_new_email(self, value):
        """Ensure email is not already in use."""
        if CustomUser.objects.filter(email=value).exists():
            raise serializers.ValidationError("This email is already in use.")
        return value


# ==================== BADGES ====================

class BadgeSerializer(serializers.ModelSerializer):
    """Serializer for badges."""
    
    class Meta:
        model = Badge
        fields = [
            'uuid', 'badge_type', 'name', 'description', 'icon',
            'category', 'requirement_text', 'points_required',
            'is_rare', 'created_at'
        ]
        read_only_fields = ['uuid', 'created_at']


class BadgeMinimalSerializer(serializers.ModelSerializer):
    """Minimal badge serializer for lists."""
    
    class Meta:
        model = Badge
        fields = ['uuid', 'name', 'icon', 'category']


# ==================== USER PROFILE ====================

class UserProfileSerializer(serializers.ModelSerializer):
    """Enhanced user profile with XSS prevention."""
    
    badges = BadgeMinimalSerializer(many=True, read_only=True)
    followers_count = serializers.SerializerMethodField()
    following_count = serializers.SerializerMethodField()
    full_name = serializers.SerializerMethodField()
    level = serializers.SerializerMethodField()
    profile_image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = UserProfile
        fields = [
            'uuid', 'bio', 'profile_image', 'profile_image_url',
            'date_of_birth', 'country', 'phone_number',  # Added phone
            'script_preference', 'points', 'badges',
            'email_verified', 'mentor_verified',
            'followers_count', 'following_count', 'full_name',
            'level', 'theme_preference', 'language_preference',
            'timezone', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'uuid', 'points', 'badges', 'email_verified',
            'mentor_verified', 'created_at', 'updated_at'
        ]
    
    def validate_bio(self, value):
        """Sanitize bio content."""
        if not value:
            return value
        
        # Bio validation is handled by model validator
        # Additional sanitization here if needed
        import bleach
        
        # Allow only safe tags
        allowed_tags = ['b', 'i', 'u', 'em', 'strong', 'a', 'p', 'br']
        allowed_attrs = {'a': ['href', 'title']}
        
        cleaned = bleach.clean(
            value,
            tags=allowed_tags,
            attributes=allowed_attrs,
            strip=True
        )
        
        return cleaned
    
    def validate_profile_image(self, value):
        """Additional image validation."""
        if not value:
            return value
        
        # Image validation is handled by model validator
        # Just ensure it's not too large
        max_size = 5 * 1024 * 1024  # 5MB
        if value.size > max_size:
            raise serializers.ValidationError(
                f"Image size exceeds 5MB. Your file is {value.size / (1024*1024):.2f}MB."
            )
        
        return value
    
    def get_followers_count(self, obj):
        """Count followers."""
        return obj.followers.count()
    
    def get_following_count(self, obj):
        """Count following."""
        return obj.following.count()
    
    def get_full_name(self, obj):
        """Get user's full name."""
        return obj.user.get_full_name()
    
    def get_level(self, obj):
        """Get user's current level."""
        try:
            level = UserLevel.objects.get(user=obj.user)
            return {
                'level': level.level,
                'title': level.level_title,
                'xp': level.experience_points,
                'xp_to_next': level.xp_to_next_level
            }
        except UserLevel.DoesNotExist:
            return None
    
    def get_profile_image_url(self, obj):
        """Get full URL for profile image."""
        if obj.profile_image:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.profile_image.url)
            return obj.profile_image.url
        return None


class UserProfileUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating profile."""
    
    class Meta:
        model = UserProfile
        fields = [
            'bio', 'profile_image', 'date_of_birth', 'country',
            'script_preference', 'theme_preference', 'language_preference',
            'timezone'
        ]


class PublicUserProfileSerializer(serializers.ModelSerializer):
    """Public profile view (limited information)."""
    badges = BadgeMinimalSerializer(many=True, read_only=True)
    followers_count = serializers.SerializerMethodField()
    following_count = serializers.SerializerMethodField()
    
    class Meta:
        model = UserProfile
        fields = [
            'uuid', 'bio', 'profile_image', 'country',
            'badges', 'followers_count', 'following_count'
        ]
    
    def get_followers_count(self, obj):
        return obj.followers.count()
    
    def get_following_count(self, obj):
        return obj.following.count()


class PublicUserSerializer(serializers.ModelSerializer):
    """Public user view with profile."""
    userprofile = PublicUserProfileSerializer(read_only=True)
    
    class Meta:
        model = User
        fields = [
            'uuid', 'username', 'first_name', 'last_name',
            'role', 'date_joined', 'userprofile'
        ]


class CustomUserSerializer(UserDetailsSerializer):
    """Complete user serializer with profile."""
    userprofile = UserProfileSerializer(read_only=True)
    
    class Meta(UserDetailsSerializer.Meta):
        model = CustomUser
        fields = UserDetailsSerializer.Meta.fields + (
            'uuid', 'userprofile', 'role'
        )


class LoginSerializer(serializers.Serializer):
    """Enhanced login serializer with rate limiting awareness."""
    
    username = serializers.CharField(required=True)
    password = serializers.CharField(
        required=True,
        write_only=True,
        style={'input_type': 'password'}
    )
    
    def validate_username(self, value):
        """Normalize username/email."""
        return value.strip().lower()
    
    def validate(self, data):
        """Validate credentials without revealing which field is wrong."""
        # Don't reveal whether username or password is wrong
        # Just return generic error in view
        return data


class EmailChangeSerializer(serializers.Serializer):
    """Enhanced email change with validation."""
    
    new_email = serializers.EmailField(required=True)
    password = serializers.CharField(
        required=True,
        write_only=True
    )
    
    def validate_new_email(self, value):
        """Validate new email."""
        # Normalize
        value = value.lower().strip()
        
        # Check if already in use
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError(
                "This email address is already in use."
            )
        
        # Check if same as current
        user = self.context.get('user')
        if user and user.email == value:
            raise serializers.ValidationError(
                "This is already your current email address."
            )
        
        return value


# ADD Rate limit aware serializer
class RateLimitedSerializerMixin:
    """Mixin for serializers that need rate limit info."""
    
    def to_representation(self, instance):
        """Add rate limit info to response."""
        data = super().to_representation(instance)
        
        request = self.context.get('request')
        if request:
            # Add rate limit headers info
            data['_rate_limit'] = {
                'remaining': getattr(request, 'rate_limit_remaining', None),
                'reset_at': getattr(request, 'rate_limit_reset', None),
            }
        
        return data

# ==================== ACTIVITIES ====================

class ActivitySerializer(serializers.ModelSerializer):
    """Serializer for activity tracking."""
    user_name = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = Activity
        fields = [
            'uuid', 'user', 'user_name', 'activity_type',
            'description', 'points_earned', 'related_object_id',
            'metadata', 'created_at'
        ]
        read_only_fields = ['uuid', 'created_at']


class ActivityLogSerializer(serializers.ModelSerializer):
    """Serializer for detailed activity logs."""
    user_name = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = ActivityLog
        fields = [
            'id', 'user', 'user_name', 'action', 'target_type',
            'target_id', 'details', 'ip_address', 'timestamp'
        ]
        read_only_fields = ['id', 'timestamp']


# ==================== USER SESSIONS & SECURITY ====================

class UserSessionSerializer(serializers.ModelSerializer):
    """Serializer for user sessions."""
    is_current = serializers.SerializerMethodField()
    
    class Meta:
        model = UserSession
        fields = [
            'uuid', 'user', 'session_key', 'ip_address',
            'user_agent', 'device_type', 'browser', 'os',
            'country', 'city', 'is_active', 'last_activity',
            'created_at', 'is_current'
        ]
        read_only_fields = ['uuid', 'created_at']
    
    def get_is_current(self, obj):
        """Check if this is the current session."""
        request = self.context.get('request')
        if request and request.session:
            return obj.session_key == request.session.session_key
        return False


class LoginAttemptSerializer(serializers.ModelSerializer):
    """Serializer for login attempts."""
    
    class Meta:
        model = LoginAttempt
        fields = [
            'id', 'user', 'username_attempt', 'ip_address',
            'user_agent', 'success', 'failure_reason',
            'timestamp', 'is_blocked'
        ]
        read_only_fields = ['id', 'timestamp']


class TwoFactorAuthSerializer(serializers.ModelSerializer):
    """Serializer for 2FA settings."""
    
    class Meta:
        model = TwoFactorAuth
        fields = [
            'uuid', 'user', 'is_enabled', 'method',
            'phone_number', 'backup_codes_generated',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['uuid', 'created_at', 'updated_at']
        extra_kwargs = {
            'secret_key': {'write_only': True},
            'backup_codes': {'write_only': True}
        }


class Enable2FASerializer(serializers.Serializer):
    """Serializer for enabling 2FA."""
    method = serializers.ChoiceField(
        choices=['totp', 'sms', 'email'],
        required=True
    )
    phone_number = serializers.CharField(required=False, allow_blank=True)
    verification_code = serializers.CharField(required=True, min_length=6, max_length=6)

class Verify2FASerializer(serializers.Serializer):
    """Serializer for verifying 2FA code."""
    code = serializers.CharField(required=True, min_length=6, max_length=6)

# =================== API TOKENS ====================
class APITokenSerializer(serializers.ModelSerializer):
    """Serializer for API tokens."""
    
    class Meta:
        model = APIToken
        fields = [
            'id', 'user', 'name', 'key', 'is_active',
            'last_used_at', 'expires_at', 'scopes',
            'rate_limit', 'created_at'
        ]
        read_only_fields = ['id', 'key', 'last_used_at', 'created_at']
        extra_kwargs = {'key': {'write_only': False}}


class APITokenCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating API tokens with full key display ONCE."""
    
    key = serializers.CharField(read_only=True)  # Return full key once
    
    class Meta:
        model = APIToken
        fields = ['name', 'scopes', 'expires_at', 'rate_limit', 'key']
    
    def validate_expires_at(self, value):
        """Ensure expiration is in the future."""
        if value and value <= timezone.now():
            raise serializers.ValidationError(
                "Expiration date must be in the future."
            )
        
        # Max expiration of 1 year
        max_expiration = timezone.now() + timedelta(days=365)
        if value and value > max_expiration:
            raise serializers.ValidationError(
                "Expiration date cannot be more than 1 year in the future."
            )
        
        return value
    
    def validate_scopes(self, value):
        """Validate token scopes."""
        allowed_scopes = [
            'read:profile', 'write:profile',
            'read:activities', 'write:activities',
            'read:badges', 'read:leaderboard',
        ]
        
        if not isinstance(value, list):
            raise serializers.ValidationError("Scopes must be a list.")
        
        for scope in value:
            if scope not in allowed_scopes:
                raise serializers.ValidationError(
                    f"Invalid scope: {scope}. Allowed: {', '.join(allowed_scopes)}"
                )
        
        return value

# ==================== USER PREFERENCES ====================
class UserPreferenceSerializer(serializers.ModelSerializer):
    """Serializer for user preferences."""
    
    class Meta:
        model = UserPreference
        fields = [
            'uuid', 'user', 'email_notifications', 'push_notifications',
            'sms_notifications', 'newsletter_subscription',
            'marketing_emails', 'data_analytics', 'personalization',
            'theme', 'language', 'font_size', 'accessibility_mode',
            'show_activity', 'allow_messages', 'allow_friend_requests',
            'updated_at'
        ]
        read_only_fields = ['uuid', 'updated_at']

# ==================== USER LEVEL ====================
class UserLevelSerializer(serializers.ModelSerializer):
    """Serializer for user leveling system."""
    user_name = serializers.CharField(source='user.username', read_only=True)
    progress_percentage = serializers.SerializerMethodField()
    
    class Meta:
        model = UserLevel
        fields = [
            'uuid', 'user', 'user_name', 'level', 'level_title',
            'experience_points', 'xp_to_next_level', 'total_quizzes',
            'total_exams', 'total_study_time', 'progress_percentage',
            'updated_at'
        ]
        read_only_fields = ['uuid', 'updated_at']
    
    def get_progress_percentage(self, obj):
        """Calculate progress to next level."""
        if obj.xp_to_next_level == 0:
            return 100
        return min(100, int((obj.experience_points / obj.xp_to_next_level) * 100))

# ==================== BLOCKED USERS ====================
class BlockedUserSerializer(serializers.ModelSerializer):
    """Serializer for blocked users."""
    blocker_name = serializers.CharField(source='blocker.username', read_only=True)
    blocked_name = serializers.CharField(source='blocked.username', read_only=True)
    
    class Meta:
        model = BlockedUser
        fields = [
            'uuid', 'blocker', 'blocker_name', 'blocked', 'blocked_name',
            'reason', 'created_at'
        ]
        read_only_fields = ['uuid', 'created_at']

class BlockUserSerializer(serializers.Serializer):
    """Serializer for blocking a user."""
    user_id = serializers.UUIDField(required=True)
    reason = serializers.CharField(required=False, allow_blank=True)

# ==================== DATA EXPORT ====================
class DataExportRequestSerializer(serializers.ModelSerializer):
    """Serializer for data export requests."""
    user_name = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = DataExportRequest
        fields = [
            'uuid', 'user', 'user_name', 'export_type', 'status',
            'file_path', 'requested_at', 'completed_at', 'expires_at'
        ]
        read_only_fields = [
            'uuid', 'status', 'file_path', 'requested_at',
            'completed_at', 'expires_at'
        ]


# ==================== CONSENT RECORDS ====================

class ConsentRecordSerializer(serializers.ModelSerializer):
    """Serializer for consent records (GDPR compliance)."""
    user_name = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = ConsentRecord
        fields = [
            'uuid', 'user', 'user_name', 'consent_type',
            'given', 'ip_address', 'user_agent', 'timestamp'
        ]
        read_only_fields = ['uuid', 'timestamp']


class UpdateConsentSerializer(serializers.Serializer):
    """Serializer for updating consent."""
    consent_type = serializers.ChoiceField(
        choices=['terms', 'privacy', 'marketing', 'analytics', 'cookies']
    )
    given = serializers.BooleanField()


# ==================== SOCIAL ACCOUNTS ====================

class SocialAccountSerializer(serializers.ModelSerializer):
    """Serializer for social account connections."""
    
    class Meta:
        model = SocialAccount
        fields = [
            'uuid', 'user', 'provider', 'provider_user_id',
            'access_token', 'refresh_token', 'expires_at',
            'extra_data', 'created_at', 'updated_at'
        ]
        read_only_fields = ['uuid', 'created_at', 'updated_at']
        extra_kwargs = {
            'access_token': {'write_only': True},
            'refresh_token': {'write_only': True}
        }


# ==================== NOTIFICATIONS ====================

class NotificationSerializer(serializers.ModelSerializer):
    """Serializer for notifications."""
    sender_name = serializers.CharField(source='sender.username', read_only=True)
    
    class Meta:
        model = Notification
        fields = [
            'uuid', 'user', 'sender', 'sender_name', 'notification_type',
            'title', 'message', 'link', 'is_read', 'created_at',
            'read_at', 'metadata'
        ]
        read_only_fields = ['uuid', 'created_at', 'read_at']


class NotificationListSerializer(serializers.ModelSerializer):
    """Minimal notification serializer for lists."""
    sender_name = serializers.CharField(source='sender.username', read_only=True)
    
    class Meta:
        model = Notification
        fields = [
            'uuid', 'sender_name', 'notification_type',
            'title', 'is_read', 'created_at'
        ]


class MarkNotificationReadSerializer(serializers.Serializer):
    """Serializer for marking notifications as read."""
    notification_ids = serializers.ListField(
        child=serializers.UUIDField(),
        allow_empty=False
    )


# ==================== USER VERIFICATION ====================

class UserVerificationSerializer(serializers.ModelSerializer):
    """Serializer for user verification."""
    
    class Meta:
        model = UserVerification
        fields = [
            'uuid', 'user', 'verification_type', 'token',
            'is_verified', 'created_at', 'expires_at', 'verified_at'
        ]
        read_only_fields = [
            'uuid', 'token', 'is_verified', 'created_at',
            'expires_at', 'verified_at'
        ]


class VerifyTokenSerializer(serializers.Serializer):
    """Serializer for token verification."""
    token = serializers.CharField(required=True)


# ==================== AUDIT LOGS ====================

class AuditLogSerializer(serializers.ModelSerializer):
    """Serializer for audit logs."""
    user_name = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = AuditLog
        fields = [
            'uuid', 'user', 'user_name', 'action', 'resource_type',
            'resource_id', 'changes', 'ip_address', 'user_agent',
            'timestamp'
        ]
        read_only_fields = ['uuid', 'timestamp']


# ==================== WEBHOOKS ====================

class WebhookSerializer(serializers.ModelSerializer):
    """Serializer for webhooks."""
    
    class Meta:
        model = Webhook
        fields = [
            'uuid', 'user', 'url', 'events', 'is_active',
            'secret', 'created_at', 'updated_at'
        ]
        read_only_fields = ['uuid', 'secret', 'created_at', 'updated_at']
        extra_kwargs = {'secret': {'write_only': False}}


class WebhookDeliverySerializer(serializers.ModelSerializer):
    """Serializer for webhook delivery attempts."""
    
    class Meta:
        model = WebhookDelivery
        fields = [
            'uuid', 'webhook', 'event', 'payload', 'status',
            'response_code', 'response_body', 'attempted_at',
            'completed_at', 'retry_count'
        ]
        read_only_fields = ['uuid', 'attempted_at', 'completed_at']


# ==================== FEATURE FLAGS ====================

class FeatureFlagSerializer(serializers.ModelSerializer):
    """Serializer for feature flags."""
    
    class Meta:
        model = FeatureFlag
        fields = [
            'uuid', 'name', 'key', 'is_enabled', 'description',
            'rollout_percentage', 'user_whitelist', 'user_blacklist',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['uuid', 'created_at', 'updated_at']


# ==================== ORGANIZATIONS ====================

class OrganizationSerializer(serializers.ModelSerializer):
    """Serializer for organizations."""
    owner_name = serializers.CharField(source='owner.username', read_only=True)
    members_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Organization
        fields = [
            'id', 'name', 'slug', 'description', 'logo',
            'website', 'owner', 'owner_name', 'is_verified',
            'members_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'slug', 'is_verified', 'created_at', 'updated_at']
    
    def get_members_count(self, obj):
        return obj.members.count()


class OrganizationMembershipSerializer(serializers.ModelSerializer):
    """Serializer for organization memberships."""
    user_name = serializers.CharField(source='user.username', read_only=True)
    organization_name = serializers.CharField(source='organization.name', read_only=True)
    
    class Meta:
        model = OrganizationMembership
        fields = [
            'uuid', 'user', 'user_name', 'organization',
            'organization_name', 'role', 'joined_at'
        ]
        read_only_fields = ['uuid', 'joined_at']


class InviteToOrganizationSerializer(serializers.Serializer):
    """Serializer for inviting users to organization."""
    email = serializers.EmailField(required=True)
    role = serializers.ChoiceField(
        choices=['admin', 'member', 'viewer'],
        default='member'
    )
# ==================== DIRECT MESSAGES ====================

class DirectMessageSerializer(serializers.ModelSerializer):
    """Serializer for direct messages."""
    sender_name = serializers.CharField(source='sender.username', read_only=True)
    receiver_name = serializers.CharField(source='receiver.username', read_only=True)
    
    class Meta:
        model = DirectMessage
        fields = [
            'uuid', 'sender', 'sender_name', 'receiver', 'receiver_name',
            'content', 'is_read', 'sent_at', 'read_at'
        ]
        read_only_fields = ['uuid', 'is_read', 'sent_at', 'read_at']


class SendMessageSerializer(serializers.Serializer):
    """Serializer for sending messages."""
    receiver_id = serializers.UUIDField(required=True)
    content = serializers.CharField(required=True, min_length=1, max_length=5000)
    
    def validate_content(self, value):
        if not value.strip():
            raise serializers.ValidationError("Message cannot be empty.")
        return value.strip()


# ==================== ACHIEVEMENTS ====================

class AchievementSerializer(serializers.ModelSerializer):
    """Serializer for achievements."""
    
    class Meta:
        model = Achievement
        fields = [
            'uuid', 'name', 'description', 'icon', 'category',
            'requirement', 'points', 'is_secret', 'created_at'
        ]
        read_only_fields = ['uuid', 'created_at']


class UserAchievementSerializer(serializers.ModelSerializer):
    """Serializer for user achievements."""
    achievement = AchievementSerializer(read_only=True)
    user_name = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = UserAchievement
        fields = [
            'uuid', 'user', 'user_name', 'achievement',
            'earned_at', 'progress', 'is_completed'
        ]
        read_only_fields = ['uuid', 'earned_at']


# ==================== STATISTICS & ANALYTICS ====================

class UserStatisticsSerializer(serializers.Serializer):
    """Serializer for user statistics."""
    total_points = serializers.IntegerField()
    badges_count = serializers.IntegerField()
    level = serializers.IntegerField()
    rank = serializers.IntegerField()
    total_activities = serializers.IntegerField()
    quizzes_completed = serializers.IntegerField()
    exams_completed = serializers.IntegerField()
    study_time_hours = serializers.FloatField()
    achievements_unlocked = serializers.IntegerField()
    streak_days = serializers.IntegerField()


class LeaderboardEntrySerializer(serializers.Serializer):
    """Serializer for leaderboard entries."""
    rank = serializers.IntegerField()
    user_uuid = serializers.UUIDField()
    username = serializers.CharField()
    profile_image = serializers.URLField(allow_null=True)
    points = serializers.IntegerField()
    level = serializers.IntegerField()
    badges_count = serializers.IntegerField()


class DashboardOverviewSerializer(serializers.Serializer):
    """Serializer for dashboard overview data."""
    user = serializers.DictField()
    statistics = UserStatisticsSerializer()
    recent_activities = ActivitySerializer(many=True)
    recent_badges = serializers.ListField()
    achievements_progress = serializers.ListField()
    study_streak = serializers.IntegerField()


# ==================== FOLLOW SYSTEM ====================

class FollowSerializer(serializers.Serializer):
    """Serializer for follow/unfollow actions."""
    target_user_id = serializers.UUIDField(required=True)


class FollowerSerializer(serializers.Serializer):
    """Serializer for follower/following lists."""
    uuid = serializers.UUIDField()
    username = serializers.CharField()
    profile_image = serializers.URLField(allow_null=True)
    followers_count = serializers.IntegerField()
    is_following = serializers.BooleanField()

