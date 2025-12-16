#quiz_app/learning/permissions/course_permissions.py
"""
Course Permissions
==================
Permission classes for course-related operations.
"""

from rest_framework import permissions
from django.contrib.auth.models import AnonymousUser


class CanViewCourse(permissions.BasePermission):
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
