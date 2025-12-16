# user_profiles/middleware.py
"""
Security Middleware for User Profiles
======================================
Comprehensive security headers and protections
"""

import logging
import json
from django.utils.deprecation import MiddlewareMixin
from django.core.cache import cache
from django.http import JsonResponse
from django.conf import settings
from django.utils import timezone
from datetime import timedelta

logger = logging.getLogger(__name__)


class SecurityHeadersMiddleware(MiddlewareMixin):
    """
    Add comprehensive security headers to all responses
    """
    
    def process_response(self, request, response):
        # Prevent clickjacking
        response['X-Frame-Options'] = 'DENY'
        
        # Prevent MIME sniffing
        response['X-Content-Type-Options'] = 'nosniff'
        
        # Enable XSS protection (legacy, but still good to have)
        response['X-XSS-Protection'] = '1; mode=block'
        
        # Strict Transport Security (HTTPS only)
        if request.is_secure():
            response['Strict-Transport-Security'] = \
                'max-age=31536000; includeSubDomains; preload'
        
        # Content Security Policy
        csp_directives = [
            "default-src 'self'",
            "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdnjs.cloudflare.com",
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
            "font-src 'self' https://fonts.gstatic.com",
            "img-src 'self' data: https:",
            "connect-src 'self' https://api.anthropic.com",
            "frame-ancestors 'none'",
            "base-uri 'self'",
            "form-action 'self'",
        ]
        response['Content-Security-Policy'] = '; '.join(csp_directives)
        
        # Referrer Policy
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        # Permissions Policy (formerly Feature-Policy)
        permissions = [
            'geolocation=()',
            'microphone=()',
            'camera=()',
            'payment=()',
            'usb=()',
            'magnetometer=()',
            'gyroscope=()',
            'accelerometer=()',
        ]
        response['Permissions-Policy'] = ', '.join(permissions)
        
        # Clear-Site-Data header for logout
        if request.path.endswith('/logout/'):
            response['Clear-Site-Data'] = '"cache", "cookies", "storage"'
        
        return response


class RateLimitMiddleware(MiddlewareMixin):
    """
    Rate limiting middleware for API endpoints
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
        super().__init__(get_response)
    
    def get_client_ip(self, request):
        """Extract client IP address"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR', '')
        return ip
    
    def is_rate_limited(self, request):
        """Check if request should be rate limited"""
        
        # Skip rate limiting for superusers
        if request.user.is_authenticated and request.user.is_superuser:
            return False
        
        # Define rate limits for different endpoints
        rate_limits = {
            '/api/v1/users/login/': {'calls': 5, 'period': 60},  # 5 per minute
            '/api/v1/users/register/': {'calls': 3, 'period': 3600},  # 3 per hour
            '/api/v1/users/password-reset/': {'calls': 3, 'period': 3600},
            '/api/v1/users/': {'calls': 100, 'period': 60},  # General API: 100/min
        }
        
        # Check if path matches any rate-limited endpoint
        path = request.path
        limit_config = None
        
        for endpoint, config in rate_limits.items():
            if path.startswith(endpoint):
                limit_config = config
                break
        
        if not limit_config:
            return False  # No rate limit for this endpoint
        
        # Create cache key based on IP and endpoint
        ip = self.get_client_ip(request)
        cache_key = f'rate_limit:{ip}:{path}'
        
        # Get current count
        current = cache.get(cache_key, {'count': 0, 'reset_at': timezone.now()})
        
        # Reset if period expired
        if timezone.now() > current['reset_at']:
            current = {
                'count': 0,
                'reset_at': timezone.now() + timedelta(seconds=limit_config['period'])
            }
        
        # Increment count
        current['count'] += 1
        
        # Save to cache
        cache.set(cache_key, current, limit_config['period'])
        
        # Check if limit exceeded
        if current['count'] > limit_config['calls']:
            return True
        
        return False
    
    def process_request(self, request):
        """Check rate limits before processing request"""
        
        if self.is_rate_limited(request):
            logger.warning(
                f'Rate limit exceeded for {self.get_client_ip(request)} '
                f'on {request.path}'
            )
            
            return JsonResponse({
                'success': False,
                'error': 'Rate limit exceeded. Please try again later.',
                'retry_after': 60
            }, status=429)
        
        return None


class LoginAttemptTrackingMiddleware(MiddlewareMixin):
    """
    Track and block suspicious login attempts
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
        super().__init__(get_response)
    
    def get_client_ip(self, request):
        """Extract client IP address"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR', '')
        return ip
    
    def is_login_endpoint(self, path):
        """Check if this is a login endpoint"""
        login_paths = [
            '/api/v1/users/login/',
            '/accounts/login/',
            '/admin/login/',
        ]
        return any(path.startswith(p) for p in login_paths)
    
    def process_request(self, request):
        """Check if IP is blocked before processing login"""
        
        if not self.is_login_endpoint(request.path):
            return None
        
        if request.method != 'POST':
            return None
        
        ip = self.get_client_ip(request)
        
        # Check if IP is blocked
        block_key = f'login_block:{ip}'
        if cache.get(block_key):
            logger.warning(f'Blocked login attempt from {ip}')
            
            return JsonResponse({
                'success': False,
                'error': 'Too many failed login attempts. Account temporarily locked.',
                'retry_after': 900  # 15 minutes
            }, status=429)
        
        return None
    
    def process_response(self, request, response):
        """Track failed login attempts"""
        
        if not self.is_login_endpoint(request.path):
            return response
        
        if request.method != 'POST':
            return response
        
        ip = self.get_client_ip(request)
        
        # Check if login failed (status 401 or 403)
        if response.status_code in [401, 403]:
            # Increment failed attempts
            failed_key = f'login_failed:{ip}'
            failed_count = cache.get(failed_key, 0) + 1
            cache.set(failed_key, failed_count, 3600)  # Track for 1 hour
            
            logger.warning(
                f'Failed login attempt #{failed_count} from {ip}'
            )
            
            # Block after 10 failed attempts
            if failed_count >= 10:
                block_key = f'login_block:{ip}'
                cache.set(block_key, True, 900)  # Block for 15 minutes
                
                logger.critical(
                    f'IP {ip} blocked due to {failed_count} failed login attempts'
                )
        
        # Clear failed attempts on successful login
        elif response.status_code == 200:
            failed_key = f'login_failed:{ip}'
            cache.delete(failed_key)
        
        return response


class AuditLoggingMiddleware(MiddlewareMixin):
    """
    Log sensitive operations for audit trail
    """
    
    SENSITIVE_PATHS = [
        '/api/v1/users/register/',
        '/api/v1/users/login/',
        '/api/v1/users/logout/',
        '/api/v1/users/delete-account/',
        '/api/v1/users/change-password/',
        '/api/v1/users/change-email/',
        '/api/v1/users/2fa/',
        '/api/v1/users/privacy/',
    ]
    
    def get_client_ip(self, request):
        """Extract client IP address"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR', '')
        return ip
    
    def is_sensitive_operation(self, path):
        """Check if this is a sensitive operation"""
        return any(path.startswith(p) for p in self.SENSITIVE_PATHS)
    
    def process_request(self, request):
        """Log sensitive operations"""
        
        if not self.is_sensitive_operation(request.path):
            return None
        
        # Don't log GET requests
        if request.method == 'GET':
            return None
        
        log_data = {
            'timestamp': timezone.now().isoformat(),
            'method': request.method,
            'path': request.path,
            'ip_address': self.get_client_ip(request),
            'user_agent': request.META.get('HTTP_USER_AGENT', ''),
            'user': request.user.username if request.user.is_authenticated else 'anonymous',
            'user_id': request.user.id if request.user.is_authenticated else None,
        }
        
        # Log to audit trail
        logger.info(
            f'AUDIT: {json.dumps(log_data)}',
            extra={'audit': True}
        )
        
        return None


class SessionSecurityMiddleware(MiddlewareMixin):
    """
    Enhance session security
    """
    
    def process_request(self, request):
        """Validate session security"""
        
        if not request.user.is_authenticated:
            return None
        
        # Get client IP
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            current_ip = x_forwarded_for.split(',')[0].strip()
        else:
            current_ip = request.META.get('REMOTE_ADDR', '')
        
        # Check if IP changed (session hijacking detection)
        session_ip_key = f'session_ip:{request.session.session_key}'
        stored_ip = cache.get(session_ip_key)
        
        if stored_ip and stored_ip != current_ip:
            logger.warning(
                f'Session IP mismatch for user {request.user.username}: '
                f'stored={stored_ip}, current={current_ip}'
            )
            
            # Optional: Force logout on IP change
            if getattr(settings, 'ENFORCE_SESSION_IP', False):
                from django.contrib.auth import logout
                logout(request)
                
                return JsonResponse({
                    'success': False,
                    'error': 'Session security violation detected. Please log in again.'
                }, status=401)
        
        # Store current IP
        cache.set(session_ip_key, current_ip, 3600)
        
        # Update session activity
        request.session['last_activity'] = timezone.now().isoformat()
        
        return None


class CorrelationIdMiddleware(MiddlewareMixin):
    """
    Add correlation ID to requests for tracing
    """
    
    def process_request(self, request):
        """Add correlation ID to request"""
        import uuid
        
        # Get or generate correlation ID
        correlation_id = request.META.get('HTTP_X_CORRELATION_ID')
        if not correlation_id:
            correlation_id = str(uuid.uuid4())
        
        request.correlation_id = correlation_id
        
        return None
    
    def process_response(self, request, response):
        """Add correlation ID to response headers"""
        
        if hasattr(request, 'correlation_id'):
            response['X-Correlation-ID'] = request.correlation_id
        
        return response


class RequestTimingMiddleware(MiddlewareMixin):
    """
    Track request timing for performance monitoring
    """
    
    def process_request(self, request):
        """Record request start time"""
        request._start_time = timezone.now()
        return None
    
    def process_response(self, request, response):
        """Calculate and log request duration"""
        
        if hasattr(request, '_start_time'):
            duration = (timezone.now() - request._start_time).total_seconds()
            
            # Add to response headers
            response['X-Response-Time'] = f'{duration:.3f}s'
            
            # Log slow requests
            if duration > 1.0:  # Slower than 1 second
                logger.warning(
                    f'Slow request: {request.method} {request.path} '
                    f'took {duration:.3f}s'
                )
        
        return response


# Middleware order matters! Add to settings.py in this order:
"""
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'user_profiles.middleware.SecurityHeadersMiddleware',
    'user_profiles.middleware.CorrelationIdMiddleware',
    'user_profiles.middleware.RequestTimingMiddleware',
    
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'user_profiles.middleware.SessionSecurityMiddleware',
    
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    
    'user_profiles.middleware.RateLimitMiddleware',
    'user_profiles.middleware.LoginAttemptTrackingMiddleware',
    'user_profiles.middleware.AuditLoggingMiddleware',
]
"""
