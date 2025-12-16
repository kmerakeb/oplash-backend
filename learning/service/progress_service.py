#quiz_app/learning/services/progress_service.py
"""
Progress Service
================
Business logic for tracking learning progress.
"""

from django.db.models import Count, Avg
from ..models import UserLessonProgress, UserCourseEnrollment


class ProgressService:
    """Service for managing learning progress."""
    
    @staticmethod
    def calculate_course_progress(user, course):
        """Calculate user's progress in a course."""
        total_lessons = course.lessons.filter(is_active=True).count()
        if total_lessons == 0:
            return 0
        
        completed_lessons = UserLessonProgress.objects.filter(
            user=user,
            lesson__course=course,
            is_completed=True
        ).count()
        
        return (completed_lessons / total_lessons) * 100
    
    @staticmethod
    def check_course_completion(user, course):
        """Check if user has completed all lessons."""
        progress = ProgressService.calculate_course_progress(user, course)
        
        if progress >= 100:
            enrollment = UserCourseEnrollment.objects.get(
                user=user,
                course=course
            )
            enrollment.status = 'completed'
            enrollment.progress = 100
            enrollment.completed_at = timezone.now()
            enrollment.save()
            
            return True
        return False
    
    @staticmethod
    def get_user_statistics(user):
        """Get comprehensive user statistics."""
        enrollments = UserCourseEnrollment.objects.filter(user=user)
        
        return {
            'total_courses': enrollments.count(),
            'completed_courses': enrollments.filter(status='completed').count(),
            'in_progress': enrollments.filter(status='active').count(),
            'average_progress': enrollments.aggregate(
                avg=Avg('progress')
            )['avg'] or 0,
        }
