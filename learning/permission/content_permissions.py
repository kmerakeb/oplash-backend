#quiz_app/learning/permissions/content_permissions.py
"""
Content Permissions
===================
"""

from rest_framework import permissions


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
