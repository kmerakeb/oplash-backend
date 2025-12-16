#quiz_app/learning/permissions/enrollement_permissions.py
"""
Enrollment Permissions
======================
"""

from rest_framework import permissions
from ..models import UserCourseEnrollment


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
