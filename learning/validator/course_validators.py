"""
Course Validators
=================
"""

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


def validate_course_title(value):
    """Validate course title."""
    if len(value) < 5:
        raise ValidationError(
            _('Title must be at least 5 characters long')
        )
    if len(value) > 200:
        raise ValidationError(
            _('Title cannot exceed 200 characters')
        )


def validate_course_duration(value):
    """Validate course duration."""
    if value <= 0:
        raise ValidationError(
            _('Duration must be greater than 0')
        )
    if value > 1000:
        raise ValidationError(
            _('Duration cannot exceed 1000 hours')
        )


def validate_course_price(value):
    """Validate course price."""
    if value < 0:
        raise ValidationError(
            _('Price cannot be negative')
        )
