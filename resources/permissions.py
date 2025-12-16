# resources/permissions.py
"""
Resources Permissions
====================
Custom permission classes for resources management.
"""

from rest_framework import permissions


class IsAuthorOrReadOnly(permissions.BasePermission):
    """
    Permission to allow article authors to edit, others to read.
    """

    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed for published articles
        if request.method in permissions.SAFE_METHODS:
            return obj.is_published or obj.author == request.user

        # Write permissions only for author
        return obj.author == request.user


class IsTrainingCreatorOrReadOnly(permissions.BasePermission):
    """
    Permission to allow training creators to edit, others to read.
    """

    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed for published trainings
        if request.method in permissions.SAFE_METHODS:
            return obj.status == 'published' or obj.created_by == request.user

        # Write permissions only for creator
        return obj.created_by == request.user


class CanShareResource(permissions.BasePermission):
    """
    Permission for sharing resources.
    """

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        # Users can view shared resources they're involved in
        if request.method in permissions.SAFE_METHODS:
            return obj.shared_by == request.user or obj.shared_with == request.user
        
        # Only the sharer can edit
        return obj.shared_by == request.user