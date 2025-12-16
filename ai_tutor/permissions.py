# ai_tutor/permissions.py
"""
AI Tutor Permissions
====================
Custom permission classes for AI tutor endpoints.
"""

from rest_framework import permissions


class IsOwnerOrReadOnly(permissions.BasePermission):
    """
    Custom permission to only allow owners of an object to edit it.
    """

    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any request
        if request.method in permissions.SAFE_METHODS:
            return True

        # Write permissions are only allowed to the owner
        return obj.user == request.user


class IsSessionOwner(permissions.BasePermission):
    """
    Permission class to ensure user can only access their own sessions.
    """

    def has_permission(self, request, view):
        # Authenticated users can create sessions
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        # Check if the session belongs to the user
        if hasattr(obj, 'user'):
            return obj.user == request.user
        # For nested objects (messages, quizzes, etc.)
        if hasattr(obj, 'session'):
            return obj.session.user == request.user
        return False


class IsQuizOwner(permissions.BasePermission):
    """
    Permission class to ensure user can only access quizzes from their sessions.
    """

    def has_object_permission(self, request, view, obj):
        return obj.session.user == request.user


class CanManageNudges(permissions.BasePermission):
    """
    Permission class for managing nudge interactions.
    Users can only manage their own nudge interactions.
    """

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        return obj.user == request.user


class IsAdminOrOwner(permissions.BasePermission):
    """
    Permission class allowing admin access or owner access.
    """

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        # Admin can do anything
        if request.user.is_staff or request.user.is_superuser:
            return True
        
        # Owner can manage their own objects
        if hasattr(obj, 'user'):
            return obj.user == request.user
        if hasattr(obj, 'session'):
            return obj.session.user == request.user
        
        return False
