# user_profiles/metrics.py
"""
Prometheus Metrics for User Profiles
=====================================
Application metrics for monitoring and alerting
"""

from prometheus_client import Counter, Histogram, Gauge, Summary
from functools import wraps
import time
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


# ==================== AUTHENTICATION METRICS ====================

# Counter for registrations
user_registrations_total = Counter(
    'user_registrations_total',
    'Total number of user registrations',
    ['status', 'role']  # labels: success/failure, user role
)

# Counter for login attempts
login_attempts_total = Counter(
    'login_attempts_total',
    'Total number of login attempts',
    ['status', 'method']  # labels: success/failure/blocked, username/email
)

# Counter for failed login attempts per IP
failed_login_attempts = Counter(
    'failed_login_attempts_total',
    'Failed login attempts by IP address',
    ['ip_address']
)

# Counter for 2FA usage
two_fa_verifications = Counter(
    'two_fa_verifications_total',
    'Two-factor authentication verifications',
    ['method', 'status']  # labels: totp/sms/email, success/failure
)

# Counter for password changes
password_changes_total = Counter(
    'password_changes_total',
    'Total password changes',
    ['trigger']  # labels: user_initiated/forced_reset
)


# ==================== API METRICS ====================

# Histogram for API request duration
api_request_duration_seconds = Histogram(
    'api_request_duration_seconds',
    'API request duration in seconds',
    ['endpoint', 'method', 'status'],
    buckets=(0.01, 0.05, 0.1, 0.5, 1.0, 2.5, 5.0, 10.0)
)

# Counter for API requests
api_requests_total = Counter(
    'api_requests_total',
    'Total API requests',
    ['endpoint', 'method', 'status']
)

# Counter for API errors
api_errors_total = Counter(
    'api_errors_total',
    'Total API errors',
    ['endpoint', 'error_type']
)

# Gauge for active API sessions
active_api_sessions = Gauge(
    'active_api_sessions',
    'Number of currently active API sessions'
)


# ==================== USER ACTIVITY METRICS ====================

# Gauge for active users
active_users_total = Gauge(
    'active_users_total',
    'Number of currently active users',
    ['time_window']  # labels: 1h, 24h, 7d
)

# Counter for user activities
user_activities_total = Counter(
    'user_activities_total',
    'Total user activities',
    ['activity_type']
)

# Counter for badge awards
badges_awarded_total = Counter(
    'badges_awarded_total',
    'Total badges awarded',
    ['badge_type']
)

# Histogram for user session duration
session_duration_seconds = Histogram(
    'session_duration_seconds',
    'User session duration in seconds',
    buckets=(60, 300, 900, 1800, 3600, 7200, 14400, 28800)
)


# ==================== SECURITY METRICS ====================

# Counter for security events
security_events_total = Counter(
    'security_events_total',
    'Total security events',
    ['event_type', 'severity']  # event_type: suspicious_login, account_locked, etc.
)

# Counter for blocked IPs
blocked_ips_total = Counter(
    'blocked_ips_total',
    'Total number of blocked IP addresses',
    ['reason']  # labels: rate_limit, suspicious_activity
)

# Gauge for currently blocked IPs
currently_blocked_ips = Gauge(
    'currently_blocked_ips',
    'Number of currently blocked IP addresses'
)


# ==================== CELERY TASK METRICS ====================

# Counter for Celery tasks
celery_tasks_total = Counter(
    'celery_tasks_total',
    'Total Celery tasks executed',
    ['task_name', 'status']  # status: success/failure/retry
)

# Histogram for Celery task duration
celery_task_duration_seconds = Histogram(
    'celery_task_duration_seconds',
    'Celery task execution duration',
    ['task_name'],
    buckets=(0.1, 0.5, 1.0, 5.0, 10.0, 30.0, 60.0, 300.0)
)

# Counter for email sending
emails_sent_total = Counter(
    'emails_sent_total',
    'Total emails sent',
    ['email_type', 'status']  # email_type: verification, welcome, etc.
)


# ==================== DATABASE METRICS ====================

# Histogram for database query duration
db_query_duration_seconds = Histogram(
    'db_query_duration_seconds',
    'Database query duration in seconds',
    ['query_type'],
    buckets=(0.001, 0.01, 0.05, 0.1, 0.5, 1.0, 5.0)
)

# Counter for database queries
db_queries_total = Counter(
    'db_queries_total',
    'Total database queries',
    ['query_type']
)


# ==================== BUSINESS METRICS ====================

# Gauge for total users
total_users = Gauge(
    'total_users',
    'Total number of registered users'
)

# Gauge for verified users
verified_users = Gauge(
    'verified_users',
    'Number of verified users'
)

# Gauge for premium users (if applicable)
premium_users = Gauge(
    'premium_users',
    'Number of premium users'
)

# Summary for user points distribution
user_points_distribution = Summary(
    'user_points_distribution',
    'Distribution of user points'
)


# ==================== DECORATORS ====================

def track_api_call(func):
    """
    Decorator to track API call metrics
    
    Usage:
        @track_api_call
        def my_api_view(self, request):
            ...
    """
    @wraps(func)
    def wrapper(self, request, *args, **kwargs):
        start_time = time.time()
        endpoint = func.__name__
        method = request.method
        
        try:
            response = func(self, request, *args, **kwargs)
            status_code = response.status_code
            
            # Track successful request
            api_requests_total.labels(
                endpoint=endpoint,
                method=method,
                status=status_code
            ).inc()
            
            return response
            
        except Exception as e:
            # Track error
            api_errors_total.labels(
                endpoint=endpoint,
                error_type=type(e).__name__
            ).inc()
            
            logger.error(f"API error in {endpoint}: {e}", exc_info=True)
            raise
            
        finally:
            # Track duration
            duration = time.time() - start_time
            api_request_duration_seconds.labels(
                endpoint=endpoint,
                method=method,
                status=status_code if 'response' in locals() else 500
            ).observe(duration)
    
    return wrapper


def track_celery_task(func):
    """
    Decorator to track Celery task metrics
    
    Usage:
        @shared_task
        @track_celery_task
        def my_task():
            ...
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        task_name = func.__name__
        start_time = time.time()
        
        try:
            result = func(*args, **kwargs)
            
            # Track success
            celery_tasks_total.labels(
                task_name=task_name,
                status='success'
            ).inc()
            
            return result
            
        except Exception as e:
            # Track failure
            celery_tasks_total.labels(
                task_name=task_name,
                status='failure'
            ).inc()
            
            logger.error(f"Task {task_name} failed: {e}", exc_info=True)
            raise
            
        finally:
            # Track duration
            duration = time.time() - start_time
            celery_task_duration_seconds.labels(
                task_name=task_name
            ).observe(duration)
    
    return wrapper


def track_db_query(query_type='select'):
    """
    Decorator to track database query metrics
    
    Usage:
        @track_db_query('select')
        def get_user_by_id(user_id):
            ...
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                duration = time.time() - start_time
                
                db_query_duration_seconds.labels(
                    query_type=query_type
                ).observe(duration)
                
                db_queries_total.labels(
                    query_type=query_type
                ).inc()
        
        return wrapper
    return decorator


# ==================== METRIC COLLECTION FUNCTIONS ====================

def update_active_users_metrics():
    """Update active users gauge metrics"""
    from django.contrib.auth import get_user_model
    from datetime import timedelta
    
    User = get_user_model()
    now = timezone.now()
    
    # Active in last hour
    active_1h = User.objects.filter(
        last_login__gte=now - timedelta(hours=1)
    ).count()
    active_users_total.labels(time_window='1h').set(active_1h)
    
    # Active in last 24 hours
    active_24h = User.objects.filter(
        last_login__gte=now - timedelta(hours=24)
    ).count()
    active_users_total.labels(time_window='24h').set(active_24h)
    
    # Active in last 7 days
    active_7d = User.objects.filter(
        last_login__gte=now - timedelta(days=7)
    ).count()
    active_users_total.labels(time_window='7d').set(active_7d)


def update_user_count_metrics():
    """Update user count metrics"""
    from django.contrib.auth import get_user_model
    from user_profiles.models import UserProfile
    
    User = get_user_model()
    
    # Total users
    total = User.objects.count()
    total_users.set(total)
    
    # Verified users
    verified = UserProfile.objects.filter(email_verified=True).count()
    verified_users.set(verified)


def update_blocked_ips_metric():
    """Update currently blocked IPs metric"""
    from django.core.cache import cache
    
    # Get all blocked IP keys from cache
    pattern = 'login_block:*'
    # Note: This is Redis-specific, adjust for your cache backend
    try:
        keys = cache.keys(pattern)
        currently_blocked_ips.set(len(keys))
    except:
        pass


def collect_all_metrics():
    """Collect all metrics - run periodically"""
    try:
        update_active_users_metrics()
        update_user_count_metrics()
        update_blocked_ips_metric()
        
        logger.info("Metrics collected successfully")
    except Exception as e:
        logger.error(f"Error collecting metrics: {e}", exc_info=True)


# ==================== USAGE EXAMPLES ====================

"""
# In api_views.py

from .metrics import (
    track_api_call,
    user_registrations_total,
    login_attempts_total,
    security_events_total
)

class RegisterAPIView(views.APIView):
    @track_api_call
    def post(self, request):
        # ... registration logic ...
        
        if user_created:
            user_registrations_total.labels(
                status='success',
                role=user.role
            ).inc()
        else:
            user_registrations_total.labels(
                status='failure',
                role='unknown'
            ).inc()


class LoginAPIView(views.APIView):
    @track_api_call
    def post(self, request):
        # ... login logic ...
        
        if authenticated:
            login_attempts_total.labels(
                status='success',
                method='email' if '@' in username else 'username'
            ).inc()
        else:
            login_attempts_total.labels(
                status='failure',
                method='email' if '@' in username else 'username'
            ).inc()
            
            # Track suspicious activity
            if failed_count >= 5:
                security_events_total.labels(
                    event_type='suspicious_login',
                    severity='warning'
                ).inc()


# In tasks.py

from .metrics import track_celery_task, emails_sent_total

@shared_task
@track_celery_task
def send_verification_email(user_id, token):
    try:
        # ... send email ...
        
        emails_sent_total.labels(
            email_type='verification',
            status='success'
        ).inc()
        
    except Exception as e:
        emails_sent_total.labels(
            email_type='verification',
            status='failure'
        ).inc()
        raise
"""