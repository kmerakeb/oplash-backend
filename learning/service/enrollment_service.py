
#quiz_app/learning/services/enrollement_serivce.py

"""
Enrollment Service
==================
Business logic for course enrollments.
"""

from django.db import transaction
from django.utils import timezone
from ..models import UserCourseEnrollment
from ..exceptions import EnrollmentError
from .notification_service import NotificationService


class EnrollmentService:
    """Service for managing course enrollments."""
    
    @staticmethod
    @transaction.atomic
    def enroll_user(user, course):
        """
        Enroll a user in a course.
        
        Args:
            user: User object
            course: Course object
            
        Returns:
            UserCourseEnrollment object
            
        Raises:
            EnrollmentError: If enrollment fails
        """
        # Check if can enroll
        can_enroll, message = course.can_user_enroll(user)
        if not can_enroll:
            raise EnrollmentError(message)
        
        # Create enrollment
        enrollment = UserCourseEnrollment.objects.create(
            user=user,
            course=course,
            status='active',
            enrolled_at=timezone.now()
        )
        
        # Send notification
        NotificationService.notify_enrollment_created(enrollment)
        
        return enrollment
    
    @staticmethod
    @transaction.atomic
    def unenroll_user(user, course):
        """Unenroll a user from a course."""
        enrollment = UserCourseEnrollment.objects.get(
            user=user,
            course=course
        )
        enrollment.status = 'dropped'
        enrollment.save()
        
        # Send notification
        NotificationService.notify_unenrollment(enrollment)
        
        return enrollment
    
    @staticmethod
    def get_user_enrollments(user, status=None):
        """Get all enrollments for a user."""
        enrollments = UserCourseEnrollment.objects.filter(user=user)
        if status:
            enrollments = enrollments.filter(status=status)
        return enrollments.select_related('course')
    
    @staticmethod
    def get_course_enrollments(course, status=None):
        """Get all enrollments for a course."""
        enrollments = UserCourseEnrollment.objects.filter(course=course)
        if status:
            enrollments = enrollments.filter(status=status)
        return enrollments.select_related('user')
