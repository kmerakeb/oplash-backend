#quiz_app/learning/permissions.py
"""
Content Permissions
===================
"""

from rest_framework import permissions
from django.contrib.auth.models import AnonymousUser

from quiz_core.models import Topic
from .models import (
    UserCourseEnrollment, Course, Lesson, LearningItem,
    LearningProgress, Certificate, LearningPath,
    UserLearningPathProgress
)

# ==================== BASE PERMISSIONS ====================

class IsAuthenticatedOrReadOnly(permissions.BasePermission):
    """
    Allow read access to anyone, write access to authenticated users only.
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user and request.user.is_authenticated


class IsOwnerOrReadOnly(permissions.BasePermission):
    """
    Object-level permission to only allow owners to edit.
    """
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Check if object has a 'user' field
        if hasattr(obj, 'user'):
            return obj.user == request.user
        
        # Check if object has a 'created_by' field
        if hasattr(obj, 'created_by'):
            return obj.created_by == request.user
        
        return False


class IsStaffOrReadOnly(permissions.BasePermission):
    """
    Allow read access to anyone, write access to staff only.
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user and request.user.is_staff


# ==================== CONTENT PERMISSIONS ====================

class CanAccessContent(permissions.BasePermission):
    """
    Permission to access learning content.
    Checks if content is published or user has special access.
    """
    
    def has_permission(self, request, view):
        # Staff can access everything
        if request.user and request.user.is_staff:
            return True
        
        # For list views, allow access (filtering happens in queryset)
        return True
    
    def has_object_permission(self, request, view, obj):
        # Staff can access everything
        if request.user and request.user.is_staff:
            return True
        
        # Check if content is published
        if hasattr(obj, 'is_published'):
            if not obj.is_published:
                return False
        
        # Check if content is active
        if hasattr(obj, 'is_active'):
            if not obj.is_active:
                return False
        
        return True


class CanEditContent(permissions.BasePermission):
    """
    Permission to edit learning content.
    Only staff and content creators can edit.
    """
    
    def has_permission(self, request, view):
        return request.user and (
            request.user.is_staff or 
            request.user.has_perm('learning.change_learningitem')
        )
    
    def has_object_permission(self, request, view, obj):
        # Staff can edit everything
        if request.user.is_staff:
            return True
        
        # Creator can edit their own content
        if hasattr(obj, 'created_by'):
            return obj.created_by == request.user
        
        return False


class CanPublishContent(permissions.BasePermission):
    """
    Permission to publish content.
    Only staff and users with publish permission.
    """
    
    def has_permission(self, request, view):
        return request.user and (
            request.user.is_staff or
            request.user.has_perm('learning.publish_content')
        )


class CanModerateContent(permissions.BasePermission):
    """
    Permission to moderate content (approve, reject, etc).
    """
    
    def has_permission(self, request, view):
        return request.user and (
            request.user.is_staff or
            request.user.has_perm('learning.moderate_content')
        )


# ==================== COURSE PERMISSIONS ====================

class CanViewCourse(permissions.BasePermission):
    """
    Permission to view a course.
    Public published courses or enrolled users.
    """
    
    def has_object_permission(self, request, view, obj):
        # Staff can view everything
        if request.user and request.user.is_staff:
            return True
        
        # Published courses are viewable by anyone
        if obj.is_published and obj.is_active:
            return True
        
        # Instructor can view their own course
        if hasattr(obj, 'instructor') and obj.instructor == request.user:
            return True
        
        # Enrolled users can view
        if request.user and request.user.is_authenticated:
            return UserCourseEnrollment.objects.filter(
                user=request.user,
                course=obj,
                status='active'
            ).exists()
        
        return False


class CanEditCourse(permissions.BasePermission):
    """
    Permission to edit a course.
    Only course instructor and staff.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Staff can edit everything
        if request.user.is_staff:
            return True
        
        # Instructor can edit their own course
        if hasattr(obj, 'instructor'):
            return obj.instructor == request.user
        
        return False


class CanDeleteCourse(permissions.BasePermission):
    """
    Permission to delete a course.
    Only staff can delete courses.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_staff
    
    def has_object_permission(self, request, view, obj):
        return request.user and request.user.is_staff


class IsInstructor(permissions.BasePermission):
    """
    Check if user is the course instructor.
    """
    
    def has_object_permission(self, request, view, obj):
        if hasattr(obj, 'instructor'):
            return obj.instructor == request.user
        
        # If it's a lesson, check the course
        if hasattr(obj, 'course'):
            return obj.course.instructor == request.user
        
        return False


class IsInstructorOrCoInstructor(permissions.BasePermission):
    """
    Check if user is instructor or co-instructor.
    """
    
    def has_object_permission(self, request, view, obj):
        # Check if instructor
        if hasattr(obj, 'instructor') and obj.instructor == request.user:
            return True
        
        # Check if co-instructor
        if hasattr(obj, 'co_instructors'):
            return obj.co_instructors.filter(id=request.user.id).exists()
        
        return False


# ==================== ENROLLMENT PERMISSIONS ====================

class IsEnrolled(permissions.BasePermission):
    """
    Check if user is enrolled in the course.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Get the course from the object
        course = None
        
        if isinstance(obj, Course):
            course = obj
        elif hasattr(obj, 'course'):
            course = obj.course
        elif isinstance(obj, Lesson):
            course = obj.course
        elif isinstance(obj, LearningItem):
            # Check if enrolled in any course containing this item
            lesson_ids = obj.lesson_items.values_list('lesson_id', flat=True)
            course_ids = Lesson.objects.filter(
                id__in=lesson_ids
            ).values_list('course_id', flat=True)
            
            return UserCourseEnrollment.objects.filter(
                user=request.user,
                course_id__in=course_ids,
                status='active'
            ).exists()
        
        if course:
            return UserCourseEnrollment.objects.filter(
                user=request.user,
                course=course,
                status='active'
            ).exists()
        
        return False


class IsEnrolledInCourse(permissions.BasePermission):
    """
    Check if user is enrolled in a specific course.
    Used for lessons and course content.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Get course_id from view kwargs
        course_id = view.kwargs.get('course_id') or view.kwargs.get('pk')
        
        if not course_id:
            # Try to get from object
            if hasattr(obj, 'course'):
                course_id = obj.course.id
            elif isinstance(obj, Course):
                course_id = obj.id
        
        if course_id:
            return UserCourseEnrollment.objects.filter(
                user=request.user,
                course_id=course_id,
                status='active'
            ).exists()
        
        return False


class CanEnroll(permissions.BasePermission):
    """
    Check if user can enroll in a course.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Already enrolled?
        already_enrolled = UserCourseEnrollment.objects.filter(
            user=request.user,
            course=obj,
            status='active'
        ).exists()
        
        if already_enrolled:
            return False
        
        # Check prerequisites
        if hasattr(obj, 'prerequisites'):
            prerequisite_ids = obj.prerequisites.values_list('id', flat=True)
            
            if prerequisite_ids:
                completed_prereqs = UserCourseEnrollment.objects.filter(
                    user=request.user,
                    course_id__in=prerequisite_ids,
                    status='completed'
                ).count()
                
                if completed_prereqs < len(prerequisite_ids):
                    return False
        
        return True


class CanUnenroll(permissions.BasePermission):
    """
    Check if user can unenroll from a course.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        return UserCourseEnrollment.objects.filter(
            user=request.user,
            course=obj,
            status='active'
        ).exists()


class HasCompletedPrerequisites(permissions.BasePermission):
    """
    Check if user has completed all prerequisite courses.
    """
    
    def has_object_permission(self, request, view, obj):
        if not hasattr(obj, 'prerequisites'):
            return True
        
        prerequisite_ids = obj.prerequisites.values_list('id', flat=True)
        
        if not prerequisite_ids:
            return True
        
        completed_count = UserCourseEnrollment.objects.filter(
            user=request.user,
            course_id__in=prerequisite_ids,
            status='completed'
        ).count()
        
        return completed_count == len(prerequisite_ids)


# ==================== PROGRESS PERMISSIONS ====================


class CanAccessLearningItem(permissions.BasePermission):
    """
    Check if user can access a specific learning item.
    Based on topic unlock status.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Staff can access everything
        if request.user.is_staff:
            return True
        
        # Check if item is unlocked
        from .utils import is_learning_item_unlocked
        return is_learning_item_unlocked(request.user, obj)


class CanAccessTopic(permissions.BasePermission):
    """
    Check if user can access a specific topic.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Staff can access everything
        if request.user.is_staff:
            return True
        
        # Check if topic is unlocked
        from .utils import is_topic_unlocked
        return is_topic_unlocked(request.user, obj)


# ==================== CERTIFICATE PERMISSIONS ====================

class CanViewCertificate(permissions.BasePermission):
    """
    Users can view their own certificates.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Staff can view all certificates
        if request.user.is_staff:
            return True
        
        # Users can view their own
        return obj.user == request.user


class CanGenerateCertificate(permissions.BasePermission):
    """
    Check if user can generate a certificate for a course.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Check if course is completed
        if isinstance(obj, Course):
            enrollment = UserCourseEnrollment.objects.filter(
                user=request.user,
                course=obj,
                status='completed'
            ).first()
            
            return enrollment is not None
        
        return False


# ==================== LEARNING PATH PERMISSIONS ====================

class CanAccessLearningPath(permissions.BasePermission):
    """
    Check if user can access a learning path.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Staff can access everything
        if request.user.is_staff:
            return True
        
        # Check if path is active and published
        if hasattr(obj, 'is_active') and not obj.is_active:
            return False
        
        if hasattr(obj, 'is_published') and not obj.is_published:
            return False
        
        return True


class CanModifyLearningPathProgress(permissions.BasePermission):
    """
    Users can only modify their own learning path progress.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Staff can modify any progress
        if request.user.is_staff:
            return True
        
        # Users can only modify their own
        return obj.user == request.user


# ==================== COMPOSITE PERMISSIONS ====================

class CanAccessPremiumContent(permissions.BasePermission):
    """
    Check if user has access to premium content.
    Based on subscription or payment.
    """
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Staff always have access
        if request.user.is_staff:
            return True
        
        # Check if user has active subscription
        # TODO: Implement subscription check
        # if hasattr(request.user, 'subscription'):
        #     return request.user.subscription.is_active
        
        return False
    
    def has_object_permission(self, request, view, obj):
        # Free content is accessible to everyone
        if hasattr(obj, 'is_free') and obj.is_free:
            return True
        
        if hasattr(obj, 'price') and obj.price == 0:
            return True
        
        # Otherwise check permission
        return self.has_permission(request, view)


class IsInstructorOrAdmin(permissions.BasePermission):
    """
    Combined permission for instructors and admins.
    """
    
    def has_permission(self, request, view):
        return request.user and (
            request.user.is_staff or
            request.user.has_perm('learning.change_course')
        )
    
    def has_object_permission(self, request, view, obj):
        if request.user.is_staff:
            return True
        
        if hasattr(obj, 'instructor'):
            return obj.instructor == request.user
        
        if hasattr(obj, 'course') and hasattr(obj.course, 'instructor'):
            return obj.course.instructor == request.user
        
        return False


# ==================== PERMISSION HELPERS ====================

def has_course_permission(user, course, permission_type='view'):
    """
    Helper function to check course permissions.
    
    Args:
        user: User object
        course: Course object
        permission_type: 'view', 'edit', 'delete'
    
    Returns:
        bool: True if user has permission
    """
    if user.is_staff:
        return True
    
    if permission_type == 'view':
        if course.is_published and course.is_active:
            return True
        
        if course.instructor == user:
            return True
        
        return UserCourseEnrollment.objects.filter(
            user=user,
            course=course,
            status='active'
        ).exists()
    
    elif permission_type == 'edit':
        return course.instructor == user
    
    elif permission_type == 'delete':
        return False  # Only staff can delete
    
    return False


def has_enrollment_permission(user, course):
    """
    Helper to check if user can enroll in course.
    
    Returns:
        tuple: (can_enroll: bool, reason: str)
    """
    # Already enrolled?
    if UserCourseEnrollment.objects.filter(
        user=user,
        course=course,
        status='active'
    ).exists():
        return False, "Already enrolled"
    
    # Check prerequisites
    if course.prerequisites.exists():
        prerequisite_ids = course.prerequisites.values_list('id', flat=True)
        completed_count = UserCourseEnrollment.objects.filter(
            user=user,
            course_id__in=prerequisite_ids,
            status='completed'
        ).count()
        
        if completed_count < len(prerequisite_ids):
            return False, "Prerequisites not completed"
    
    # Check if course is available
    if not course.is_published or not course.is_active:
        return False, "Course not available"
    
    return True, "Can enroll"


def can_access_content(user, content_obj):
    """
    Universal helper to check content access.
    
    Args:
        user: User object
        content_obj: Any content object (Course, Lesson, Topic, etc.)
    
    Returns:
        bool: True if user can access
    """
    # Staff can access everything
    if user.is_staff:
        return True
    
    # Check if content is published and active
    if hasattr(content_obj, 'is_published') and not content_obj.is_published:
        return False
    
    if hasattr(content_obj, 'is_active') and not content_obj.is_active:
        return False
    
    # Check specific object types
    if isinstance(content_obj, Course):
        return has_course_permission(user, content_obj, 'view')
    
    elif isinstance(content_obj, Topic):
        from .utils import is_topic_unlocked
        return is_topic_unlocked(user, content_obj)
    
    elif isinstance(content_obj, LearningItem):
        from .utils import is_learning_item_unlocked
        return is_learning_item_unlocked(user, content_obj)
    
    return True


class CanAccessContent(permissions.BasePermission):
    """Check if user can access content."""
    
    def has_object_permission(self, request, view, obj):
        # Check enrollment or permission
        if hasattr(obj, 'course'):
            from ..models import UserCourseEnrollment
            return UserCourseEnrollment.objects.filter(
                user=request.user,
                course=obj.course,
                status='active'
            ).exists()
        return True


class CanEditContent(permissions.BasePermission):
    """Check if user can edit content."""
    
    def has_object_permission(self, request, view, obj):
        return request.user.is_staff


class CanModerateContent(permissions.BasePermission):
    """Check if user can moderate content."""
    
    def has_permission(self, request, view):
        return request.user.has_perm('learning.moderate_course')



# ==================== BASE PERMISSIONS ====================

class IsAuthenticatedOrReadOnly(permissions.BasePermission):
    """
    Allow read access to anyone, write access to authenticated users only.
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user and request.user.is_authenticated


class IsOwnerOrReadOnly(permissions.BasePermission):
    """
    Object-level permission to only allow owners to edit.
    """
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Check if object has a 'user' field
        if hasattr(obj, 'user'):
            return obj.user == request.user
        
        # Check if object has a 'created_by' field
        if hasattr(obj, 'created_by'):
            return obj.created_by == request.user
        
        return False


class IsStaffOrReadOnly(permissions.BasePermission):
    """
    Allow read access to anyone, write access to staff only.
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user and request.user.is_staff


# ==================== CONTENT PERMISSIONS ====================

class CanAccessContent(permissions.BasePermission):
    """
    Permission to access learning content.
    Checks if content is published or user has special access.
    """
    
    def has_permission(self, request, view):
        # Staff can access everything
        if request.user and request.user.is_staff:
            return True
        
        # For list views, allow access (filtering happens in queryset)
        return True
    
    def has_object_permission(self, request, view, obj):
        # Staff can access everything
        if request.user and request.user.is_staff:
            return True
        
        # Check if content is published
        if hasattr(obj, 'is_published'):
            if not obj.is_published:
                return False
        
        # Check if content is active
        if hasattr(obj, 'is_active'):
            if not obj.is_active:
                return False
        
        return True


class CanEditContent(permissions.BasePermission):
    """
    Permission to edit learning content.
    Only staff and content creators can edit.
    """
    
    def has_permission(self, request, view):
        return request.user and (
            request.user.is_staff or 
            request.user.has_perm('learning.change_learningitem')
        )
    
    def has_object_permission(self, request, view, obj):
        # Staff can edit everything
        if request.user.is_staff:
            return True
        
        # Creator can edit their own content
        if hasattr(obj, 'created_by'):
            return obj.created_by == request.user
        
        return False


class CanPublishContent(permissions.BasePermission):
    """
    Permission to publish content.
    Only staff and users with publish permission.
    """
    
    def has_permission(self, request, view):
        return request.user and (
            request.user.is_staff or
            request.user.has_perm('learning.publish_content')
        )


class CanModerateContent(permissions.BasePermission):
    """
    Permission to moderate content (approve, reject, etc).
    """
    
    def has_permission(self, request, view):
        return request.user and (
            request.user.is_staff or
            request.user.has_perm('learning.moderate_content')
        )


# ==================== COURSE PERMISSIONS ====================

class CanViewCourse(permissions.BasePermission):
    """
    Permission to view a course.
    Public published courses or enrolled users.
    """
    
    def has_object_permission(self, request, view, obj):
        # Staff can view everything
        if request.user and request.user.is_staff:
            return True
        
        # Published courses are viewable by anyone
        if obj.is_published and obj.is_active:
            return True
        
        # Instructor can view their own course
        if hasattr(obj, 'instructor') and obj.instructor == request.user:
            return True
        
        # Enrolled users can view
        if request.user and request.user.is_authenticated:
            return UserCourseEnrollment.objects.filter(
                user=request.user,
                course=obj,
                status='active'
            ).exists()
        
        return False


class CanEditCourse(permissions.BasePermission):
    """
    Permission to edit a course.
    Only course instructor and staff.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Staff can edit everything
        if request.user.is_staff:
            return True
        
        # Instructor can edit their own course
        if hasattr(obj, 'instructor'):
            return obj.instructor == request.user
        
        return False


class CanDeleteCourse(permissions.BasePermission):
    """
    Permission to delete a course.
    Only staff can delete courses.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_staff
    
    def has_object_permission(self, request, view, obj):
        return request.user and request.user.is_staff


class IsInstructor(permissions.BasePermission):
    """
    Check if user is the course instructor.
    """
    
    def has_object_permission(self, request, view, obj):
        if hasattr(obj, 'instructor'):
            return obj.instructor == request.user
        
        # If it's a lesson, check the course
        if hasattr(obj, 'course'):
            return obj.course.instructor == request.user
        
        return False


class IsInstructorOrCoInstructor(permissions.BasePermission):
    """
    Check if user is instructor or co-instructor.
    """
    
    def has_object_permission(self, request, view, obj):
        # Check if instructor
        if hasattr(obj, 'instructor') and obj.instructor == request.user:
            return True
        
        # Check if co-instructor
        if hasattr(obj, 'co_instructors'):
            return obj.co_instructors.filter(id=request.user.id).exists()
        
        return False


# ==================== ENROLLMENT PERMISSIONS ====================

class IsEnrolled(permissions.BasePermission):
    """
    Check if user is enrolled in the course.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Get the course from the object
        course = None
        
        if isinstance(obj, Course):
            course = obj
        elif hasattr(obj, 'course'):
            course = obj.course
        elif isinstance(obj, Lesson):
            course = obj.course
        elif isinstance(obj, LearningItem):
            # Check if enrolled in any course containing this item
            lesson_ids = obj.lesson_items.values_list('lesson_id', flat=True)
            course_ids = Lesson.objects.filter(
                id__in=lesson_ids
            ).values_list('course_id', flat=True)
            
            return UserCourseEnrollment.objects.filter(
                user=request.user,
                course_id__in=course_ids,
                status='active'
            ).exists()
        
        if course:
            return UserCourseEnrollment.objects.filter(
                user=request.user,
                course=course,
                status='active'
            ).exists()
        
        return False


class IsEnrolledInCourse(permissions.BasePermission):
    """
    Check if user is enrolled in a specific course.
    Used for lessons and course content.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Get course_id from view kwargs
        course_id = view.kwargs.get('course_id') or view.kwargs.get('pk')
        
        if not course_id:
            # Try to get from object
            if hasattr(obj, 'course'):
                course_id = obj.course.id
            elif isinstance(obj, Course):
                course_id = obj.id
        
        if course_id:
            return UserCourseEnrollment.objects.filter(
                user=request.user,
                course_id=course_id,
                status='active'
            ).exists()
        
        return False


class CanEnroll(permissions.BasePermission):
    """
    Check if user can enroll in a course.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Already enrolled?
        already_enrolled = UserCourseEnrollment.objects.filter(
            user=request.user,
            course=obj,
            status='active'
        ).exists()
        
        if already_enrolled:
            return False
        
        # Check prerequisites
        if hasattr(obj, 'prerequisites'):
            prerequisite_ids = obj.prerequisites.values_list('id', flat=True)
            
            if prerequisite_ids:
                completed_prereqs = UserCourseEnrollment.objects.filter(
                    user=request.user,
                    course_id__in=prerequisite_ids,
                    status='completed'
                ).count()
                
                if completed_prereqs < len(prerequisite_ids):
                    return False
        
        return True


class CanUnenroll(permissions.BasePermission):
    """
    Check if user can unenroll from a course.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        return UserCourseEnrollment.objects.filter(
            user=request.user,
            course=obj,
            status='active'
        ).exists()


class HasCompletedPrerequisites(permissions.BasePermission):
    """
    Check if user has completed all prerequisite courses.
    """
    
    def has_object_permission(self, request, view, obj):
        if not hasattr(obj, 'prerequisites'):
            return True
        
        prerequisite_ids = obj.prerequisites.values_list('id', flat=True)
        
        if not prerequisite_ids:
            return True
        
        completed_count = UserCourseEnrollment.objects.filter(
            user=request.user,
            course_id__in=prerequisite_ids,
            status='completed'
        ).count()
        
        return completed_count == len(prerequisite_ids)


# ==================== PROGRESS PERMISSIONS ====================

class CanModifyOwnProgress(permissions.BasePermission):
    """
    Users can only modify their own progress.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Staff can modify any progress
        if request.user.is_staff:
            return True
        
        # Users can only modify their own
        if hasattr(obj, 'user'):
            return obj.user == request.user
        
        return False



class CanAccessLearningItem(permissions.BasePermission):
    """
    Check if user can access a specific learning item.
    Based on topic unlock status.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Staff can access everything
        if request.user.is_staff:
            return True
        
        # Check if item is unlocked
        from .utils import is_learning_item_unlocked
        return is_learning_item_unlocked(request.user, obj)


class CanAccessTopic(permissions.BasePermission):
    """
    Check if user can access a specific topic.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Staff can access everything
        if request.user.is_staff:
            return True
        
        # Check if topic is unlocked
        from .utils import is_topic_unlocked
        return is_topic_unlocked(request.user, obj)


# ==================== CERTIFICATE PERMISSIONS ====================

class CanViewCertificate(permissions.BasePermission):
    """
    Users can view their own certificates.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Staff can view all certificates
        if request.user.is_staff:
            return True
        
        # Users can view their own
        return obj.user == request.user


class CanGenerateCertificate(permissions.BasePermission):
    """
    Check if user can generate a certificate for a course.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Check if course is completed
        if isinstance(obj, Course):
            enrollment = UserCourseEnrollment.objects.filter(
                user=request.user,
                course=obj,
                status='completed'
            ).first()
            
            return enrollment is not None
        
        return False


# ==================== LEARNING PATH PERMISSIONS ====================

class CanAccessLearningPath(permissions.BasePermission):
    """
    Check if user can access a learning path.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Staff can access everything
        if request.user.is_staff:
            return True
        
        # Check if path is active and published
        if hasattr(obj, 'is_active') and not obj.is_active:
            return False
        
        if hasattr(obj, 'is_published') and not obj.is_published:
            return False
        
        return True


class CanModifyLearningPathProgress(permissions.BasePermission):
    """
    Users can only modify their own learning path progress.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Staff can modify any progress
        if request.user.is_staff:
            return True
        
        # Users can only modify their own
        return obj.user == request.user


# ==================== COMPOSITE PERMISSIONS ====================

class CanAccessPremiumContent(permissions.BasePermission):
    """
    Check if user has access to premium content.
    Based on subscription or payment.
    """
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Staff always have access
        if request.user.is_staff:
            return True
        
        # Check if user has active subscription
        # TODO: Implement subscription check
        # if hasattr(request.user, 'subscription'):
        #     return request.user.subscription.is_active
        
        return False
    
    def has_object_permission(self, request, view, obj):
        # Free content is accessible to everyone
        if hasattr(obj, 'is_free') and obj.is_free:
            return True
        
        if hasattr(obj, 'price') and obj.price == 0:
            return True
        
        # Otherwise check permission
        return self.has_permission(request, view)


class IsInstructorOrAdmin(permissions.BasePermission):
    """
    Combined permission for instructors and admins.
    """
    
    def has_permission(self, request, view):
        return request.user and (
            request.user.is_staff or
            request.user.has_perm('learning.change_course')
        )
    
    def has_object_permission(self, request, view, obj):
        if request.user.is_staff:
            return True
        
        if hasattr(obj, 'instructor'):
            return obj.instructor == request.user
        
        if hasattr(obj, 'course') and hasattr(obj.course, 'instructor'):
            return obj.course.instructor == request.user
        
        return False


# ==================== PERMISSION HELPERS ====================

def has_course_permission(user, course, permission_type='view'):
    """
    Helper function to check course permissions.
    
    Args:
        user: User object
        course: Course object
        permission_type: 'view', 'edit', 'delete'
    
    Returns:
        bool: True if user has permission
    """
    if user.is_staff:
        return True
    
    if permission_type == 'view':
        if course.is_published and course.is_active:
            return True
        
        if course.instructor == user:
            return True
        
        return UserCourseEnrollment.objects.filter(
            user=user,
            course=course,
            status='active'
        ).exists()
    
    elif permission_type == 'edit':
        return course.instructor == user
    
    elif permission_type == 'delete':
        return False  # Only staff can delete
    
    return False


def has_enrollment_permission(user, course):
    """
    Helper to check if user can enroll in course.
    
    Returns:
        tuple: (can_enroll: bool, reason: str)
    """
    # Already enrolled?
    if UserCourseEnrollment.objects.filter(
        user=user,
        course=course,
        status='active'
    ).exists():
        return False, "Already enrolled"
    
    # Check prerequisites
    if course.prerequisites.exists():
        prerequisite_ids = course.prerequisites.values_list('id', flat=True)
        completed_count = UserCourseEnrollment.objects.filter(
            user=user,
            course_id__in=prerequisite_ids,
            status='completed'
        ).count()
        
        if completed_count < len(prerequisite_ids):
            return False, "Prerequisites not completed"
    
    # Check if course is available
    if not course.is_published or not course.is_active:
        return False, "Course not available"
    
    return True, "Can enroll"


def can_access_content(user, content_obj):
    """
    Universal helper to check content access.
    
    Args:
        user: User object
        content_obj: Any content object (Course, Lesson, Topic, etc.)
    
    Returns:
        bool: True if user can access
    """
    # Staff can access everything
    if user.is_staff:
        return True
    
    # Check if content is published and active
    if hasattr(content_obj, 'is_published') and not content_obj.is_published:
        return False
    
    if hasattr(content_obj, 'is_active') and not content_obj.is_active:
        return False
    
    # Check specific object types
    if isinstance(content_obj, Course):
        return has_course_permission(user, content_obj, 'view')
    
    elif isinstance(content_obj, Topic):
        from .utils import is_topic_unlocked
        return is_topic_unlocked(user, content_obj)
    
    elif isinstance(content_obj, LearningItem):
        from .utils import is_learning_item_unlocked
        return is_learning_item_unlocked(user, content_obj)
    
    return True
    """Permission to view a course."""
    
def has_object_permission(self, request, view, obj):
        # Public published courses can be viewed by anyone
        if obj.status == 'published' and obj.is_active:
            return True
        
        # Instructor and co-instructors can view their courses
        if request.user == obj.instructor:
            return True
        if request.user in obj.co_instructors.all():
            return True
        
        # Staff can view all courses
        if request.user.is_staff:
            return True
        
        return False


class CanEditCourse(permissions.BasePermission):
    """Permission to edit a course."""
    
    def has_object_permission(self, request, view, obj):
        # Only instructors can edit
        if request.user == obj.instructor:
            return True
        
        # Co-instructors with edit permissions
        if request.user in obj.co_instructors.all():
            # Check if co-instructor has edit permission
            # (implement based on your permission model)
            return True
        
        # Staff can edit all courses
        if request.user.is_staff:
            return True
        
        return False


class CanPublishCourse(permissions.BasePermission):
    """Permission to publish a course."""
    
    def has_permission(self, request, view):
        # Check if user has publish permission
        return request.user.has_perm('learning.publish_course')
    
    def has_object_permission(self, request, view, obj):
        # Instructor can publish
        if request.user == obj.instructor:
            return True
        
        # Staff with publish permission
        if request.user.is_staff and request.user.has_perm('learning.publish_course'):
            return True
        
        return False


class CanDeleteCourse(permissions.BasePermission):
    """Permission to delete a course."""
    
    def has_object_permission(self, request, view, obj):
        # Only staff or superuser can delete
        return request.user.is_staff or request.user.is_superuser


class IsInstructor(permissions.BasePermission):
    """Check if user is the course instructor."""
    
    def has_object_permission(self, request, view, obj):
        return request.user == obj.instructor


class IsCoInstructor(permissions.BasePermission):
    """Check if user is a co-instructor."""
    
    def has_object_permission(self, request, view, obj):
        return request.user in obj.co_instructors.all()


class IsInstructorOrCoInstructor(permissions.BasePermission):
    """Check if user is instructor or co-instructor."""
    
    def has_object_permission(self, request, view, obj):
        if request.user == obj.instructor:
            return True
        if request.user in obj.co_instructors.all():
            return True
        return False

"""
Enrollment Permissions
======================
"""




class IsEnrolled(permissions.BasePermission):
    """Check if user is enrolled in the course."""
    
    def has_object_permission(self, request, view, obj):
        return UserCourseEnrollment.objects.filter(
            user=request.user,
            course=obj,
            status='active'
        ).exists()


class CanEnroll(permissions.BasePermission):
    """Check if user can enroll in the course."""
    
    def has_object_permission(self, request, view, obj):
        can_enroll, _ = obj.can_user_enroll(request.user)
        return can_enroll


class CanUnenroll(permissions.BasePermission):
    """Check if user can unenroll from the course."""
    
    def has_object_permission(self, request, view, obj):
        return UserCourseEnrollment.objects.filter(
            user=request.user,
            course=obj,
            status='active'
        ).exists()

