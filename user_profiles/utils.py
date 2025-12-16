# user_profiles/utils.py
"""
Utility Functions for User Profiles
====================================
Contains utility functions for email verification, badge awarding, and activity logging.
"""
from django.core.signing import TimestampSigner, SignatureExpired, BadSignature
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils import timezone
from django.db.models import Q
from .models import Badge, UserProfile, Activity
from datetime import timedelta
import secrets
import json

try:
    import user_agents
    USER_AGENTS_AVAILABLE = True
except ImportError:
    USER_AGENTS_AVAILABLE = False

# ==================== EMAIL TOKEN UTILITIES ====================

def generate_email_token(email):
    """
    Generate a signed token for email verification.
    
    Args:
        email (str): Email address to sign
        
    Returns:
        str: Signed token
    """
    signer = TimestampSigner()
    return signer.sign(email)


def verify_email_token(token, max_age=86400):
    """
    Verify email token with expiry check.
    
    Args:
        token (str): Signed token to verify
        max_age (int): Maximum age in seconds (default: 24 hours)
        
    Returns:
        str or None: Email if valid, None if invalid/expired
    """
    signer = TimestampSigner()
    try:
        email = signer.unsign(token, max_age=max_age)
        return email
    except (SignatureExpired, BadSignature):
        return None


def send_verification_email(user, request):
    """
    Send email verification link to user.
    
    Args:
        user: User instance
        request: HttpRequest object for building absolute URI
        
    Returns:
        bool: True if sent successfully, False otherwise
    """
    try:
        token = generate_email_token(user.email)
        activation_link = request.build_absolute_uri(
            f'/accounts/activate/{token}/'
        )
        
        context = {
            'user': user,
            'activation_link': activation_link,
        }
        
        subject = 'Verify your email address'
        text_content = render_to_string(
            'user_profiles/emails/verification_email.txt',
            context
        )
        html_content = render_to_string(
            'user_profiles/emails/verification_email.html',
            context
        )
        
        send_mail(
            subject=subject,
            message=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=html_content,
            fail_silently=False
        )
        return True
    except Exception as e:
        # Log the error in production
        print(f"Error sending verification email: {e}")
        return False


# ==================== ACTIVITY LOGGING ====================

def log_activity(user, description, category=None, activity_type="profile"):
    """
    Log user activity to the Activity model.
    
    Args:
        user: User instance
        description (str): Description of the activity
        category: Category instance (optional)
        activity_type (str): Type of activity (default: "profile")
        
    Returns:
        Activity: Created activity instance
    """
    activity = Activity.objects.create(
        user=user,
        description=description,
        category=category,
        activity_type=activity_type
    )
    return activity


def get_recent_activities(user, limit=10):
    """
    Get recent activities for a user.
    
    Args:
        user: User instance
        limit (int): Maximum number of activities to return
        
    Returns:
        QuerySet: Recent activities
    """
    return Activity.objects.filter(user=user).order_by('-timestamp')[:limit]


def get_user_activity_stats(user, days=30):
    """
    Get activity statistics for a user.
    
    Args:
        user: User instance
        days (int): Number of days to look back
        
    Returns:
        dict: Activity statistics
    """
    from datetime import timedelta
    
    since_date = timezone.now() - timedelta(days=days)
    activities = Activity.objects.filter(
        user=user,
        timestamp__gte=since_date
    )
    
    stats = {
        'total_activities': activities.count(),
        'by_type': {},
    }
    
    # Count by type
    for activity_type in Activity.ActivityType.values:
        count = activities.filter(activity_type=activity_type).count()
        if count > 0:
            stats['by_type'][activity_type] = count
    
    return stats


# ==================== BADGE UTILITIES ====================

def check_and_award_badges(user):
    """
    Check if user qualifies for any badges and award them.
    
    Args:
        user: User instance
        
    Returns:
        list: List of newly awarded Badge instances
    """
    from exam_management.models import ExamAttempt
    from learning.models import LearningProgress
    
    try:
        profile = user.userprofile
    except UserProfile.DoesNotExist:
        return []
    
    newly_awarded = []
    
    # Get all active badges that user doesn't have yet
    existing_badge_ids = profile.badges.values_list('id', flat=True)
    badges = Badge.objects.filter(
        is_active=True
    ).exclude(
        id__in=existing_badge_ids
    ).prefetch_related('specific_topics')
    
    for badge in badges:
        qualifies = False
        
        # Check exam badges
        if badge.badge_type == Badge.BadgeType.EXAM:
            qualifies = check_exam_badge_qualification(user, badge)
        
        # Check topic badges
        elif badge.badge_type == Badge.BadgeType.TOPIC:
            qualifies = check_topic_badge_qualification(user, badge)
        
        # Award badge if qualified
        if qualifies:
            profile.badges.add(badge)
            newly_awarded.append(badge)
            
            # Log activity
            log_activity(
                user=user,
                description=f"Earned badge: {badge.name}",
                activity_type=Activity.ActivityType.BADGE
            )
    
    return newly_awarded


def check_exam_badge_qualification(user, badge):
    """
    Check if user qualifies for an exam-based badge.
    
    Args:
        user: User instance
        badge: Badge instance
        
    Returns:
        bool: True if qualified, False otherwise
    """
    from exam_management.models import ExamAttempt
    
    # Check for specific exam
    if badge.specific_exam and badge.min_score_percent:
        attempts = ExamAttempt.objects.filter(
            user=user,
            exam=badge.specific_exam,
            score__gte=badge.min_score_percent
        )
        return attempts.exists()
    
    # Check for minimum number of exams with minimum score
    if badge.min_score_percent and badge.min_exams_required:
        high_score_count = ExamAttempt.objects.filter(
            user=user,
            score__gte=badge.min_score_percent
        ).values('exam').distinct().count()
        return high_score_count >= badge.min_exams_required
    
    return False


def check_topic_badge_qualification(user, badge):
    """
    Check if user qualifies for a topic-based badge.
    
    Args:
        user: User instance
        badge: Badge instance
        
    Returns:
        bool: True if qualified, False otherwise
    """
    from learning.models import LearningProgress
    
    # Check for specific topics (all must be completed)
    if badge.specific_topics.exists():
        required_topics = badge.specific_topics.all()
        completed_topics = LearningProgress.objects.filter(
            user=user,
            topic__in=required_topics,
            completed=True
        ).count()
        return completed_topics == required_topics.count()
    
    # Check for single specific topic
    if badge.specific_topic:
        return LearningProgress.objects.filter(
            user=user,
            topic=badge.specific_topic,
            completed=True
        ).exists()
    
    # Check for minimum topics completed
    if badge.min_topics_completed:
        completed_count = LearningProgress.objects.filter(
            user=user,
            completed=True
        ).count()
        return completed_count >= badge.min_topics_completed
    
    return False


def award_points_to_user(user, points, reason=""):
    """
    Award points to a user.
    
    Args:
        user: User instance
        points (int): Number of points to award
        reason (str): Reason for awarding points
        
    Returns:
        int: New total points
    """
    try:
        profile = user.userprofile
        profile.points += points
        profile.save(update_fields=['points'])
        
        # Log activity
        if reason:
            log_activity(
                user=user,
                description=f"Earned {points} points: {reason}",
                activity_type=Activity.ActivityType.ACHIEVEMENT
            )
        
        return profile.points
    except UserProfile.DoesNotExist:
        return 0


# ==================== PROFILE UTILITIES ====================

def calculate_profile_strength(profile):
    """
    Calculate profile completion percentage.
    
    Args:
        profile: UserProfile instance
        
    Returns:
        tuple: (percentage: int, suggestions: list)
    """
    checks = {
        'Profile Picture': bool(profile.profile_image),
        'Bio': bool(profile.bio),
        'Date of Birth': bool(profile.date_of_birth),
        'Country': bool(profile.country),
        'Email Verified': profile.email_verified,
    }
    
    completed = sum(1 for value in checks.values() if value)
    total = len(checks)
    percentage = int((completed / total) * 100)
    
    suggestions = [key for key, value in checks.items() if not value]
    
    return percentage, suggestions


def get_user_rank(user):
    """
    Get user's rank based on points.
    
    Args:
        user: User instance
        
    Returns:
        int: User's rank (1 = highest)
    """
    try:
        profile = user.userprofile
        rank = UserProfile.objects.filter(
            points__gt=profile.points
        ).count() + 1
        return rank
    except UserProfile.DoesNotExist:
        return None


def get_top_users(limit=10):
    """
    Get top users by points.
    
    Args:
        limit (int): Number of users to return
        
    Returns:
        QuerySet: Top users
    """
    return UserProfile.objects.select_related('user').order_by('-points')[:limit]


# ==================== FOLLOW UTILITIES ====================

def get_suggested_users_to_follow(user, limit=5):
    """
    Get suggested users to follow based on common interests.
    
    Args:
        user: User instance
        limit (int): Number of suggestions to return
        
    Returns:
        QuerySet: Suggested users
    """
    from django.contrib.auth import get_user_model
    
    User = get_user_model()
    
    # Get users that current user is not following
    try:
        profile = user.userprofile
        following_ids = profile.get_following().values_list('id', flat=True)
    except UserProfile.DoesNotExist:
        following_ids = []
    
    # Exclude current user and users already following
    suggested = User.objects.exclude(
        Q(id=user.id) | Q(id__in=following_ids)
    ).select_related('userprofile').filter(
        userprofile__is_profile_public=True
    ).order_by('-userprofile__points')[:limit]
    
    return suggested


# ==================== EXPORT UTILITIES ====================

def export_user_data(user):
    """
    Export all user data for GDPR compliance.
    
    Args:
        user: User instance
        
    Returns:
        dict: Dictionary containing all user data
    """
    try:
        profile = user.userprofile
    except UserProfile.DoesNotExist:
        profile = None
    
    data = {
        'user': {
            'username': user.username,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'date_joined': user.date_joined.isoformat(),
            'last_login': user.last_login.isoformat() if user.last_login else None,
            'role': user.role,
        },
        'profile': {},
        'activities': [],
        'badges': []
    }
    
    if profile:
        data['profile'] = {
            'bio': profile.bio,
            'date_of_birth': profile.date_of_birth.isoformat() if profile.date_of_birth else None,
            'country': profile.country,
            'points': profile.points,
            'email_verified': profile.email_verified,
            'mentor_verified': profile.mentor_verified,
            'is_profile_public': profile.is_profile_public,
            'created_at': profile.created_at.isoformat(),
        }
        
        data['badges'] = [
            {
                'name': badge.name,
                'type': badge.badge_type,
                'earned_at': badge.created_at.isoformat()
            }
            for badge in profile.badges.all()
        ]
    
    data['activities'] = [
        {
            'type': activity.activity_type,
            'description': activity.description,
            'timestamp': activity.timestamp.isoformat(),
        }
        for activity in Activity.objects.filter(user=user).order_by('-timestamp')[:100]
    ]
    
    return data


# ==================== NOTIFICATION UTILITIES ====================

def should_send_notification(user, notification_type='email'):
    """
    Check if notification should be sent based on user preferences.
    
    Args:
        user: User instance
        notification_type (str): Type of notification
        
    Returns:
        bool: True if should send, False otherwise
    """
    # For now, return True as we don't have notification preferences in the model
    # This can be expanded when notification preferences are added
    return True


def send_badge_notification(user, badge):
    """
    Send notification when user earns a badge.
    
    Args:
        user: User instance
        badge: Badge instance
    """
    try:
        from notifications.utils import notify_user
        from quiz_app.quiz_core.enums import NotificationType
        
        notify_user(
            user=user,
            notification_type=NotificationType.BADGE_EARNED,
            title=f"New Badge Earned: {badge.name}",
            message=f"Congratulations! You've earned the {badge.name} badge.",
            badge=badge
        )
    except ImportError:
        # Notifications app not available
        pass

# user_profiles/utils_extended.py
"""
Extended Utility Functions
===========================
Utility functions for security, sessions, and advanced features.
"""



# ==================== SESSION MANAGEMENT ====================

def parse_user_agent(user_agent_string):
    """
    Parse user agent string to extract device info.
    
    Args:
        user_agent_string (str): User agent string
        
    Returns:
        dict: Device information
    """
    if not USER_AGENTS_AVAILABLE or not user_agent_string:
        return {
            'device_type': 'unknown',
            'browser': 'Unknown',
            'operating_system': 'Unknown',
        }
    
    ua = user_agents.parse(user_agent_string)
    
    return {
        'device_type': 'mobile' if ua.is_mobile else 'tablet' if ua.is_tablet else 'desktop',
        'browser': f"{ua.browser.family} {ua.browser.version_string}",
        'operating_system': f"{ua.os.family} {ua.os.version_string}",
    }


def create_user_session(user, request):
    """
    Create a user session record.
    
    Args:
        user: User instance
        request: HttpRequest object
        
    Returns:
        UserSession: Created session instance
    """
    from .models import UserSession
    
    # Get or create session key
    session_key = request.session.session_key
    if not session_key:
        request.session.create()
        session_key = request.session.session_key
    
    # Get IP address
    ip_address = get_client_ip(request)
    
    # Parse user agent
    user_agent_string = request.META.get('HTTP_USER_AGENT', '')
    ua_info = parse_user_agent(user_agent_string)
    
    # Mark all other sessions as not current
    UserSession.objects.filter(user=user, is_current=True).update(is_current=False)
    
    # Set expiration (default 2 weeks)
    expires_at = timezone.now() + timedelta(days=14)
    
    # Create or update session
    session, created = UserSession.objects.update_or_create(
        user=user,
        session_key=session_key,
        defaults={
            'ip_address': ip_address,
            'user_agent': user_agent_string,
            'device_type': ua_info['device_type'],
            'browser': ua_info['browser'],
            'operating_system': ua_info['operating_system'],
            'is_current': True,
            'expires_at': expires_at,
        }
    )
    
    return session


def get_client_ip(request):
    """
    Get client IP address from request.
    
    Args:
        request: HttpRequest object
        
    Returns:
        str: IP address
    """
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR', '')
    return ip


def cleanup_expired_sessions():
    """
    Clean up expired sessions.
    Should be called periodically (e.g., via celery task).
    """
    from .models import UserSession
    
    expired_sessions = UserSession.objects.filter(
        expires_at__lt=timezone.now()
    )
    count = expired_sessions.count()
    expired_sessions.delete()
    
    return count


# ==================== LOGIN ATTEMPT TRACKING ====================

def log_login_attempt(username, success, request, user=None, failure_reason=''):
    """
    Log a login attempt.
    
    Args:
        username (str): Username attempted
        success (bool): Whether login was successful
        request: HttpRequest object
        user: User instance (if successful)
        failure_reason (str): Reason for failure
        
    Returns:
        LoginAttempt: Created attempt instance
    """
    from .models import LoginAttempt
    
    ip_address = get_client_ip(request)
    user_agent = request.META.get('HTTP_USER_AGENT', '')
    
    # Determine status
    if success:
        status = LoginAttempt.Status.SUCCESS
    else:
        # Check if suspicious
        is_suspicious = check_suspicious_attempt(username, ip_address)
        status = LoginAttempt.Status.SUSPICIOUS if is_suspicious else LoginAttempt.Status.FAILED
    
    attempt = LoginAttempt.objects.create(
        user=user,
        username=username,
        status=status,
        ip_address=ip_address,
        user_agent=user_agent,
        failure_reason=failure_reason,
        is_suspicious=(status == LoginAttempt.Status.SUSPICIOUS),
    )
    
    return attempt


def check_suspicious_attempt(username, ip_address):
    """
    Check if login attempt is suspicious.
    
    Args:
        username (str): Username
        ip_address (str): IP address
        
    Returns:
        bool: True if suspicious
    """
    from .models import LoginAttempt
    
    # Check failed attempts in last hour from this IP
    recent_failures = LoginAttempt.objects.filter(
        ip_address=ip_address,
        status=LoginAttempt.Status.FAILED,
        timestamp__gte=timezone.now() - timedelta(hours=1)
    ).count()
    
    if recent_failures >= 5:
        return True
    
    # Check failed attempts for this username in last hour
    username_failures = LoginAttempt.objects.filter(
        username=username,
        status=LoginAttempt.Status.FAILED,
        timestamp__gte=timezone.now() - timedelta(hours=1)
    ).count()
    
    if username_failures >= 5:
        return True
    
    return False


def get_recent_login_attempts(user, limit=10):
    """
    Get recent login attempts for a user.
    
    Args:
        user: User instance
        limit (int): Maximum number of attempts
        
    Returns:
        QuerySet: Recent login attempts
    """
    from .models import LoginAttempt
    
    return LoginAttempt.objects.filter(
        user=user
    ).order_by('-timestamp')[:limit]


# ==================== TWO-FACTOR AUTHENTICATION ====================

def generate_2fa_secret():
    """
    Generate a secret key for TOTP.
    
    Returns:
        str: Base32-encoded secret key
    """
    import base64
    random_bytes = secrets.token_bytes(20)
    return base64.b32encode(random_bytes).decode('utf-8')


def verify_totp_code(secret, code):
    """
    Verify TOTP code.
    
    Args:
        secret (str): Base32-encoded secret
        code (str): 6-digit code from authenticator
        
    Returns:
        bool: True if valid
    """
    try:
        import pyotp
        totp = pyotp.TOTP(secret)
        return totp.verify(code, valid_window=1)
    except ImportError:
        # pyotp not installed
        return False


def get_totp_provisioning_uri(user, secret):
    """
    Get provisioning URI for QR code.
    
    Args:
        user: User instance
        secret (str): Base32-encoded secret
        
    Returns:
        str: Provisioning URI
    """
    try:
        import pyotp
        totp = pyotp.TOTP(secret)
        issuer = getattr(settings, 'SITE_NAME', 'Quiz App')
        return totp.provisioning_uri(
            name=user.email,
            issuer_name=issuer
        )
    except ImportError:
        return None


# ==================== USER LEVEL & ACHIEVEMENTS ====================

def award_xp(user, points, reason=''):
    """
    Award experience points to user.
    
    Args:
        user: User instance
        points (int): XP to award
        reason (str): Reason for awarding
        
    Returns:
        tuple: (new_level, level_up_occurred)
    """
    from .models import UserLevel
    from .utils import log_activity
    
    # Get or create user level
    level, created = UserLevel.objects.get_or_create(user=user)
    
    old_level = level.level
    new_level = level.add_xp(points)
    level_up = new_level > old_level
    
    # Log activity
    try:
        description = f"Earned {points} XP"
        if reason:
            description += f": {reason}"
        if level_up:
            description += f" and leveled up to {new_level}!"
        
        log_activity(
            user=user,
            description=description,
            activity_type='achievement'
        )
    except:
        pass
    
    return new_level, level_up


def update_user_streak(user):
    """
    Update user's login streak.
    
    Args:
        user: User instance
        
    Returns:
        int: Current streak
    """
    from .models import UserLevel
    
    level, created = UserLevel.objects.get_or_create(user=user)
    level.update_streak()
    
    return level.current_streak


def get_leaderboard(limit=100):
    """
    Get global leaderboard.
    
    Args:
        limit (int): Number of users to return
        
    Returns:
        QuerySet: Top users by level and XP
    """
    from .models import UserLevel
    
    return UserLevel.objects.select_related('user').order_by(
        '-level',
        '-experience_points'
    )[:limit]


# ==================== API TOKEN MANAGEMENT ====================

def generate_api_token(user, name, scopes=None, expires_in_days=None):
    """
    Generate a new API token for user.
    
    Args:
        user: User instance
        name (str): Token name
        scopes (list): Permission scopes
        expires_in_days (int): Days until expiration
        
    Returns:
        tuple: (token_instance, key)
    """
    from .models import APIToken
    
    token = APIToken.objects.create(
        user=user,
        name=name,
        key=APIToken.generate_key(),
        scopes=scopes or [],
    )
    
    if expires_in_days:
        token.expires_at = timezone.now() + timedelta(days=expires_in_days)
        token.save()
    
    # Return both instance and key (key won't be accessible later)
    return token, token.key


def validate_api_token(token_key):
    """
    Validate API token and return user.
    
    Args:
        token_key (str): API token key
        
    Returns:
        User or None: User if valid, None otherwise
    """
    from .models import APIToken
    
    try:
        token = APIToken.objects.select_related('user').get(key=token_key)
        
        if not token.is_valid():
            return None
        
        # Record usage
        token.record_usage()
        
        return token.user
    except APIToken.DoesNotExist:
        return None


# ==================== GDPR COMPLIANCE ====================

def export_user_data_extended(user):
    """
    Export comprehensive user data for GDPR compliance.
    
    Args:
        user: User instance
        
    Returns:
        dict: Complete user data
    """
    from .utils import export_user_data  # Base export
    from .models import (
        UserSession,
        LoginAttempt,
        UserPreference,
        UserLevel,
        APIToken,
        BlockedUser,
        ConsentRecord,
    )
    
    # Start with base data
    data = export_user_data(user)
    
    # Add extended data
    data['sessions'] = [
        {
            'device_type': session.device_type,
            'browser': session.browser,
            'os': session.operating_system,
            'ip_address': session.ip_address,
            'location': f"{session.city}, {session.country}" if session.city else session.country,
            'created_at': session.created_at.isoformat(),
            'last_activity': session.last_activity.isoformat(),
        }
        for session in UserSession.objects.filter(user=user)[:50]
    ]
    
    data['login_history'] = [
        {
            'status': attempt.status,
            'ip_address': attempt.ip_address,
            'timestamp': attempt.timestamp.isoformat(),
        }
        for attempt in LoginAttempt.objects.filter(user=user)[:100]
    ]
    
    # Preferences
    try:
        prefs = user.preferences
        data['preferences'] = {
            'theme': prefs.theme,
            'language': prefs.language,
            'timezone': prefs.timezone,
            'email_notifications': prefs.email_notifications,
            'push_notifications': prefs.push_notifications,
        }
    except:
        data['preferences'] = {}
    
    # Level & achievements
    try:
        level = user.level
        data['level'] = {
            'level': level.level,
            'tier': level.tier,
            'xp': level.experience_points,
            'current_streak': level.current_streak,
            'longest_streak': level.longest_streak,
        }
    except:
        data['level'] = {}
    
    # API tokens (metadata only, not keys)
    data['api_tokens'] = [
        {
            'name': token.name,
            'created_at': token.created_at.isoformat(),
            'last_used': token.last_used.isoformat() if token.last_used else None,
            'usage_count': token.usage_count,
        }
        for token in APIToken.objects.filter(user=user)
    ]
    
    # Blocked users
    data['blocked_users'] = [
        {
            'username': block.blocked.username,
            'blocked_at': block.blocked_at.isoformat(),
        }
        for block in BlockedUser.objects.filter(blocker=user)
    ]
    
    # Consents
    data['consents'] = [
        {
            'type': consent.consent_type,
            'accepted': consent.accepted,
            'version': consent.version,
            'timestamp': consent.timestamp.isoformat(),
        }
        for consent in ConsentRecord.objects.filter(user=user)
    ]
    
    return data


def create_data_export_file(user, data):
    """
    Create a JSON file with user data.
    
    Args:
        user: User instance
        data (dict): User data
        
    Returns:
        str: File path
    """
    import os
    from django.conf import settings
    
    # Create exports directory if not exists
    exports_dir = os.path.join(settings.MEDIA_ROOT, 'exports')
    os.makedirs(exports_dir, exist_ok=True)
    
    # Generate filename
    filename = f"user_data_{user.id}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.json"
    filepath = os.path.join(exports_dir, filename)
    
    # Write data
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=2)
    
    return filepath


def process_data_export_request(export_request):
    """
    Process a data export request.
    
    Args:
        export_request: DataExportRequest instance
    """
    from .models import DataExportRequest
    import os
    
    try:
        # Mark as processing
        export_request.status = DataExportRequest.Status.PROCESSING
        export_request.save()
        
        # Export data
        data = export_user_data_extended(export_request.user)
        
        # Create file
        filepath = create_data_export_file(export_request.user, data)
        
        # Update request
        export_request.status = DataExportRequest.Status.COMPLETED
        export_request.file_path = filepath
        export_request.file_size = os.path.getsize(filepath)
        export_request.completed_at = timezone.now()
        export_request.expires_at = timezone.now() + timedelta(days=7)
        export_request.save()
        
        # Send notification email
        # TODO: Implement email notification
        
    except Exception as e:
        export_request.status = DataExportRequest.Status.FAILED
        export_request.save()
        raise


# ==================== BLOCKING & REPORTING ====================

def block_user(blocker, blocked_username, reason=''):
    """
    Block a user.
    
    Args:
        blocker: User who is blocking
        blocked_username (str): Username to block
        reason (str): Reason for blocking
        
    Returns:
        BlockedUser or None: Created block or None if failed
    """
    from .models import BlockedUser
    from django.contrib.auth import get_user_model
    
    User = get_user_model()
    
    try:
        blocked = User.objects.get(username=blocked_username)
        
        # Can't block yourself
        if blocker == blocked:
            return None
        
        # Create block
        block, created = BlockedUser.objects.get_or_create(
            blocker=blocker,
            blocked=blocked,
            defaults={'reason': reason}
        )
        
        return block
    except User.DoesNotExist:
        return None


def unblock_user(blocker, blocked_username):
    """
    Unblock a user.
    
    Args:
        blocker: User who is unblocking
        blocked_username (str): Username to unblock
        
    Returns:
        bool: True if unblocked, False otherwise
    """
    from .models import BlockedUser
    from django.contrib.auth import get_user_model
    
    User = get_user_model()
    
    try:
        blocked = User.objects.get(username=blocked_username)
        BlockedUser.objects.filter(blocker=blocker, blocked=blocked).delete()
        return True
    except:
        return False


def is_user_blocked(blocker, blocked):
    """
    Check if a user is blocked.
    
    Args:
        blocker: User who might be blocking
        blocked: User who might be blocked
        
    Returns:
        bool: True if blocked
    """
    from .models import BlockedUser
    
    return BlockedUser.objects.filter(
        blocker=blocker,
        blocked=blocked
    ).exists()

# from django.core.signing import TimestampSigner, BadSignature, SignatureExpired
# from .models import Badge, UserProfile
# from exam_management.models import ExamAttempt

# signer = TimestampSigner()

# # user_profiles/utils.py - UTILITY FUNCTIONS
# from django.core.signing import TimestampSigner, SignatureExpired, BadSignature
# from django.conf import settings
# from datetime import timedelta
# import user_agents

# # ==================== EMAIL TOKEN UTILITIES ====================

# def generate_email_token(email):
#     """Generate a signed token for email verification"""
#     signer = TimestampSigner()
#     return signer.sign(email)


# def verify_email_token(token, max_age=86400):
#     """
#     Verify email token (default 24 hours expiry)
#     Returns email if valid, None if invalid/expired
#     """
#     signer = TimestampSigner()
#     try:
#         email = signer.unsign(token, max_age=max_age)
#         return email
#     except (SignatureExpired, BadSignature):
#         return None


# # ==================== ACTIVITY LOGGING ====================

# def log_activity(user, action, request, details=None):
#     """
#     Log user activity
#     """
#     from .models import ActivityLog
    
#     # Get IP address
#     x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
#     if x_forwarded_for:
#         ip_address = x_forwarded_for.split(',')[0]
#     else:
#         ip_address = request.META.get('REMOTE_ADDR', '')
    
#     # Get user agent
#     user_agent = request.META.get('HTTP_USER_AGENT', '')
    
#     # Get location (you can integrate with GeoIP2 later)
#     location = ''
    
#     # Create activity log
#     ActivityLog.objects.create(
#         user=user,
#         action=action,
#         details=details or {},
#         ip_address=ip_address,
#         user_agent=user_agent,
#         location=location
#     )


# # ==================== SESSION UTILITIES ====================

# def parse_user_agent(user_agent_string):
#     """Parse user agent string to extract device info"""
#     ua = user_agents.parse(user_agent_string)
    
#     return {
#         'device_type': 'mobile' if ua.is_mobile else 'tablet' if ua.is_tablet else 'desktop',
#         'browser': f"{ua.browser.family} {ua.browser.version_string}",
#         'operating_system': f"{ua.os.family} {ua.os.version_string}",
#     }


# def create_user_session(user, request):
#     """Create a user session record"""
#     from .models import UserSession
#     from django.utils import timezone
    
#     # Get session key
#     session_key = request.session.session_key
#     if not session_key:
#         request.session.create()
#         session_key = request.session.session_key
    
#     # Get IP address
#     x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
#     if x_forwarded_for:
#         ip_address = x_forwarded_for.split(',')[0]
#     else:
#         ip_address = request.META.get('REMOTE_ADDR', '')
    
#     # Get user agent info
#     user_agent_string = request.META.get('HTTP_USER_AGENT', '')
#     ua_info = parse_user_agent(user_agent_string)
    
#     # Mark all other sessions as not current
#     UserSession.objects.filter(user=user, is_current=True).update(is_current=False)
    
#     # Create new session
#     expires_at = timezone.now() + timedelta(days=14)  # 2 weeks
    
#     session, created = UserSession.objects.update_or_create(
#         user=user,
#         session_key=session_key,
#         defaults={
#             'ip_address': ip_address,
#             'user_agent': user_agent_string,
#             'device_type': ua_info['device_type'],
#             'browser': ua_info['browser'],
#             'operating_system': ua_info['operating_system'],
#             'is_current': True,
#             'expires_at': expires_at
#         }
#     )
    
#     return session


# # ==================== PROFILE UTILITIES ====================

# def calculate_profile_strength(profile):
#     """
#     Calculate profile strength/completion percentage
#     Returns: (percentage, suggestions)
#     """
#     checks = {
#         'Profile Picture': profile.profile_image,
#         'Bio': profile.bio,
#         'Date of Birth': profile.date_of_birth,
#         'Location': profile.country or profile.city,
#         'Job Title': profile.job_title,
#         'Company': profile.company,
#         'Learning Goals': profile.learning_goals,
#         'Interests': profile.interests,
#         'Social Links': any([profile.website, profile.linkedin_url, profile.github_url]),
#     }
    
#     completed = sum(1 for value in checks.values() if value)
#     total = len(checks)
#     percentage = int((completed / total) * 100)
    
#     suggestions = [key for key, value in checks.items() if not value]
    
#     return percentage, suggestions


# # ==================== SECURITY UTILITIES ====================

# def check_suspicious_login(user, request):
#     """
#     Check if login attempt is suspicious
#     Returns: (is_suspicious, reason)
#     """
#     from .models import LoginAttempt, UserSession
    
#     # Get IP address
#     x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
#     if x_forwarded_for:
#         ip_address = x_forwarded_for.split(',')[0]
#     else:
#         ip_address = request.META.get('REMOTE_ADDR', '')
    
#     # Check recent failed attempts
#     recent_failed = LoginAttempt.objects.filter(
#         username=user.username,
#         success=False,
#         timestamp__gte=timezone.now() - timedelta(hours=1)
#     ).count()
    
#     if recent_failed >= 5:
#         return True, "Multiple failed login attempts detected"
    
#     # Check if IP is new
#     previous_sessions = UserSession.objects.filter(user=user)
#     if previous_sessions.exists():
#         known_ips = previous_sessions.values_list('ip_address', flat=True).distinct()
#         if ip_address not in known_ips:
#             return True, "Login from new IP address"
    
#     return False, ""


# def send_security_alert(user, message, request):
#     """Send security alert email to user"""
#     from django.core.mail import send_mail
#     from django.template.loader import render_to_string
    
#     # Get IP address
#     x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
#     if x_forwarded_for:
#         ip_address = x_forwarded_for.split(',')[0]
#     else:
#         ip_address = request.META.get('REMOTE_ADDR', '')
    
#     context = {
#         'user': user,
#         'message': message,
#         'ip_address': ip_address,
#         'user_agent': request.META.get('HTTP_USER_AGENT', ''),
#     }
    
#     send_mail(
#         'Security Alert',
#         render_to_string('user_profiles/emails/security_alert.txt', context),
#         settings.DEFAULT_FROM_EMAIL,
#         [user.email],
#         html_message=render_to_string('user_profiles/emails/security_alert.html', context)
#     )


# # ==================== BADGE UTILITIES ====================

# def check_and_award_badges(user):
#     """
#     Check if user qualifies for any badges and award them
#     Returns list of newly awarded badges
#     """
#     from .models import Badge
#     from exam_management.models import ExamAttempt
#     from learning.models import LearningProgress
    
#     profile = user.userprofile
#     newly_awarded = []
    
#     # Check all active badges
#     badges = Badge.objects.filter(is_active=True).prefetch_related('users')
    
#     for badge in badges:
#         # Skip if user already has this badge
#         if profile.badges.filter(id=badge.id).exists():
#             continue
        
#         qualifies = False
        
#         # Check streak badges
#         if badge.badge_type == 'streak' and badge.min_streak_days:
#             if profile.streak_days >= badge.min_streak_days:
#                 qualifies = True
        
#         # Check exam badges
#         elif badge.badge_type == 'exam':
#             if badge.specific_exam:
#                 # Check if user passed specific exam
#                 attempts = ExamAttempt.objects.filter(
#                     user=user,
#                     exam=badge.specific_exam
#                 )
#                 if badge.min_score_percent:
#                     attempts = attempts.filter(
#                         score__gte=badge.min_score_percent
#                     )
#                 if attempts.exists():
#                     qualifies = True
        
#         # Check topic badges
#         elif badge.badge_type == 'topic':
#             if badge.specific_topics.exists():
#                 # Check if all required topics are completed
#                 required_topics = badge.specific_topics.all()
#                 completed_topics = LearningProgress.objects.filter(
#                     user=user,
#                     topic__in=required_topics,
#                     completed=True
#                 ).count()
#                 if completed_topics == required_topics.count():
#                     qualifies = True
        
#         # Award badge if qualified
#         if qualifies:
#             if badge.award_to_user(user):
#                 newly_awarded.append(badge)
    
#     return newly_awarded


# # ==================== EXPORT UTILITIES ====================

# def export_user_data(user):
#     """
#     Export all user data for GDPR compliance
#     Returns dictionary with all user data
#     """
#     from .models import ActivityLog, LoginAttempt, ConsentRecord
    
#     profile = user.userprofile
    
#     data = {
#         'user': {
#             'username': user.username,
#             'email': user.email,
#             'first_name': user.first_name,
#             'last_name': user.last_name,
#             'date_joined': user.date_joined.isoformat(),
#             'last_login': user.last_login.isoformat() if user.last_login else None,
#             'role': user.role,
#         },
#         'profile': {
#             'bio': profile.bio,
#             'date_of_birth': profile.date_of_birth.isoformat() if profile.date_of_birth else None,
#             'country': profile.country,
#             'city': profile.city,
#             'job_title': profile.job_title,
#             'company': profile.company,
#             'website': profile.website,
#             'learning_goals': profile.learning_goals,
#             'interests': profile.interests,
#             'points': profile.points,
#             'level': profile.level,
#             'badges': [badge.name for badge in profile.badges.all()],
#         },
#         'activity_logs': [
#             {
#                 'action': log.action,
#                 'timestamp': log.created_at.isoformat(),
#                 'ip_address': log.ip_address,
#             }
#             for log in ActivityLog.objects.filter(user=user)[:100]
#         ],
#         'consents': [
#             {
#                 'type': consent.consent_type,
#                 'accepted': consent.accepted,
#                 'timestamp': consent.timestamp.isoformat(),
#             }
#             for consent in ConsentRecord.objects.filter(user=user)
#         ]
#     }
    
#     return data


# # ==================== NOTIFICATION UTILITIES ====================

# def get_user_notification_preferences(user):
#     """Get user's notification preferences"""
#     profile = user.userprofile
    
#     return {
#         'email': profile.email_notifications,
#         'push': profile.push_notifications,
#         'sms': profile.sms_notifications,
#     }


# def should_send_notification(user, notification_type):
#     """Check if notification should be sent based on user preferences"""
#     prefs = get_user_notification_preferences(user)
    
#     # Map notification types to preference keys
#     type_mapping = {
#         'email': 'email',
#         'push': 'push',
#         'sms': 'sms',
#     }
    
#     pref_key = type_mapping.get(notification_type, 'email')
#     return prefs.get(pref_key, False)

# def award_badges(user):
#     profile = user.userprofile
#     earned_badges = profile.badges.all()
#     all_badges = Badge.objects.all()

#     for badge in all_badges:
#         if badge in earned_badges:
#             continue

#         if badge.min_score_percent and badge.min_exams_required and not badge.specific_exam:
#             high_score_count = ExamAttempt.objects.filter(
#                 user=user,
#                 score__gte=badge.min_score_percent
#             ).count()
#             if high_score_count >= badge.min_exams_required:
#                 profile.badges.add(badge)

#         elif badge.specific_exam and badge.min_score_percent:
#             passed = ExamAttempt.objects.filter(
#                 user=user,
#                 exam=badge.specific_exam,
#                 score__gte=badge.min_score_percent
#             ).exists()
#             if passed:
#                 profile.badges.add(badge)


# from .models import Activity
# def log_activity(user, description, category=None, activity_type="profile"):
#     Activity.objects.create(
#         user=user,
#         description=description,
#         category=category,  # must be a Category instance or None
#         activity_type=activity_type
#     )