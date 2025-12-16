"""
Learning Permissions
====================
Permission classes for access control.
"""

from .course_permissions import *
from .enrollment_permissions import *
from .content_permissions import *

__all__ = [
    # Course permissions
    'CanViewCourse',
    'CanEditCourse',
    'CanPublishCourse',
    'CanDeleteCourse',
    'IsInstructor',
    'IsCoInstructor',
    
    # Enrollment permissions
    'IsEnrolled',
    'CanEnroll',
    'CanUnenroll',
    
    # Content permissions
    'CanAccessContent',
    'CanEditContent',
    'CanModerateContent',
]
