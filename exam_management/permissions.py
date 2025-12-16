# exam_management/permissions.py
"""
Exam Management Permissions
===========================
Custom permission classes for exam management.
"""

from rest_framework import permissions


class IsExamOwnerOrReadOnly(permissions.BasePermission):
    """
    Permission to allow exam owners to edit, others to read.
    """

    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed for published exams
        if request.method in permissions.SAFE_METHODS:
            return obj.is_published or obj.owner == request.user

        # Write permissions only for owner
        return obj.owner == request.user


class IsAttemptOwner(permissions.BasePermission):
    """
    Permission to ensure users can only access their own attempts.
    """

    def has_object_permission(self, request, view, obj):
        return obj.user == request.user


class CanShareExam(permissions.BasePermission):
    """
    Permission for sharing exams.
    """

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        # Users can view shared exams they're involved in
        if request.method in permissions.SAFE_METHODS:
            return obj.shared_by == request.user or obj.shared_with == request.user
        
        # Only the sharer can edit
        return obj.shared_by == request.user


class CanManageQuestions(permissions.BasePermission):
    """
    Permission for managing exam questions.
    """

    def has_object_permission(self, request, view, obj):
        # Check if user owns the exam
        return obj.exam.owner == request.user