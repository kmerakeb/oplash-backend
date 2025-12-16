#quiz_app/learning/services/analytics_serivce.py
"""
Analytics Service
=================
Business logic for analytics and reporting.
"""

from django.db.models import Count, Avg
from ..models import Course, UserCourseEnrollment


class AnalyticsService:
    """Service for analytics and reporting."""
    
    @staticmethod
    def get_course_analytics(course):
        """Get analytics for a course."""
        enrollments = UserCourseEnrollment.objects.filter(course=course)
        
        return {
            'total_enrollments': enrollments.count(),
            'active_students': enrollments.filter(status='active').count(),
            'completed_students': enrollments.filter(status='completed').count(),
            'average_progress': enrollments.aggregate(
                avg=Avg('progress')
            )['avg'] or 0,
            'completion_rate': (
                enrollments.filter(status='completed').count() / 
                enrollments.count() * 100 if enrollments.count() > 0 else 0
            ),
        }
    
    @staticmethod
    def track_course_created(course):
        """Track course creation event."""
        # Implement analytics tracking
        pass
