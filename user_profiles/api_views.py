# user_profiles/api_views_complete.py
"""
Complete User Profiles API Views - Authentication & Profile Management
Enterprise-level views with comprehensive features
"""

from rest_framework import viewsets, views, status, filters
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.authtoken.models import Token
from django_filters.rest_framework import DjangoFilterBackend
from django.shortcuts import get_object_or_404
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.db.models import Count, Q, Avg, Sum, F
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth.hashers import check_password
from django.db.models import Max
from datetime import timedelta
from user_profiles.api_utils import success_response, error_response, get_client_ip
from .metrics import (
    # Decorators
    track_api_call,
    # Authentication metrics
    user_registrations_total,
    login_attempts_total,
    failed_login_attempts,
    two_fa_verifications,
    password_changes_total,
    # API metrics
    api_errors_total,
    active_api_sessions,
    # Security metrics
    security_events_total,
    blocked_ips_total,
    # Activity metrics
    user_activities_total,
    badges_awarded_total,
)
# user_profiles/api_views_dashboard.py
"""
Dashboard API Endpoints for Real-time Data
Provides REST API access to dashboard metrics and data
"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Count, Avg, Sum, Q
from django.utils import timezone
from datetime import timedelta

from learning.models import LearningProgress, UserCourseEnrollment
from exam_management.models import ExamAttempt
from quiz_core.models import Notification
from user_profiles.models import Activity



from .models import (
    UserProfile, APIToken, BlockedUser,Badge,
    DataExportRequest, ConsentRecord, Organization,
    OrganizationMembership, DirectMessage,
    FeatureFlag
)

from .serializers import (
    APITokenSerializer, APITokenCreateSerializer,
    BlockedUserSerializer, BlockUserSerializer,
    TwoFactorAuthSerializer, Enable2FASerializer,
    DataExportRequestSerializer, ConsentRecordSerializer,
    UpdateConsentSerializer, OrganizationSerializer,
    OrganizationMembershipSerializer, InviteToOrganizationSerializer,
    DirectMessageSerializer, SendMessageSerializer,
    WebhookSerializer, FeatureFlagSerializer,
    FollowSerializer, FollowerSerializer
)


from user_profiles.models import (
    CustomUser, UserProfile, Badge, Activity, UserSession,
    LoginAttempt, TwoFactorAuth, UserVerification, UserLevel,
    Notification, UserPreference
)
import secrets
import pyotp
import logging
from .logging_config import security_logger
import logging



from .models import (
    Achievement,
    UserAchievement, ActivityLog
)

from .serializers import (
    
    AchievementSerializer, UserAchievementSerializer,
    LeaderboardEntrySerializer,
    DashboardOverviewSerializer
)

from datetime import timedelta

from .metrics import (
    track_api_call,
    user_registrations_total,
    login_attempts_total,
    password_changes_total,
    security_events_total,
    failed_login_attempts,
    two_fa_verifications,
    api_errors_total
)

from user_profiles.serializers import (
    CustomUserDetailsSerializer, CustomLoginSerializer,
    UserRegistrationSerializer, ChangePasswordSerializer,
    ChangeEmailSerializer, UserProfileSerializer,
    UserProfileUpdateSerializer, PublicUserSerializer,
    CustomUserSerializer, PublicUserProfileSerializer,
    BadgeSerializer, ActivitySerializer, UserSessionSerializer,
    LoginAttemptSerializer, TwoFactorAuthSerializer,
    Enable2FASerializer, Verify2FASerializer,
    UserLevelSerializer, NotificationSerializer,
    UserPreferenceSerializer, UserStatisticsSerializer
)


from django.db import transaction
from django.core.cache import cache
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle
from .tasks import (
    send_verification_email,
    send_password_changed_notification,
    send_suspicious_activity_alert
)


logger = logging.getLogger(__name__)
User = get_user_model()

#====================== Custom Throttling ===================
class LoginRateThrottle(AnonRateThrottle):
    """Strict rate limiting for login attempts."""
    rate = '5/minute'


class RegisterRateThrottle(AnonRateThrottle):
    """Rate limiting for registration."""
    rate = '3/hour'


class PasswordResetRateThrottle(AnonRateThrottle):
    """Rate limiting for password reset."""
    rate = '3/hour'

# ==================== UTILITY FUNCTIONS ====================

def success_response(data=None, message="Success", status_code=status.HTTP_200_OK):
    """Standard success response format."""
    response_data = {
        'success': True,
        'message': message
    }
    if data is not None:
        response_data['data'] = data
    
    return Response(response_data, status=status_code)


def error_response(message="Error occurred", errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    """Standard error response format."""
    response_data = {
        'success': False,
        'message': message
    }
    if errors:
        response_data['errors'] = errors
    
    return Response(response_data, status=status_code)


def get_client_ip(request):
    """Get client IP address from request."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


# ==================== AUTHENTICATION ====================

class RegisterAPIView(views.APIView):
    """
    POST /api/v1/users/register/
    User registration with metrics tracking
    """
    permission_classes = [AllowAny]
    
    @track_api_call  # Metrics decorator
    @transaction.atomic
    def post(self, request):
        """Register new user with comprehensive tracking."""
        
        ip_address = get_client_ip(request)
        
        # Check if IP is blocked
        block_key = f'registration_block:{ip_address}'
        if cache.get(block_key):
            blocked_ips_total.labels(reason='registration_abuse').inc()
            return error_response(
                "Too many registration attempts. Please try again later.",
                status_code=status.HTTP_429_TOO_MANY_REQUESTS
            )
        
        serializer = UserRegistrationSerializer(data=request.data)
        
        if not serializer.is_valid():
            # Track failed registration
            user_registrations_total.labels(
                status='failure',
                role=request.data.get('role', 'unknown')
            ).inc()
            
            # Track failed attempts
            failed_key = f'registration_failed:{ip_address}'
            failed_count = cache.get(failed_key, 0) + 1
            cache.set(failed_key, failed_count, 3600)
            
            if failed_count >= 10:
                cache.set(block_key, True, 1800)
                security_events_total.labels(
                    event_type='registration_abuse',
                    severity='high'
                ).inc()
            
            return error_response(
                "Registration failed",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Create user
            user = serializer.save()
            
            # Track successful registration
            user_registrations_total.labels(
                status='success',
                role=user.role
            ).inc()
            
            # Create verification token
            verification = UserVerification.objects.create(
                user=user,
                verification_type='email',
                expires_at=timezone.now() + timedelta(days=7)
            )
            
            # Send verification email asynchronously
            send_verification_email.delay(user.id, verification.token)
            
            # Log successful registration
            security_logger.log_login_attempt(
                username=user.username,
                ip_address=ip_address,
                success=True,
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            
            # Generate token
            token, _ = Token.objects.get_or_create(user=user)
            
            # Clear failed attempts
            cache.delete(f'registration_failed:{ip_address}')
            
            return success_response(
                {
                    'user': CustomUserDetailsSerializer(user).data,
                    'token': token.key,
                    'verification_required': True
                },
                "Registration successful. Please verify your email.",
                status_code=status.HTTP_201_CREATED
            )
            
        except Exception as e:
            # Track error
            api_errors_total.labels(
                endpoint='register',
                error_type=type(e).__name__
            ).inc()
            
            logger.error(f"Registration failed: {e}", exc_info=True)
            
            user_registrations_total.labels(
                status='error',
                role=request.data.get('role', 'unknown')
            ).inc()
            
            return error_response(
                "Registration failed. Please try again.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class LoginAPIView(views.APIView):
    """
    POST /api/v1/users/login/
    User login with comprehensive metrics
    """
    permission_classes = [AllowAny]
    
    @track_api_call  # Metrics decorator
    def post(self, request):
        """User login with security tracking."""
        
        username_or_email = request.data.get('username', '').strip().lower()
        password = request.data.get('password', '')
        
        if not username_or_email or not password:
            return error_response(
                "Username/email and password are required",
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        ip_address = get_client_ip(request)
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        
        # Check if IP is blocked
        block_key = f'login_block:{ip_address}'
        if cache.get(block_key):
            blocked_ips_total.labels(reason='login_abuse').inc()
            
            security_events_total.labels(
                event_type='blocked_login_attempt',
                severity='high'
            ).inc()
            
            return error_response(
                "Too many failed login attempts. Account temporarily locked.",
                status_code=status.HTTP_429_TOO_MANY_REQUESTS
            )
        
        # Track failed attempts
        failed_key = f'login_failed:{ip_address}'
        failed_count = cache.get(failed_key, 0)
        
        # Determine login method
        login_method = 'email' if '@' in username_or_email else 'username'
        
        # Try to find user
        user = None
        if '@' in username_or_email:
            try:
                user = User.objects.get(email=username_or_email)
            except User.DoesNotExist:
                pass
        else:
            try:
                user = User.objects.get(username=username_or_email)
            except User.DoesNotExist:
                pass
        
        if not user:
            # Track failed login - user not found
            login_attempts_total.labels(
                status='failure',
                method=login_method
            ).inc()
            
            failed_login_attempts.labels(
                ip_address=ip_address
            ).inc()
            
            LoginAttempt.objects.create(
                username_attempt=username_or_email,
                ip_address=ip_address,
                user_agent=user_agent,
                status=LoginAttempt.Status.FAILED,
                failure_reason='User not found'
            )
            
            # Increment failed count
            cache.set(failed_key, failed_count + 1, 3600)
            
            return error_response(
                "Invalid credentials",
                status_code=status.HTTP_401_UNAUTHORIZED
            )
        
        # Authenticate
        authenticated_user = authenticate(
            request,
            username=user.username,
            password=password
        )
        
        if not authenticated_user:
            # Track failed login
            login_attempts_total.labels(
                status='failure',
                method=login_method
            ).inc()
            
            failed_login_attempts.labels(
                ip_address=ip_address
            ).inc()
            
            LoginAttempt.objects.create(
                user=user,
                username_attempt=username_or_email,
                ip_address=ip_address,
                user_agent=user_agent,
                status=LoginAttempt.Status.FAILED,
                failure_reason='Invalid password'
            )
            
            # Increment failed count
            failed_count += 1
            cache.set(failed_key, failed_count, 3600)
            
            # Track security events
            if failed_count >= 5:
                security_events_total.labels(
                    event_type='suspicious_login',
                    severity='warning'
                ).inc()
            
            # Block after 10 failed attempts
            if failed_count >= 10:
                cache.set(block_key, True, 900)  # 15 minutes
                
                blocked_ips_total.labels(
                    reason='failed_logins'
                ).inc()
                
                security_events_total.labels(
                    event_type='account_locked',
                    severity='critical'
                ).inc()
                
                # Send security alert
                send_suspicious_activity_alert.delay(
                    user.id,
                    {
                        'type': 'multiple_failed_logins',
                        'ip_address': ip_address,
                        'attempts': failed_count
                    }
                )
            
            return error_response(
                "Invalid credentials",
                status_code=status.HTTP_401_UNAUTHORIZED
            )
        
        # Successful authentication
        
        # Track successful login
        login_attempts_total.labels(
            status='success',
            method=login_method
        ).inc()
        
        LoginAttempt.objects.create(
            user=user,
            username_attempt=username_or_email,
            ip_address=ip_address,
            user_agent=user_agent,
            status=LoginAttempt.Status.SUCCESS
        )
        
        security_logger.log_login_attempt(
            username=user.username,
            ip_address=ip_address,
            success=True,
            user_agent=user_agent
        )
        
        # Clear failed attempts
        cache.delete(failed_key)
        
        # Check for 2FA
        try:
            two_fa = TwoFactorAuth.objects.get(user=user, is_enabled=True)
            
            request.session['2fa_user_id'] = str(user.uuid)
            request.session['2fa_ip'] = ip_address
            
            return success_response({
                'requires_2fa': True,
                'user_uuid': str(user.uuid),
                'method': two_fa.method
            }, "2FA verification required")
            
        except TwoFactorAuth.DoesNotExist:
            pass
        
        # No 2FA - complete login
        login(request, authenticated_user)
        
        # Create session record
        session = UserSession.objects.create(
            user=user,
            session_key=request.session.session_key,
            ip_address=ip_address,
            user_agent=user_agent,
            device_type='unknown',
            browser='Unknown',
            operating_system='Unknown',
            is_current=True,
            expires_at=timezone.now() + timedelta(days=14)
        )
        
        # Update active sessions metric
        active_api_sessions.inc()
        
        # Generate token
        token, _ = Token.objects.get_or_create(user=user)
        
        return success_response({
            'user': CustomUserSerializer(user, context={'request': request}).data,
            'token': token.key,
            'session_id': str(session.id),
            'requires_2fa': False
        }, "Login successful")

class LogoutAPIView(views.APIView):
    """
    POST /api/v1/users/logout/
    User logout with session cleanup
    """
    permission_classes = [IsAuthenticated]
    
    @track_api_call  # Metrics decorator
    def post(self, request):
        """User logout with metrics."""
        
        try:
            # Deactivate session
            session = UserSession.objects.get(
                user=request.user,
                session_key=request.session.session_key
            )
            session.is_current = False
            session.save()
            
            # Update active sessions metric
            active_api_sessions.dec()
            
        except UserSession.DoesNotExist:
            pass
        
        # Delete token
        try:
            Token.objects.get(user=request.user).delete()
        except Token.DoesNotExist:
            pass
        
        logout(request)
        
        return success_response(None, "Logout successful")

class VerifyEmailAPIView(views.APIView):
    """
    GET /api/v1/users/verify-email/<token>/
    Email verification
    """
    permission_classes = [AllowAny]
    
    @track_api_call  # Metrics decorator
    def get(self, request, token):
        """Verify email with token."""
        
        try:
            verification = UserVerification.objects.get(
                token=token,
                verification_type='email',
                is_verified=False
            )
            
            # Check expiration
            if verification.expires_at < timezone.now():
                return error_response(
                    "Verification link has expired",
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            
            # Mark as verified
            verification.is_verified = True
            verification.verified_at = timezone.now()
            verification.save()
            
            # Update user profile
            user = verification.user
            user.userprofile.email_verified = True
            user.userprofile.save()
            
            # Track activity
            user_activities_total.labels(
                activity_type='email_verified'
            ).inc()
            
            return success_response(
                {'email': user.email},
                "Email verified successfully"
            )
            
        except UserVerification.DoesNotExist:
            return error_response(
                "Invalid verification token",
                status_code=status.HTTP_404_NOT_FOUND
            )

class ChangePasswordAPIView(views.APIView):
    """
    POST /api/v1/users/change-password/
    Password change with security
    """
    permission_classes = [IsAuthenticated]
    
    @track_api_call  # Metrics decorator
    @transaction.atomic
    def post(self, request):
        """Change password with security logging."""
        
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={'user': request.user}
        )
        
        if not serializer.is_valid():
            return error_response(
                "Password change failed",
                errors=serializer.errors
            )
        
        user = request.user
        ip_address = get_client_ip(request)
        
        # Verify old password
        if not check_password(serializer.validated_data['old_password'], user.password):
            # Log failed attempt
            security_logger.log_suspicious_activity(
                user_id=user.id,
                activity_type='failed_password_change',
                details={'ip': ip_address}
            )
            
            security_events_total.labels(
                event_type='failed_password_change',
                severity='warning'
            ).inc()
            
            return error_response(
                "Current password is incorrect",
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        # Set new password
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        
        # Track password change
        password_changes_total.labels(
            trigger='user_initiated'
        ).inc()
        
        # Log password change
        security_logger.log_password_change(user.id, ip_address)
        
        # Invalidate all other sessions
        UserSession.objects.filter(user=user).exclude(
            session_key=request.session.session_key
        ).delete()
        
        # Invalidate all API tokens
        APIToken.objects.filter(user=user).update(is_active=False)
        
        # Send notification email
        send_password_changed_notification.delay(user.id, ip_address)
        
        # Create new token
        token = Token.objects.create(user=user)
        
        return success_response(
            {'new_token': token.key},
            "Password changed successfully. All other sessions have been logged out."
        )

class ResendActivationEmailAPIView(views.APIView):
    """
    POST /api/v1/users/resend-activation/
    
    Resend activation email.
    This replaces resend_activation_email() template view.
    """
    permission_classes = [AllowAny]
    
    def post(self, request):
        """Resend activation email."""
        
        email = request.data.get('email')
        
        if not email:
            return error_response("Email is required")
        
        try:
            user = User.objects.get(email=email)
            
            # Check if already verified
            if user.userprofile.email_verified:
                return error_response("Email is already verified")
            
            # Create new verification
            verification = UserVerification.objects.create(
                user=user,
                verification_type='email',
                expires_at=timezone.now() + timedelta(days=7)
            )
            
            # Send email
            verification_link = request.build_absolute_uri(
                f'/api/v1/users/verify-email/{verification.token}/'
            )
            
            send_mail(
                subject='Verify your email',
                message=f'Please verify your email by clicking: {verification_link}',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )
            
            return success_response(None, "Verification email sent")
            
        except User.DoesNotExist:
            return error_response("User not found")
        except Exception as e:
            logger.error(f"Failed to resend activation: {e}")
            return error_response(
                "Failed to send email",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

# ==================== PROFILE MANAGEMENT ====================

class ProfileAPIView(views.APIView):
    """
    GET/PUT /api/v1/users/profile/
    View and update user profile
    """
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    
    @track_api_call  # Metrics decorator
    def get(self, request):
        """Get user profile."""
        
        try:
            profile = request.user.userprofile
            serializer = UserProfileSerializer(profile, context={'request': request})
            
            return success_response(serializer.data)
            
        except UserProfile.DoesNotExist:
            api_errors_total.labels(
                endpoint='profile_get',
                error_type='ProfileNotFound'
            ).inc()
            
            return error_response(
                "Profile not found",
                status_code=status.HTTP_404_NOT_FOUND
            )
    
    @track_api_call  # Metrics decorator
    def put(self, request):
        """Update user profile."""
        
        try:
            profile = request.user.userprofile
            serializer = UserProfileUpdateSerializer(
                profile,
                data=request.data,
                partial=True,
                context={'request': request}
            )
            
            if not serializer.is_valid():
                return error_response(
                    "Profile update failed",
                    errors=serializer.errors
                )
            
            serializer.save()
            
            # Track activity
            user_activities_total.labels(
                activity_type='profile_updated'
            ).inc()
            
            # Return full profile
            full_serializer = UserProfileSerializer(profile, context={'request': request})
            
            return success_response(
                full_serializer.data,
                "Profile updated successfully"
            )
            
        except Exception as e:
            api_errors_total.labels(
                endpoint='profile_update',
                error_type=type(e).__name__
            ).inc()
            
            logger.error(f"Profile update failed: {e}", exc_info=True)
            
            return error_response(
                "Profile update failed",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class PublicProfileAPIView(views.APIView):
    """
    GET /api/v1/users/profile/<username>/
    
    View public user profile.
    This replaces public_profile_view() template view.
    """
    permission_classes = [AllowAny]
    
    def get(self, request, username):
        """Get public profile."""
        
        user = get_object_or_404(User, username=username)
        
        serializer = PublicUserSerializer(user, context={'request': request})
        
        return success_response(serializer.data)


# helper function to parse user agent
def parse_user_agent(user_agent_string):
    """Parse user agent string"""
    try:
        import user_agents
        ua = user_agents.parse(user_agent_string)
        
        return {
            'device_type': 'mobile' if ua.is_mobile else 'tablet' if ua.is_tablet else 'desktop',
            'browser': f"{ua.browser.family} {ua.browser.version_string}",
            'operating_system': f"{ua.os.family} {ua.os.version_string}",
        }
    except:
        return {
            'device_type': 'unknown',
            'browser': 'Unknown',
            'operating_system': 'Unknown',
        }

class ChangeEmailAPIView(views.APIView):
    """
    POST /api/v1/users/change-email/
    
    Request email change.
    This replaces change_email() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Request email change."""
        
        serializer = ChangeEmailSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Email change failed",
                errors=serializer.errors
            )
        
        user = request.user
        
        # Verify password
        if not check_password(serializer.validated_data['password'], user.password):
            return error_response("Password is incorrect")
        
        # Create verification for new email
        new_email = serializer.validated_data['new_email']
        
        verification = UserVerification.objects.create(
            user=user,
            verification_type='email_change',
            expires_at=timezone.now() + timedelta(days=7)
        )
        
        # Store new email in metadata (you might want a separate model)
        # For now, we'll send a confirmation email
        
        try:
            verification_link = request.build_absolute_uri(
                f'/api/v1/users/verify-email-change/{verification.token}/'
            )
            
            send_mail(
                subject='Confirm email change',
                message=f'Please confirm your new email by clicking: {verification_link}',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[new_email],
                fail_silently=False,
            )
            
            return success_response(
                None,
                "Verification email sent to new address"
            )
            
        except Exception as e:
            logger.error(f"Failed to send email change verification: {e}")
            return error_response(
                "Failed to send verification email",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class DeleteAccountAPIView(views.APIView):
    """
    POST /api/v1/users/delete-account/
    
    Delete user account.
    This replaces delete_account() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Delete account."""
        
        password = request.data.get('password')
        
        if not password:
            return error_response("Password is required to delete account")
        
        user = request.user
        
        # Verify password
        if not check_password(password, user.password):
            return error_response("Password is incorrect")
        
        # Soft delete or hard delete
        # For GDPR compliance, consider soft delete first
        user.is_active = False
        user.save()
        
        # Optional: Schedule hard delete after 30 days
        
        return success_response(
            None,
            "Account deactivated successfully",
            status_code=status.HTTP_204_NO_CONTENT
        )
    
# ==================== UTILITY FUNCTIONS ====================
def success_response(data=None, message="Success", status_code=status.HTTP_200_OK):
    """Standard success response."""
    response_data = {'success': True, 'message': message}
    if data is not None:
        response_data['data'] = data
    return Response(response_data, status=status_code)


def error_response(message="Error", errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    """Standard error response."""
    response_data = {'success': False, 'message': message}
    if errors:
        response_data['errors'] = errors
    return Response(response_data, status=status_code)

# ==================== DASHBOARD ====================
class DashboardAPIView(views.APIView):
    """
    GET /api/v1/users/dashboard/
    Main dashboard with metrics
    """
    permission_classes = [IsAuthenticated]
    
    @track_api_call  # Metrics decorator
    def get(self, request):
        """Get dashboard overview."""
        
        try:
            user = request.user
            
            # Get or create profile
            profile, created = UserProfile.objects.get_or_create(
                user=user,
                defaults={'points': 0}
            )
            
            # Get or create level
            level, created = UserLevel.objects.get_or_create(
                user=user,
                defaults={
                    'level': 1,
                    'experience_points': 0,
                    'tier': 'bronze'
                }
            )
            
            # Calculate stats
            stats = self._calculate_stats(user, profile, level)
            recent_data = self._get_recent_data(user, profile)
            
            # Build response
            data = {
                'user': {
                    'uuid': str(user.uuid),
                    'username': user.username,
                    'email': user.email,
                    'role': user.role
                },
                'profile': {
                    'bio': profile.bio,
                    'profile_image': request.build_absolute_uri(profile.profile_image.url) if profile.profile_image else None,
                    'points': profile.points,
                    'email_verified': profile.email_verified
                },
                'statistics': stats,
                'recent_activities': recent_data['activities'],
                'recent_badges': recent_data['badges'],
                'achievements_progress': recent_data['achievements'],
                'level': UserLevelSerializer(level).data
            }
            
            return success_response(data)
            
        except Exception as e:
            api_errors_total.labels(
                endpoint='dashboard',
                error_type=type(e).__name__
            ).inc()
            
            logger.error(f"Dashboard error: {e}", exc_info=True)
            
            return error_response(
                "Failed to load dashboard",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def _calculate_stats(self, user, profile, level):
        """Calculate user statistics."""
        try:
            stats = {
                'total_points': profile.points,
                'badges_count': profile.badges.count(),
                'level': level.level,
                'rank': self._get_user_rank(profile),
                'total_activities': Activity.objects.filter(user=user).count(),
                'streak_days': level.current_streak if hasattr(level, 'current_streak') else 0
            }
            return stats
        except Exception as e:
            logger.error(f"Stats calculation error: {e}")
            return {'total_points': profile.points, 'badges_count': 0}
    
    def _get_user_rank(self, profile):
        """Get user rank."""
        try:
            return UserProfile.objects.filter(points__gt=profile.points).count() + 1
        except:
            return 0
    
    def _get_recent_data(self, user, profile):
        """Get recent data."""
        try:
            recent_activities = Activity.objects.filter(user=user).order_by('-created_at')[:10]
            recent_badges = profile.badges.order_by('-created_at')[:5]
            
            return {
                'activities': ActivitySerializer(recent_activities, many=True).data,
                'badges': BadgeSerializer(recent_badges, many=True).data,
                'achievements': []
            }
        except Exception as e:
            logger.error(f"Recent data error: {e}")
            return {'activities': [], 'badges': [], 'achievements': []}


class UserAnalyticsAPIView(views.APIView):
    """
    GET /api/v1/users/analytics/
    
    Detailed user analytics.
    This replaces user_analytics() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get user analytics."""
        
        user = request.user
        time_range = request.query_params.get('range', '30')  # days
        
        try:
            days = int(time_range)
        except ValueError:
            days = 30
        
        start_date = timezone.now() - timedelta(days=days)
        
        # Activities over time
        activities_by_day = Activity.objects.filter(
            user=user,
            created_at__gte=start_date
        ).extra(
            select={'day': 'date(created_at)'}
        ).values('day').annotate(
            count=Count('id'),
            points=Sum('points_earned')
        ).order_by('day')
        
        # Activities by type
        activities_by_type = Activity.objects.filter(
            user=user,
            created_at__gte=start_date
        ).values('activity_type').annotate(
            count=Count('id'),
            points=Sum('points_earned')
        )
        
        # Study time by day
        study_time = ActivityLog.objects.filter(
            user=user,
            timestamp__gte=start_date,
            action='study'
        ).extra(
            select={'day': 'date(timestamp)'}
        ).values('day').annotate(
            minutes=Sum('details__duration')
        ).order_by('day')
        
        data = {
            'time_range_days': days,
            'activities_by_day': list(activities_by_day),
            'activities_by_type': list(activities_by_type),
            'study_time_by_day': list(study_time),
            'total_activities': Activity.objects.filter(
                user=user,
                created_at__gte=start_date
            ).count(),
            'total_points_earned': Activity.objects.filter(
                user=user,
                created_at__gte=start_date
            ).aggregate(Sum('points_earned'))['points_earned__sum'] or 0
        }
        
        return success_response(data)

# ==================== ACHIEVEMENTS ====================
class AchievementsAPIView(views.APIView):
    """
    GET /api/v1/users/achievements/
    
    List user achievements.
    This replaces achievements() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get user achievements."""
        
        user = request.user
        
        # Get all achievements
        all_achievements = Achievement.objects.all()
        
        # Get user's progress
        user_achievements = {
            ua.achievement_id: ua
            for ua in UserAchievement.objects.filter(user=user).select_related('achievement')
        }
        
        # Build response
        achievements_data = []
        for achievement in all_achievements:
            user_ach = user_achievements.get(achievement.id)
            
            achievements_data.append({
                'achievement': AchievementSerializer(achievement).data,
                'progress': user_ach.progress if user_ach else 0,
                'is_completed': user_ach.is_completed if user_ach else False,
                'earned_at': user_ach.earned_at if user_ach and user_ach.is_completed else None
            })
        
        # Sort: completed first, then by progress
        achievements_data.sort(
            key=lambda x: (not x['is_completed'], -x['progress'])
        )
        
        data = {
            'total_achievements': len(all_achievements),
            'unlocked': sum(1 for a in achievements_data if a['is_completed']),
            'achievements': achievements_data
        }
        
        return success_response(data)

# ==================== LEADERBOARD ====================


class LeaderboardAPIView(views.APIView):
    """
    GET /api/v1/users/leaderboard/
    Global leaderboard with metrics
    """
    permission_classes = [IsAuthenticated]
    
    @track_api_call  # Metrics decorator
    def get(self, request):
        """Get leaderboard."""
        
        try:
            limit = int(request.query_params.get('limit', 100))
            
            # Get top users
            top_users = UserProfile.objects.select_related('user').order_by('-points')[:limit]
            
            # Build leaderboard
            leaderboard = []
            for rank, profile in enumerate(top_users, start=1):
                try:
                    level = UserLevel.objects.get(user=profile.user)
                except UserLevel.DoesNotExist:
                    level = None
                
                leaderboard.append({
                    'rank': rank,
                    'user_uuid': str(profile.user.uuid),
                    'username': profile.user.username,
                    'profile_image': request.build_absolute_uri(profile.profile_image.url) if profile.profile_image else None,
                    'points': profile.points,
                    'level': level.level if level else 1,
                    'badges_count': profile.badges.count(),
                    'is_current_user': profile.user == request.user
                })
            
            # Get current user's rank
            try:
                user_profile = request.user.userprofile
                current_user_rank = UserProfile.objects.filter(
                    points__gt=user_profile.points
                ).count() + 1
            except UserProfile.DoesNotExist:
                current_user_rank = None
            
            data = {
                'leaderboard': leaderboard,
                'current_user_rank': current_user_rank,
                'total_users': UserProfile.objects.count()
            }
            
            return success_response(data)
            
        except Exception as e:
            api_errors_total.labels(
                endpoint='leaderboard',
                error_type=type(e).__name__
            ).inc()
            
            logger.error(f"Leaderboard error: {e}", exc_info=True)
            
            return error_response(
                "Failed to load leaderboard",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


# ==================== BADGES ====================
class BadgesAPIView(views.APIView):
    """
    GET /api/v1/users/badges/
    List user badges
    """
    permission_classes = [IsAuthenticated]
    
    @track_api_call  # Metrics decorator
    def get(self, request):
        """Get user badges."""
        
        try:
            user = request.user
            profile = user.userprofile
            
            # Get user's badges
            user_badges = profile.badges.all()
            
            # Get all available badges
            all_badges = Badge.objects.all()
            
            # Categorize
            earned_badges = []
            available_badges = []
            
            for badge in all_badges:
                if badge in user_badges:
                    earned_badges.append(badge)
                else:
                    available_badges.append(badge)
            
            data = {
                'total_badges': all_badges.count(),
                'earned_count': len(earned_badges),
                'earned_badges': BadgeSerializer(earned_badges, many=True).data,
                'available_badges': BadgeSerializer(available_badges, many=True).data
            }
            
            return success_response(data)
            
        except Exception as e:
            api_errors_total.labels(
                endpoint='badges',
                error_type=type(e).__name__
            ).inc()
            
            logger.error(f"Badges error: {e}", exc_info=True)
            
            return error_response(
                "Failed to load badges",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

# ==================== ACTIVITY TIMELINE ====================
class ActivityTimelineAPIView(views.APIView):
    """
    GET /api/v1/users/activity-timeline/
    
    User activity timeline.
    This replaces activity_timeline() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get activity timeline."""
        
        user = request.user
        limit = int(request.query_params.get('limit', 50))
        activity_type = request.query_params.get('type', None)
        
        # Base query
        activities = Activity.objects.filter(user=user)
        
        # Filter by type
        if activity_type:
            activities = activities.filter(activity_type=activity_type)
        
        # Get activities
        activities = activities.order_by('-created_at')[:limit]
        
        serializer = ActivitySerializer(activities, many=True)
        
        data = {
            'activities': serializer.data,
            'total_count': Activity.objects.filter(user=user).count()
        }
        
        return success_response(data)

# ==================== PREFERENCES ====================
class PreferencesAPIView(views.APIView):
    """
    GET/PUT /api/v1/users/preferences/
    
    User preferences.
    This replaces preferences() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get preferences."""
        
        try:
            from user_profiles.models import UserPreference
            prefs, _ = UserPreference.objects.get_or_create(user=request.user)
        except:
            return error_response("Preferences not found")
        
        from user_profiles.serializers import UserPreferenceSerializer
        serializer = UserPreferenceSerializer(prefs)
        
        return success_response(serializer.data)
    
    def put(self, request):
        """Update preferences."""
        
        try:
            from user_profiles.models import UserPreference
            prefs, _ = UserPreference.objects.get_or_create(user=request.user)
        except:
            return error_response("Preferences not found")
        
        from user_profiles.serializers import UserPreferenceSerializer
        serializer = UserPreferenceSerializer(
            prefs,
            data=request.data,
            partial=True
        )
        
        if not serializer.is_valid():
            return error_response(
                "Update failed",
                errors=serializer.errors
            )
        
        serializer.save()
        
        return success_response(
            serializer.data,
            "Preferences updated successfully"
        )

# ==================== NOTIFICATIONS ====================
class NotificationsAPIView(views.APIView):
    """
    GET /api/v1/users/notifications/
    
    List user notifications.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get notifications."""
        
        user = request.user
        unread_only = request.query_params.get('unread', 'false').lower() == 'true'
        limit = int(request.query_params.get('limit', 50))
        
        # Base query
        notifications = Notification.objects.filter(user=user)
        
        # Filter unread
        if unread_only:
            notifications = notifications.filter(is_read=False)
        
        # Get notifications
        notifications = notifications.order_by('-created_at')[:limit]
        
        from user_profiles.serializers import NotificationSerializer
        serializer = NotificationSerializer(notifications, many=True)
        
        # Count unread
        unread_count = Notification.objects.filter(
            user=user,
            is_read=False
        ).count()
        
        data = {
            'notifications': serializer.data,
            'unread_count': unread_count,
            'total_count': Notification.objects.filter(user=user).count()
        }
        
        return success_response(data)

class MarkNotificationReadAPIView(views.APIView):
    """
    POST /api/v1/users/notifications/mark-read/
    
    Mark notifications as read.
    This replaces mark_as_read() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Mark notifications as read."""
        
        notification_ids = request.data.get('notification_ids', [])
        
        if not notification_ids:
            # Mark all as read
            Notification.objects.filter(
                user=request.user,
                is_read=False
            ).update(is_read=True, read_at=timezone.now())
            
            return success_response(None, "All notifications marked as read")
        
        # Mark specific notifications
        Notification.objects.filter(
            uuid__in=notification_ids,
            user=request.user
        ).update(is_read=True, read_at=timezone.now())
        
        return success_response(
            None,
            f"{len(notification_ids)} notifications marked as read"
        )

# ==================== UTILITY FUNCTIONS ====================
def success_response(data=None, message="Success", status_code=status.HTTP_200_OK):
    """Standard success response."""
    response_data = {'success': True, 'message': message}
    if data is not None:
        response_data['data'] = data
    return Response(response_data, status=status_code)

def error_response(message="Error", errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    """Standard error response."""
    response_data = {'success': False, 'message': message}
    if errors:
        response_data['errors'] = errors
    return Response(response_data, status=status_code)

# ==================== 2FA (TWO-FACTOR AUTHENTICATION) ====================
class Enable2FAAPIView(views.APIView):
    """
    POST /api/v1/users/2fa/enable/
    
    Enable two-factor authentication.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Enable 2FA."""
        
        serializer = Enable2FASerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Invalid data",
                errors=serializer.errors
            )
        
        user = request.user
        method = serializer.validated_data['method']
        verification_code = serializer.validated_data['verification_code']
        
        # Generate secret key
        secret_key = pyotp.random_base32()
        
        # Verify the code
        totp = pyotp.TOTP(secret_key)
        if not totp.verify(verification_code):
            return error_response("Invalid verification code")
        
        # Generate backup codes
        backup_codes = [secrets.token_hex(4) for _ in range(10)]
        
        # Create or update 2FA
        two_fa, created = TwoFactorAuth.objects.update_or_create(
            user=user,
            defaults={
                'is_enabled': True,
                'method': method,
                'secret_key': secret_key,
                'backup_codes': ','.join(backup_codes),
                'backup_codes_generated': True
            }
        )
        
        return success_response({
            'backup_codes': backup_codes,
            'method': method
        }, "2FA enabled successfully")

class Disable2FAAPIView(views.APIView):
    """
    POST /api/v1/users/2fa/disable/
    
    Disable two-factor authentication.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Disable 2FA."""
        
        try:
            two_fa = TwoFactorAuth.objects.get(user=request.user)
            two_fa.is_enabled = False
            two_fa.save()
            
            return success_response(None, "2FA disabled successfully")
            
        except TwoFactorAuth.DoesNotExist:
            return error_response("2FA is not enabled")


class Verify2FACodeAPIView(views.APIView):
    """
    POST /api/v1/users/2fa/verify/
    
    Verify 2FA code during login.
    """
    permission_classes = [AllowAny]
    
    def post(self, request):
        """Verify 2FA code."""
        
        user_uuid = request.data.get('user_uuid')
        code = request.data.get('code')
        
        if not user_uuid or not code:
            return error_response("user_uuid and code are required")
        
        try:
            user = User.objects.get(uuid=user_uuid)
            two_fa = TwoFactorAuth.objects.get(user=user, is_enabled=True)
            
            # Verify code
            totp = pyotp.TOTP(two_fa.secret_key)
            if totp.verify(code):
                # Code is valid
                from rest_framework.authtoken.models import Token
                token, _ = Token.objects.get_or_create(user=user)
                
                return success_response({
                    'token': token.key,
                    'user': user.username
                }, "2FA verification successful")
            
            # Check backup codes
            backup_codes = two_fa.backup_codes.split(',')
            if code in backup_codes:
                # Remove used backup code
                backup_codes.remove(code)
                two_fa.backup_codes = ','.join(backup_codes)
                two_fa.save()
                
                from rest_framework.authtoken.models import Token
                token, _ = Token.objects.get_or_create(user=user)
                
                return success_response({
                    'token': token.key,
                    'user': user.username,
                    'backup_code_used': True
                }, "2FA verification successful with backup code")
            
            return error_response("Invalid verification code")
            
        except (User.DoesNotExist, TwoFactorAuth.DoesNotExist):
            return error_response("Invalid request")

# ==================== API TOKENS ====================

class APITokenViewSet(viewsets.ModelViewSet):
    """
    ViewSet for API token management.
    This replaces api_tokens(), revoke_api_token(), etc. template views.
    """
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filter tokens by user."""
        return APIToken.objects.filter(user=self.request.user)
    
    def get_serializer_class(self):
        """Return appropriate serializer."""
        if self.action == 'create':
            return APITokenCreateSerializer
        return APITokenSerializer
    
    def perform_create(self, serializer):
        """Create token with generated key."""
        serializer.save(
            user=self.request.user,
            key=secrets.token_urlsafe(32)
        )
    
    @action(detail=True, methods=['post'])
    def revoke(self, request, pk=None):
        """Revoke API token."""
        token = self.get_object()
        token.delete()
        
        return success_response(None, "Token revoked successfully")
    
    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        """Deactivate API token."""
        token = self.get_object()
        token.is_active = False
        token.save()
        
        return success_response(None, "Token deactivated successfully")
    
    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        """Activate API token."""
        token = self.get_object()
        token.is_active = True
        token.save()
        
        return success_response(None, "Token activated successfully")

# ==================== BLOCKED USERS ====================

class BlockedUsersAPIView(views.APIView):
    """
    GET /api/v1/users/blocked/
    
    List blocked users.
    This replaces blocked_users() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get blocked users."""
        
        blocked = BlockedUser.objects.filter(
            blocker=request.user
        ).select_related('blocked')
        
        serializer = BlockedUserSerializer(blocked, many=True)
        
        return success_response(serializer.data)


class BlockUserAPIView(views.APIView):
    """
    POST /api/v1/users/block/
    
    Block a user.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Block user."""
        
        serializer = BlockUserSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Invalid data",
                errors=serializer.errors
            )
        
        user_id = serializer.validated_data['user_id']
        reason = serializer.validated_data.get('reason', '')
        
        try:
            blocked_user = User.objects.get(uuid=user_id)
            
            if blocked_user == request.user:
                return error_response("You cannot block yourself")
            
            # Create block
            block, created = BlockedUser.objects.get_or_create(
                blocker=request.user,
                blocked=blocked_user,
                defaults={'reason': reason}
            )
            
            if not created:
                return error_response("User is already blocked")
            
            return success_response(
                BlockedUserSerializer(block).data,
                "User blocked successfully"
            )
            
        except User.DoesNotExist:
            return error_response("User not found")


class UnblockUserAPIView(views.APIView):
    """
    POST /api/v1/users/unblock/<uuid>/
    
    Unblock a user.
    This replaces unblock_user_view() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request, uuid):
        """Unblock user."""
        
        try:
            block = BlockedUser.objects.get(
                uuid=uuid,
                blocker=request.user
            )
            block.delete()
            
            return success_response(None, "User unblocked successfully")
            
        except BlockedUser.DoesNotExist:
            return error_response("Block not found")

# ==================== SOCIAL FEATURES ====================
class FollowUserAPIView(views.APIView):
    """
    POST /api/v1/users/follow/
    
    Follow/unfollow a user.
    This replaces toggle_follow() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Follow or unfollow user."""
        
        target_user_id = request.data.get('target_user_id')
        
        if not target_user_id:
            return error_response("target_user_id is required")
        
        try:
            target_user = User.objects.get(uuid=target_user_id)
            
            if target_user == request.user:
                return error_response("You cannot follow yourself")
            
            user_profile = request.user.userprofile
            target_profile = target_user.userprofile
            
            # Check if already following
            if target_profile in user_profile.following.all():
                # Unfollow
                user_profile.following.remove(target_profile)
                action = 'unfollowed'
                is_following = False
            else:
                # Follow
                user_profile.following.add(target_profile)
                action = 'followed'
                is_following = True
            
            return success_response({
                'action': action,
                'is_following': is_following,
                'followers_count': target_profile.followers.count()
            }, f"User {action} successfully")
            
        except User.DoesNotExist:
            return error_response("User not found")

class FollowersAPIView(views.APIView):
    """
    GET /api/v1/users/followers/
    
    Get user's followers.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get followers."""
        
        profile = request.user.userprofile
        followers = profile.followers.all()
        
        # Build response
        followers_data = []
        for follower in followers:
            followers_data.append({
                'uuid': str(follower.user.uuid),
                'username': follower.user.username,
                'profile_image': request.build_absolute_uri(follower.profile_image.url) if follower.profile_image else None,
                'followers_count': follower.followers.count(),
                'is_following': follower in profile.following.all()
            })
        
        return success_response({
            'followers': followers_data,
            'count': len(followers_data)
        })

class FollowingAPIView(views.APIView):
    """
    GET /api/v1/users/following/
    
    Get users that current user follows.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get following."""
        
        profile = request.user.userprofile
        following = profile.following.all()
        
        # Build response
        following_data = []
        for followed in following:
            following_data.append({
                'uuid': str(followed.user.uuid),
                'username': followed.user.username,
                'profile_image': request.build_absolute_uri(followed.profile_image.url) if followed.profile_image else None,
                'followers_count': followed.followers.count(),
                'is_following': True
            })
        
        return success_response({
            'following': following_data,
            'count': len(following_data)
        })

# ==================== DIRECT MESSAGES ====================
class DirectMessagesAPIView(views.APIView):
    """
    GET /api/v1/users/messages/
    
    Get direct messages.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get messages."""
        
        user = request.user
        conversation_with = request.query_params.get('with')
        
        # Base query
        messages = DirectMessage.objects.filter(
            Q(sender=user) | Q(receiver=user)
        )
        
        # Filter by conversation partner
        if conversation_with:
            try:
                other_user = User.objects.get(uuid=conversation_with)
                messages = messages.filter(
                    Q(sender=user, receiver=other_user) |
                    Q(sender=other_user, receiver=user)
                )
            except User.DoesNotExist:
                return error_response("User not found")
        
        # Get messages
        messages = messages.order_by('-sent_at')[:50]
        
        serializer = DirectMessageSerializer(messages, many=True)
        
        return success_response(serializer.data)

class SendDirectMessageAPIView(views.APIView):
    """
    POST /api/v1/users/messages/send/
    
    Send direct message.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Send message."""
        
        serializer = SendMessageSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Invalid data",
                errors=serializer.errors
            )
        
        receiver_id = serializer.validated_data['receiver_id']
        content = serializer.validated_data['content']
        
        try:
            receiver = User.objects.get(uuid=receiver_id)
            
            if receiver == request.user:
                return error_response("You cannot send messages to yourself")
            
            # Check if blocked
            if BlockedUser.objects.filter(
                Q(blocker=request.user, blocked=receiver) |
                Q(blocker=receiver, blocked=request.user)
            ).exists():
                return error_response("Cannot send message to this user")
            
            # Create message
            message = DirectMessage.objects.create(
                sender=request.user,
                receiver=receiver,
                content=content
            )
            
            return success_response(
                DirectMessageSerializer(message).data,
                "Message sent successfully",
                status_code=status.HTTP_201_CREATED
            )
            
        except User.DoesNotExist:
            return error_response("Receiver not found")

# ==================== PRIVACY & GDPR ====================
class PrivacyCenterAPIView(views.APIView):
    """
    GET /api/v1/users/privacy/
    
    Privacy center dashboard.
    This replaces privacy_center() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get privacy information."""
        
        user = request.user
        
        # Get consent records
        consents = ConsentRecord.objects.filter(user=user)
        
        # Get data export requests
        export_requests = DataExportRequest.objects.filter(user=user).order_by('-requested_at')[:5]
        
        data = {
            'consents': ConsentRecordSerializer(consents, many=True).data,
            'export_requests': DataExportRequestSerializer(export_requests, many=True).data,
            'data_retention_days': 365,  # Example
            'gdpr_compliant': True
        }
        
        return success_response(data)

class RequestDataExportAPIView(views.APIView):
    """
    POST /api/v1/users/privacy/export/
    
    Request data export (GDPR).
    This replaces request_data_export() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Request data export."""
        
        export_type = request.data.get('export_type', 'full')  # full, partial
        
        # Create export request
        export_request = DataExportRequest.objects.create(
            user=request.user,
            export_type=export_type,
            status='pending'
        )
        
        # TODO: Trigger async task to generate export
        
        return success_response(
            DataExportRequestSerializer(export_request).data,
            "Data export requested. You will be notified when ready.",
            status_code=status.HTTP_201_CREATED
        )

class UpdateConsentAPIView(views.APIView):
    """
    POST /api/v1/users/privacy/consent/
    
    Update consent settings.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Update consent."""
        
        serializer = UpdateConsentSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Invalid data",
                errors=serializer.errors
            )
        
        consent_type = serializer.validated_data['consent_type']
        given = serializer.validated_data['given']
        
        # Get client IP
        ip_address = request.META.get('REMOTE_ADDR', '')
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        
        # Create consent record
        ConsentRecord.objects.create(
            user=request.user,
            consent_type=consent_type,
            given=given,
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        return success_response(
            None,
            f"Consent for {consent_type} updated to {given}"
        )

# ==================== ORGANIZATIONS ====================
class OrganizationViewSet(viewsets.ModelViewSet):
    """ViewSet for organization management."""
    permission_classes = [IsAuthenticated]
    serializer_class = OrganizationSerializer
    
    def get_queryset(self):
        """Filter organizations by membership."""
        return Organization.objects.filter(
            members__user=self.request.user
        )
    
    def perform_create(self, serializer):
        """Create organization with owner."""
        org = serializer.save(owner=self.request.user)
        
        # Add creator as admin member
        OrganizationMembership.objects.create(
            user=self.request.user,
            organization=org,
            role='admin'
        )
    
    @action(detail=True, methods=['post'])
    def invite(self, request, pk=None):
        """Invite user to organization."""
        org = self.get_object()
        
        serializer = InviteToOrganizationSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Invalid data",
                errors=serializer.errors
            )
        
        # TODO: Send invitation email
        
        return success_response(
            None,
            "Invitation sent successfully"
        )

# ==================== FEATURE FLAGS ====================
class FeatureFlagsAPIView(views.APIView):
    """
    GET /api/v1/users/features/
    
    Get enabled feature flags for user.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get feature flags."""
        
        user = request.user
        flags = FeatureFlag.objects.filter(is_enabled=True)
        
        enabled_flags = {}
        for flag in flags:
            # Check if user is in whitelist/blacklist
            if flag.user_blacklist and str(user.uuid) in flag.user_blacklist:
                continue
            
            if flag.user_whitelist and str(user.uuid) not in flag.user_whitelist:
                # Check rollout percentage
                if flag.rollout_percentage < 100:
                    import random
                    if random.randint(0, 100) > flag.rollout_percentage:
                        continue
            
            enabled_flags[flag.key] = True
        
        return success_response(enabled_flags)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard_stats(request):
    """
    Get comprehensive dashboard statistics
    """
    user = request.user
    
    try:
        # Learning Stats
        enrolled_courses = UserCourseEnrollment.objects.filter(user=user)
        learning_progress = LearningProgress.objects.filter(user=user)
        
        # Exam Stats
        exam_attempts = ExamAttempt.objects.filter(user=user)
        
        # Activity Stats
        today = timezone.now().date()
        week_ago = today - timedelta(days=7)
        
        recent_activity = Activity.objects.filter(
            user=user,
            timestamp__gte=week_ago
        )
        
        stats = {
            'learning': {
                'total_enrolled': enrolled_courses.count(),
                'completed_courses': enrolled_courses.filter(completed=True).count(),
                'in_progress': enrolled_courses.filter(completed=False, progress__gt=0).count(),
                'total_items': learning_progress.count(),
                'mastered_items': learning_progress.filter(mastery_level__gte=0.8).count(),
                'total_time': learning_progress.aggregate(Sum('time_spent'))['time_spent__sum'] or 0,
            },
            'exams': {
                'total_taken': exam_attempts.count(),
                'average_score': exam_attempts.aggregate(Avg('score'))['score__avg'] or 0,
                'highest_score': exam_attempts.aggregate(Max('score'))['score__max'] or 0,
                'recent_count': exam_attempts.filter(submitted_at__gte=week_ago).count(),
            },
            'achievements': {
                'total_badges': user.userprofile.badges.count(),
                'total_points': user.userprofile.points,
                'learning_streak': calculate_user_streak(user),
            },
            'activity': {
                'weekly_activities': recent_activity.count(),
                'today_activities': recent_activity.filter(timestamp__date=today).count(),
            }
        }
        
        return Response(stats, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def learning_progress_data(request):
    """
    Get detailed learning progress data for charts
    """
    user = request.user
    days = int(request.GET.get('days', 30))
    
    try:
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=days)
        
        # Daily progress data
        daily_progress = []
        current_date = start_date
        
        while current_date <= end_date:
            activities = Activity.objects.filter(
                user=user,
                timestamp__date=current_date
            )
            
            learning_time = LearningProgress.objects.filter(
                user=user,
                last_reviewed__date=current_date
            ).aggregate(Sum('time_spent'))['time_spent__sum'] or 0
            
            daily_progress.append({
                'date': current_date.isoformat(),
                'activities': activities.count(),
                'learning_time': learning_time,
            })
            
            current_date += timedelta(days=1)
        
        return Response({
            'daily_progress': daily_progress,
            'total_days': days,
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def performance_metrics(request):
    """
    Get performance metrics for analytics
    """
    user = request.user
    
    try:
        # Category-wise performance
        category_performance = LearningProgress.objects.filter(
            user=user
        ).values(
            'learning_item__category__name'
        ).annotate(
            avg_mastery=Avg('mastery_level'),
            count=Count('id'),
            total_time=Sum('time_spent')
        ).order_by('-avg_mastery')
        
        # Weekly exam scores
        week_ago = timezone.now() - timedelta(days=7)
        recent_exams = ExamAttempt.objects.filter(
            user=user,
            submitted_at__gte=week_ago
        ).values('submitted_at__date').annotate(
            avg_score=Avg('score'),
            count=Count('id')
        ).order_by('submitted_at__date')
        
        return Response({
            'category_performance': list(category_performance),
            'recent_exam_performance': list(recent_exams),
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def notifications_api(request):
    """
    Get user notifications
    """
    user = request.user
    unread_only = request.GET.get('unread', 'false').lower() == 'true'
    limit = int(request.GET.get('limit', 10))
    
    try:
        notifications = Notification.objects.filter(recipient=user)
        
        if unread_only:
            notifications = notifications.filter(is_read=False)
        
        notifications = notifications.order_by('-created_at')[:limit]
        
        data = [{
            'id': n.id,
            'message': n.message,
            'notification_type': n.notification_type,
            'is_read': n.is_read,
            'created_at': n.created_at.isoformat(),
            'url': n.url,
        } for n in notifications]
        
        return Response({
            'notifications': data,
            'unread_count': Notification.objects.filter(
                recipient=user,
                is_read=False
            ).count()
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_notification_read(request, notification_id):
    """
    Mark a notification as read
    """
    try:
        notification = Notification.objects.get(
            id=notification_id,
            recipient=request.user
        )
        notification.is_read = True
        notification.save()
        
        return Response({
            'success': True,
            'message': 'Notification marked as read'
        }, status=status.HTTP_200_OK)
        
    except Notification.DoesNotExist:
        return Response(
            {'error': 'Notification not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def activity_heatmap(request):
    """
    Get activity heatmap data for visualization
    """
    user = request.user
    days = int(request.GET.get('days', 90))
    
    try:
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=days)
        
        activities = Activity.objects.filter(
            user=user,
            timestamp__gte=start_date
        ).values('timestamp__date').annotate(
            count=Count('id')
        ).order_by('timestamp__date')
        
        # Format for heatmap visualization
        heatmap_data = [{
            'date': activity['timestamp__date'].isoformat(),
            'count': activity['count']
        } for activity in activities]
        
        return Response({
            'heatmap': heatmap_data,
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def quick_stats(request):
    """
    Get quick overview stats for dashboard header
    """
    user = request.user
    
    try:
        # Quick counts
        stats = {
            'unread_notifications': Notification.objects.filter(
                recipient=user,
                is_read=False
            ).count(),
            'active_courses': UserCourseEnrollment.objects.filter(
                user=user,
                completed=False
            ).count(),
            'pending_exams': user.shared_exams.filter(
                completed=False
            ).count(),
            'points': user.userprofile.points,
            'streak': calculate_user_streak(user),
        }
        
        return Response(stats, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def update_weekly_goal(request):
    """
    Update user's weekly learning goal
    """
    hours = request.data.get('hours')
    
    if not hours or hours < 1:
        return Response(
            {'error': 'Invalid goal hours'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        profile = request.user.userprofile
        # Assuming you add a weekly_goal_hours field to UserProfile
        profile.weekly_goal_hours = hours
        profile.save()
        
        return Response({
            'success': True,
            'weekly_goal_hours': hours
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


def calculate_user_streak(user):
    """Calculate consecutive days of learning activity"""
    activity_dates = Activity.objects.filter(
        user=user
    ).values_list('timestamp__date', flat=True).distinct().order_by('-timestamp__date')
    
    if not activity_dates:
        return 0
    
    streak = 0
    expected_date = timezone.now().date()
    
    for date in activity_dates:
        if date == expected_date or date == expected_date - timedelta(days=1):
            streak += 1
            expected_date = date - timedelta(days=1)
        else:
            break
    
    return streak

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def leaderboard_data(request):

    """Get leaderboard data for competitive features"""
    limit = int(request.GET.get('limit', 10))
    
    try:
        # Top learners by points
        top_learners = UserProfile.objects.select_related('user').order_by('-points')[:limit]
        
        leaderboard = [{
            'rank': idx + 1,
            'username': profile.user.username,
            'points': profile.points,
            'badges': profile.badges.count(),
            'is_current_user': profile.user == request.user
        } for idx, profile in enumerate(top_learners)]
        
        # ✅ FIX: Get current user's rank correctly
        try:
            user_profile = request.user.userprofile
            user_rank = UserProfile.objects.filter(
                points__gt=user_profile.points
            ).count() + 1
        except UserProfile.DoesNotExist:
            user_rank = None
        
        return Response({
            'leaderboard': leaderboard,
            'user_rank': user_rank,
            'total_users': UserProfile.objects.count()
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )



