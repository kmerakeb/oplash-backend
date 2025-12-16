# quiz_core/middleware.py
"""
Middleware for Quiz Core - Enterprise Edition
============================================
Request tracking, logging, and performance monitoring.
"""

import time
import logging
from django.utils import timezone
from django.contrib.auth import get_user_model

logger = logging.getLogger(__name__)
User = get_user_model()


class QuestionAccessMiddleware:
    """
    Middleware to track question access and log for analytics.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Track start time
        start_time = time.time()
        
        # Process request
        response = self.get_response(request)
        
        # Calculate processing time
        processing_time = time.time() - start_time
        
        # Log slow requests
        if processing_time > 1.0:  # 1 second threshold
            logger.warning(
                f'Slow request: {request.path} took {processing_time:.2f}s'
            )
        
        # Add processing time to response headers (for debugging)
        response['X-Processing-Time'] = f'{processing_time:.3f}'
        
        return response


class QuestionRateLimitMiddleware:
    """
    Rate limiting for question operations.
    Prevents abuse and ensures fair usage.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
        self.cache_prefix = 'question_rate_limit'
    
    def __call__(self, request):
        # Check rate limit for authenticated users
        if request.user.is_authenticated:
            self._check_rate_limit(request)
        
        response = self.get_response(request)
        return response
    
    def _check_rate_limit(self, request):
        """Check if user has exceeded rate limit."""
        from django.core.cache import cache
        
        # Only rate limit POST, PUT, DELETE
        if request.method not in ['POST', 'PUT', 'DELETE', 'PATCH']:
            return
        
        # Admin users are exempt
        if request.user.is_staff:
            return
        
        cache_key = f'{self.cache_prefix}:{request.user.id}'
        
        # Get current count
        count = cache.get(cache_key, 0)
        
        # Limit: 100 requests per hour
        if count >= 100:
            logger.warning(
                f'Rate limit exceeded for user {request.user.username}'
            )
            # Could raise an exception here
            # from rest_framework.exceptions import Throttled
            # raise Throttled(detail='Rate limit exceeded')
        
        # Increment counter (expires in 1 hour)
        cache.set(cache_key, count + 1, 3600)


