"""
Enrollment Validators
=====================
"""

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.utils import timezone


def validate_enrollment_dates(start_date, end_date):
    """Validate enrollment date range."""
    if start_date and end_date and start_date >= end_date:
        raise ValidationError(
            _('End date must be after start date')
        )
    
    if start_date and start_date < timezone.now():
        raise ValidationError(
            _('Start date cannot be in the past')
        )
