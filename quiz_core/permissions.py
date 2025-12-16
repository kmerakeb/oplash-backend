# quiz_core/permissions.py
"""
Permissions for Quiz Core - Enterprise Edition
==============================================
Comprehensive permission system for questions, reviews, and analytics.
"""

from rest_framework import permissions
from django.contrib.auth import get_user_model

User = get_user_model()


# ==================== BASE PERMISSIONS ====================

class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Admin users have full access.
    Other authenticated users have read-only access.
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return request.user and request.user.is_authenticated
        return request.user and request.user.is_staff


class IsOwnerOrAdmin(permissions.BasePermission):
    """
    Object-level permission to only allow owners or admins to edit.
    """
    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any authenticated user
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Write permissions only for owner or admin
        if hasattr(obj, 'created_by'):
            return obj.created_by == request.user or request.user.is_staff
        if hasattr(obj, 'author'):
            return obj.author == request.user or request.user.is_staff
        if hasattr(obj, 'user'):
            return obj.user == request.user or request.user.is_staff
        
        # Default to admin only
        return request.user.is_staff


# ==================== QUESTION PERMISSIONS ====================

class CanCreateQuestion(permissions.BasePermission):
    """Permission to create questions."""
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Check if user has permission to create questions
        # This could be based on roles, groups, or user attributes
        if request.user.is_staff:
            return True
        
        # Check for custom permission
        if hasattr(request.user, 'profile'):
            return request.user.profile.can_create_questions
        
        return False


class CanEditQuestion(permissions.BasePermission):
    """Permission to edit questions."""
    
    def has_object_permission(self, request, view, obj):
        # Admins can edit any question
        if request.user.is_staff:
            return True
        
        # Check if user is collaborator
        if hasattr(obj, 'collaborations'):
            from .models_extended import QuestionCollaboration
            collab = QuestionCollaboration.objects.filter(
                question=obj,
                editor=request.user,
                can_edit=True,
                is_active=True
            ).first()
            if collab:
                return True
        
        return False


class CanDeleteQuestion(permissions.BasePermission):
    """Permission to delete questions."""
    
    def has_object_permission(self, request, view, obj):
        # Only admins can delete
        if request.user.is_staff:
            return True
        
        # Check if user is collaborator with delete permission
        if hasattr(obj, 'collaborations'):
            from .models_extended import QuestionCollaboration
            collab = QuestionCollaboration.objects.filter(
                question=obj,
                editor=request.user,
                can_delete=True,
                is_active=True
            ).first()
            if collab:
                return True
        
        return False


class CanViewQuestionAnalytics(permissions.BasePermission):
    """Permission to view question analytics."""
    
    def has_permission(self, request, view):
        # Staff can always view
        if request.user.is_staff:
            return True
        
        # Check if user has analytics permission
        if hasattr(request.user, 'profile'):
            return request.user.profile.can_view_analytics
        
        return False


# ==================== REVIEW PERMISSIONS ====================

class CanReviewQuestions(permissions.BasePermission):
    """Permission to review questions."""
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Admins can review
        if request.user.is_staff:
            return True
        
        # Check if user is in reviewers group
        if request.user.groups.filter(name='Question Reviewers').exists():
            return True
        
        # Check custom permission
        if hasattr(request.user, 'profile'):
            return request.user.profile.can_review_questions
        
        return False


class CanApproveQuestions(permissions.BasePermission):
    """Permission to approve questions."""
    
    def has_permission(self, request, view):
        # Only staff or specific approvers
        if request.user.is_staff:
            return True
        
        if request.user.groups.filter(name='Question Approvers').exists():
            return True
        
        return False


# ==================== POOL PERMISSIONS ====================

class CanManagePool(permissions.BasePermission):
    """Permission to manage question pools."""
    
    def has_object_permission(self, request, view, obj):
        # Read permissions for public pools
        if request.method in permissions.SAFE_METHODS:
            if obj.is_public:
                return True
        
        # Creator has full access
        if obj.created_by == request.user:
            return True
        
        # Admins have full access
        if request.user.is_staff:
            return True
        
        return False


# ==================== FEEDBACK PERMISSIONS ====================

class CanSubmitFeedback(permissions.BasePermission):
    """Permission to submit feedback."""
    
    def has_permission(self, request, view):
        # All authenticated users can submit feedback
        return request.user and request.user.is_authenticated


class CanResolveFeedback(permissions.BasePermission):
    """Permission to resolve feedback."""
    
    def has_permission(self, request, view):
        # Only staff can resolve feedback
        return request.user and request.user.is_staff


# ==================== ANALYTICS PERMISSIONS ====================

class CanAccessAnalytics(permissions.BasePermission):
    """Permission to access analytics."""
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Staff always has access
        if request.user.is_staff:
            return True
        
        # Check if user has analytics role
        if request.user.groups.filter(name='Analytics Viewers').exists():
            return True
        
        # Check custom permission
        if hasattr(request.user, 'profile'):
            return request.user.profile.can_view_analytics
        
        return False


class CanExportData(permissions.BasePermission):
    """Permission to export data."""
    
    def has_permission(self, request, view):
        # Staff and specific exporters
        if request.user.is_staff:
            return True
        
        if request.user.groups.filter(name='Data Exporters').exists():
            return True
        
        return False


# ==================== IMPORT PERMISSIONS ====================

class CanImportQuestions(permissions.BasePermission):
    """Permission to import questions."""
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Staff can import
        if request.user.is_staff:
            return True
        
        # Check if user is in importers group
        if request.user.groups.filter(name='Question Importers').exists():
            return True
        
        return False


# ==================== COLLABORATION PERMISSIONS ====================

class CanCollaborate(permissions.BasePermission):
    """Permission to collaborate on questions."""
    
    def has_permission(self, request, view):
        # All authenticated users can potentially collaborate
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Check if user is invited collaborator
        if hasattr(obj, 'editor'):
            return obj.editor == request.user and obj.is_active
        
        return False


# ==================== COMPOSITE PERMISSIONS ====================

class QuestionFullAccess(permissions.BasePermission):
    """
    Full access to question (create, read, update, delete).
    Composite of all question permissions.
    """
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Staff has full access
        if request.user.is_staff:
            return True
        
        # Check if user has full question permissions
        if hasattr(request.user, 'profile'):
            profile = request.user.profile
            return (
                profile.can_create_questions and
                profile.can_edit_questions and
                profile.can_delete_questions
            )
        
        return False


class QuestionManagerPermission(permissions.BasePermission):
    """
    Permission for question managers.
    Can create, edit, review, and manage pools.
    """
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Staff and question managers
        if request.user.is_staff:
            return True
        
        if request.user.groups.filter(name='Question Managers').exists():
            return True
        
        return False


# ==================== UTILITY FUNCTIONS ====================

def has_question_permission(user, question, permission_type):
    """
    Check if user has specific permission for a question.
    
    Args:
        user: User instance
        question: Question instance
        permission_type: 'view', 'edit', 'delete', 'review'
    
    Returns:
        bool: True if user has permission
    """
    if not user or not user.is_authenticated:
        return False
    
    # Admins have all permissions
    if user.is_staff:
        return True
    
    # Check collaborations
    from .models_extended import QuestionCollaboration
    
    collab = QuestionCollaboration.objects.filter(
        question=question,
        editor=user,
        is_active=True
    ).first()
    
    if not collab:
        return False
    
    if permission_type == 'view':
        return True
    elif permission_type == 'edit':
        return collab.can_edit
    elif permission_type == 'delete':
        return collab.can_delete
    elif permission_type == 'review':
        return collab.can_review
    
    return False


def get_user_question_permissions(user, question):
    """
    Get all permissions a user has for a question.
    
    Returns:
        dict: Dictionary of permissions
    """
    return {
        'can_view': has_question_permission(user, question, 'view'),
        'can_edit': has_question_permission(user, question, 'edit'),
        'can_delete': has_question_permission(user, question, 'delete'),
        'can_review': has_question_permission(user, question, 'review'),
    }
