#quiz_app/learning/services.py

from django.db import transaction
from django.utils import timezone
from .exceptions import EnrollmentError
from .service.notification_service import NotificationService
from .constants import XP_REWARDS

from django.utils import timezone
from django.core.files.base import ContentFile
from .models import Certificate
import hashlib

from django.db.models import Count, Avg
from .models import Course, UserCourseEnrollment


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


class CertificateService:
    """Service for managing certificates."""
    
    @staticmethod
    def generate_certificate(user, course):
        """Generate a certificate for course completion."""
        # Check if already exists
        if Certificate.objects.filter(user=user, course=course).exists():
            return Certificate.objects.get(user=user, course=course)
        
        # Generate unique certificate number
        cert_number = CertificateService._generate_certificate_number(
            user, course
        )
        
        # Create certificate
        certificate = Certificate.objects.create(
            user=user,
            course=course,
            certificate_number=cert_number,
            issued_date=timezone.now(),
            status='issued'
        )
        
        # Generate PDF (implement actual PDF generation)
        # pdf_content = CertificateService._generate_pdf(certificate)
        # certificate.pdf_file.save(
        #     f'certificate_{cert_number}.pdf',
        #     ContentFile(pdf_content)
        # )
        
        return certificate
    
    @staticmethod
    def _generate_certificate_number(user, course):
        """Generate unique certificate number."""
        data = f"{user.id}-{course.id}-{timezone.now().timestamp()}"
        return hashlib.sha256(data.encode()).hexdigest()[:16].upper()
    
    @staticmethod
    def verify_certificate(certificate_number):
        """Verify certificate authenticity."""
        try:
            certificate = Certificate.objects.get(
                certificate_number=certificate_number,
                status='issued'
            )
            return True, certificate
        except Certificate.DoesNotExist:
            return False, None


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


class GamificationService:
    """Service for managing gamification."""
    
    @staticmethod
    def award_xp(user, action, related_object=None):
        """Award XP to user for action."""
        xp_amount = XP_REWARDS.get(action, 0)
        
        if xp_amount > 0:
            # Create XP transaction
            # XPTransaction.objects.create(
            #     user=user,
            #     amount=xp_amount,
            #     action=action,
            #     related_object=related_object
            # )
            
            # Update user total XP
            # user.profile.total_xp += xp_amount
            # user.profile.save()
            pass
    
    @staticmethod
    def check_achievements(user):
        """Check and award achievements."""
        # Implement achievement checking logic
        pass


class NotificationService:
    """Service for managing notifications."""
    
    @staticmethod
    def notify_course_created(course):
        """Notify relevant users about new course."""
        # Implement notification logic
        pass
    
    @staticmethod
    def notify_enrollment_created(enrollment):
        """Notify user about successful enrollment."""
        # Implement notification logic
        pass
    
    @staticmethod
    def notify_unenrollment(enrollment):
        """Notify user about unenrollment."""
        # Implement notification logic
        pass
    
    @staticmethod
    def notify_lesson_completion(progress):
        """Notify user about lesson completion."""
        # Implement notification logic
        pass
    
    @staticmethod
    def notify_certificate_issued(certificate):
        """Notify user about certificate issuance."""
        # Implement notification logic
        pass

from django.db.models import Count, Avg
from .models import UserLessonProgress, UserCourseEnrollment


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

class RecommendationService:
    """Service for course recommendations."""
    
    @staticmethod
    def get_recommended_courses(user, limit=10):
        """Get personalized course recommendations."""
        # Implement recommendation algorithm
        # - Based on user's completed courses
        # - Based on user's interests
        # - Based on popular courses in user's category
        # - Collaborative filtering
        pass
    
    @staticmethod
    def get_similar_courses(course, limit=5):
        """Get courses similar to given course."""
        # Implement similarity algorithm
        pass
