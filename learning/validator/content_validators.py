"""
Content Validators
==================
"""

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


def validate_video_url(value):
    """Validate video URL."""
    valid_domains = ['youtube.com', 'vimeo.com', 'youtu.be']
    if not any(domain in value for domain in valid_domains):
        raise ValidationError(
            _('Invalid video URL. Must be YouTube or Vimeo.')
        )


def validate_content_type(value):
    """Validate content type."""
    valid_types = ['video', 'article', 'interactive', 'quiz', 'project']
    if value not in valid_types:
        raise ValidationError(
            _('Invalid content type')
        )
