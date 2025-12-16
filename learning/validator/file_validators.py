# learning/validators.py 
import magic
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.utils.translation import gettext_lazy as _

# File size limits (in bytes)
MAX_AUDIO_SIZE = 10 * 1024 * 1024  # 10MB
MAX_IMAGE_SIZE = 5 * 1024 * 1024   # 5MB
MAX_VIDEO_SIZE = 100 * 1024 * 1024  # 100MB

ALLOWED_AUDIO_TYPES = ['audio/wav', 'audio/mpeg', 'audio/mp3', 'audio/ogg']
ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
ALLOWED_VIDEO_TYPES = ['video/mp4', 'video/webm', 'video/ogg']

def validate_audio_file(file):
    """Validate audio file type and size."""
    # Check file size
    if file.size > MAX_AUDIO_SIZE:
        raise ValidationError(
            _(f'Audio file size cannot exceed {MAX_AUDIO_SIZE / 1024 / 1024}MB')
        )
    
    # Validate MIME type using python-magic (more secure than extension)
    file_type = magic.from_buffer(file.read(2048), mime=True)
    file.seek(0)  # Reset file pointer
    
    if file_type not in ALLOWED_AUDIO_TYPES:
        raise ValidationError(
            _(f'Invalid audio file type: {file_type}. Allowed: {ALLOWED_AUDIO_TYPES}')
        )
    
    return file

def validate_image_file(file):
    """Validate image file type and size."""
    if file.size > MAX_IMAGE_SIZE:
        raise ValidationError(
            _(f'Image file size cannot exceed {MAX_IMAGE_SIZE / 1024 / 1024}MB')
        )
    
    file_type = magic.from_buffer(file.read(2048), mime=True)
    file.seek(0)
    
    if file_type not in ALLOWED_IMAGE_TYPES:
        raise ValidationError(
            _(f'Invalid image file type: {file_type}')
        )
    
    return file

def scan_for_malware(file):
    """
    Placeholder for malware scanning integration.
    Integrate with ClamAV or cloud scanning service.
    """
    # TODO: Implement ClamAV scanning
    # TODO: Or integrate with AWS GuardDuty, VirusTotal API, etc.
    pass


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
