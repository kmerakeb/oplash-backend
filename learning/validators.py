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


# learning/validators.py
"""
Complete Validators for Learning App
====================================
Comprehensive validation for all learning operations.
"""

import os
import re
import magic
import librosa
from django.core.exceptions import ValidationError
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from .models import (
    Course, Lesson, LearningItem, Topic,
    UserCourseEnrollment, LearningProgress
)


# ==================== CONFIGURATION ====================

MAX_AUDIO_FILE_SIZE = getattr(settings, 'MAX_AUDIO_FILE_SIZE', 10 * 1024 * 1024)  # 10MB
MAX_AUDIO_DURATION = getattr(settings, 'MAX_AUDIO_DURATION', 60)  # 60 seconds
MIN_AUDIO_DURATION = 0.5  # 0.5 seconds

ALLOWED_AUDIO_TYPES = [
    'audio/wav',
    'audio/mpeg',
    'audio/mp3',
    'audio/ogg',
    'audio/x-wav',
    'audio/wave',
    'audio/x-m4a',
    'audio/mp4'
]

ALLOWED_IMAGE_TYPES = [
    'image/jpeg',
    'image/jpg',
    'image/png',
    'image/gif',
    'image/webp'
]

MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5MB
MAX_TEXT_LENGTH = 5000
MAX_TITLE_LENGTH = 255


# ==================== AUDIO VALIDATORS ====================

def validate_audio_file(audio_file):
    """
    Comprehensive audio file validation.
    
    Args:
        audio_file: UploadedFile object
        
    Raises:
        ValidationError: If validation fails
    """
    if not audio_file:
        raise ValidationError(_("Audio file is required"))
    
    # Check file size
    if audio_file.size > MAX_AUDIO_FILE_SIZE:
        raise ValidationError(
            _(f'Audio file too large. Maximum size is {MAX_AUDIO_FILE_SIZE / 1024 / 1024}MB. '
              f'Your file is {audio_file.size / 1024 / 1024:.2f}MB')
        )
    
    if audio_file.size == 0:
        raise ValidationError(_("Audio file is empty"))
    
    # Validate file extension
    _, ext = os.path.splitext(audio_file.name)
    allowed_extensions = ['.wav', '.mp3', '.ogg', '.m4a', '.mp4']
    
    if ext.lower() not in allowed_extensions:
        raise ValidationError(
            _(f'Invalid audio format: {ext}. Allowed: {", ".join(allowed_extensions)}')
        )
    
    # Validate MIME type using python-magic
    try:
        file_type = magic.from_buffer(audio_file.read(2048), mime=True)
        audio_file.seek(0)  # Reset file pointer
        
        if file_type not in ALLOWED_AUDIO_TYPES:
            raise ValidationError(
                _(f'Invalid audio file type: {file_type}. '
                  f'Allowed: {", ".join(ALLOWED_AUDIO_TYPES)}')
            )
    except Exception as e:
        raise ValidationError(_(f'Could not validate audio file type: {str(e)}'))
    
    return True


def validate_audio_duration(file_path):
    """
    Validate audio duration.
    
    Args:
        file_path: Path to audio file
        
    Raises:
        ValidationError: If duration is invalid
    """
    try:
        duration = librosa.get_duration(path=file_path)
        
        if duration < MIN_AUDIO_DURATION:
            raise ValidationError(
                _(f'Audio too short ({duration:.2f}s). '
                  f'Minimum duration is {MIN_AUDIO_DURATION}s')
            )
        
        if duration > MAX_AUDIO_DURATION:
            raise ValidationError(
                _(f'Audio too long ({duration:.2f}s). '
                  f'Maximum duration is {MAX_AUDIO_DURATION}s')
            )
        
    except librosa.LibrosaError as e:
        raise ValidationError(_(f'Invalid audio file: {str(e)}'))
    except Exception as e:
        raise ValidationError(_(f'Error validating audio duration: {str(e)}'))
    
    return True


def validate_audio_quality(file_path):
    """
    Validate audio quality (sample rate, channels).
    
    Args:
        file_path: Path to audio file
        
    Raises:
        ValidationError: If quality is insufficient
    """
    try:
        audio, sr = librosa.load(file_path, sr=None)
        
        # Check sample rate (minimum 8kHz)
        if sr < 8000:
            raise ValidationError(
                _(f'Audio sample rate too low ({sr}Hz). Minimum is 8000Hz')
            )
        
        # Check if audio has content (not silent)
        rms = librosa.feature.rms(y=audio)[0]
        avg_rms = rms.mean()
        
        if avg_rms < 0.001:  # Threshold for silence
            raise ValidationError(_('Audio appears to be silent or too quiet'))
        
    except Exception as e:
        raise ValidationError(_(f'Error validating audio quality: {str(e)}'))
    
    return True


# ==================== IMAGE VALIDATORS ====================

def validate_image_file(image_file):
    """
    Validate image file.
    
    Args:
        image_file: UploadedFile object
        
    Raises:
        ValidationError: If validation fails
    """
    if not image_file:
        raise ValidationError(_("Image file is required"))
    
    # Check file size
    if image_file.size > MAX_IMAGE_SIZE:
        raise ValidationError(
            _(f'Image too large. Maximum size is {MAX_IMAGE_SIZE / 1024 / 1024}MB')
        )
    
    if image_file.size == 0:
        raise ValidationError(_("Image file is empty"))
    
    # Validate MIME type
    try:
        file_type = magic.from_buffer(image_file.read(2048), mime=True)
        image_file.seek(0)
        
        if file_type not in ALLOWED_IMAGE_TYPES:
            raise ValidationError(
                _(f'Invalid image type: {file_type}. '
                  f'Allowed: {", ".join(ALLOWED_IMAGE_TYPES)}')
            )
    except Exception as e:
        raise ValidationError(_(f'Could not validate image type: {str(e)}'))
    
    return True


# ==================== TEXT VALIDATORS ====================

def validate_text_content(text, max_length=MAX_TEXT_LENGTH):
    """
    Validate text content.
    
    Args:
        text: Text string to validate
        max_length: Maximum allowed length
        
    Raises:
        ValidationError: If validation fails
    """
    if not text:
        raise ValidationError(_("Text content is required"))
    
    if not isinstance(text, str):
        raise ValidationError(_("Text must be a string"))
    
    # Check length
    if len(text) > max_length:
        raise ValidationError(
            _(f'Text too long ({len(text)} characters). '
              f'Maximum is {max_length} characters')
        )
    
    # Check for null bytes
    if '\x00' in text:
        raise ValidationError(_("Text contains invalid null bytes"))
    
    # Check for dangerous patterns
    dangerous_patterns = [
        r'<script',
        r'</script',
        r'javascript:',
        r'onerror=',
        r'onclick=',
    ]
    
    for pattern in dangerous_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            raise ValidationError(
                _('Text contains potentially dangerous content')
            )
    
    return True


def validate_title(title):
    """
    Validate title field.
    
    Args:
        title: Title string
        
    Raises:
        ValidationError: If validation fails
    """
    if not title:
        raise ValidationError(_("Title is required"))
    
    if len(title) > MAX_TITLE_LENGTH:
        raise ValidationError(
            _(f'Title too long. Maximum is {MAX_TITLE_LENGTH} characters')
        )
    
    # Check for only whitespace
    if not title.strip():
        raise ValidationError(_("Title cannot be only whitespace"))
    
    return True


# ==================== COURSE VALIDATORS ====================

def validate_course_structure(course):
    """
    Validate course has proper structure.
    
    Args:
        course: Course object
        
    Raises:
        ValidationError: If structure is invalid
    """
    # Must have at least one lesson
    if not course.lessons.filter(is_active=True).exists():
        raise ValidationError(
            _("Course must have at least one active lesson")
        )
    
    # Check for circular prerequisites
    if course.prerequisites.filter(id=course.id).exists():
        raise ValidationError(
            _("Course cannot be its own prerequisite")
        )
    
    # Validate prerequisite chain
    visited = set()
    to_check = list(course.prerequisites.all())
    
    while to_check:
        prereq = to_check.pop()
        
        if prereq.id in visited:
            raise ValidationError(
                _("Circular prerequisite dependency detected")
            )
        
        visited.add(prereq.id)
        to_check.extend(prereq.prerequisites.all())
    
    return True


def validate_lesson_order(lesson):
    """
    Validate lesson order within course.
    
    Args:
        lesson: Lesson object
        
    Raises:
        ValidationError: If order is invalid
    """
    # Check for duplicate order numbers
    duplicate = Lesson.objects.filter(
        course=lesson.course,
        order=lesson.order,
        is_active=True
    ).exclude(id=lesson.id).exists()
    
    if duplicate:
        raise ValidationError(
            _(f'A lesson with order {lesson.order} already exists in this course')
        )
    
    return True


def validate_course_prerequisites(course, user):
    """
    Validate user has completed course prerequisites.
    
    Args:
        course: Course object
        user: User object
        
    Raises:
        ValidationError: If prerequisites not met
    """
    prerequisite_ids = course.prerequisites.values_list('id', flat=True)
    
    if not prerequisite_ids:
        return True
    
    completed_count = UserCourseEnrollment.objects.filter(
        user=user,
        course_id__in=prerequisite_ids,
        status='completed'
    ).count()
    
    if completed_count < len(prerequisite_ids):
        missing_count = len(prerequisite_ids) - completed_count
        raise ValidationError(
            _(f'Must complete {missing_count} prerequisite course(s) first')
        )
    
    return True


# ==================== ENROLLMENT VALIDATORS ====================

def validate_enrollment_eligibility(user, course):
    """
    Validate user can enroll in course.
    
    Args:
        user: User object
        course: Course object
        
    Returns:
        tuple: (is_valid: bool, reason: str)
    """
    # Check if course is published
    if not course.is_published or not course.is_active:
        return False, _("Course is not available")
    
    # Check if already enrolled
    if UserCourseEnrollment.objects.filter(
        user=user,
        course=course,
        status='active'
    ).exists():
        return False, _("Already enrolled in this course")
    
    # Check prerequisites
    try:
        validate_course_prerequisites(course, user)
    except ValidationError as e:
        return False, str(e.message)
    
    # Check if user has been banned from enrolling
    if UserCourseEnrollment.objects.filter(
        user=user,
        course=course,
        status='banned'
    ).exists():
        return False, _("You are not allowed to enroll in this course")
    
    return True, _("Can enroll")


def validate_unenrollment(user, course):
    """
    Validate user can unenroll from course.
    
    Args:
        user: User object
        course: Course object
        
    Raises:
        ValidationError: If cannot unenroll
    """
    enrollment = UserCourseEnrollment.objects.filter(
        user=user,
        course=course,
        status='active'
    ).first()
    
    if not enrollment:
        raise ValidationError(_("Not enrolled in this course"))
    
    # Check if course has already been completed
    if enrollment.status == 'completed':
        raise ValidationError(
            _("Cannot unenroll from completed course")
        )
    
    # Check if certificate has been issued
    from .models import Certificate
    if Certificate.objects.filter(
        user=user,
        course=course,
        status='issued'
    ).exists():
        raise ValidationError(
            _("Cannot unenroll after certificate has been issued")
        )
    
    return True


# ==================== PROGRESS VALIDATORS ====================

def validate_progress_update(progress_data, user, learning_item):
    """
    Validate progress update data.
    
    Args:
        progress_data: Dict with progress fields
        user: User object
        learning_item: LearningItem object
        
    Raises:
        ValidationError: If validation fails
    """
    # Validate progress percentage
    progress_value = progress_data.get('progress', 0)
    
    if not isinstance(progress_value, (int, float)):
        raise ValidationError(_("Progress must be a number"))
    
    if progress_value < 0 or progress_value > 100:
        raise ValidationError(
            _("Progress must be between 0 and 100")
        )
    
    # Validate is_completed matches progress
    is_completed = progress_data.get('is_completed', False)
    
    if is_completed and progress_value < 100:
        # Auto-correct: set progress to 100 if marked complete
        progress_data['progress'] = 100
    
    # Check if item is accessible
    from .utils import is_learning_item_unlocked
    if not is_learning_item_unlocked(user, learning_item):
        raise ValidationError(
            _("This learning item is not yet unlocked")
        )
    
    return True


def validate_bulk_progress_update(progress_updates, user):
    """
    Validate bulk progress update.
    
    Args:
        progress_updates: List of progress update dicts
        user: User object
        
    Raises:
        ValidationError: If validation fails
    """
    if not isinstance(progress_updates, list):
        raise ValidationError(_("Progress updates must be a list"))
    
    if len(progress_updates) > 100:
        raise ValidationError(
            _("Cannot update more than 100 items at once")
        )
    
    if not progress_updates:
        raise ValidationError(_("No progress updates provided"))
    
    # Validate each update
    for i, update in enumerate(progress_updates):
        if 'learning_item_id' not in update:
            raise ValidationError(
                _(f"Item {i}: learning_item_id is required")
            )
        
        if 'progress' not in update:
            raise ValidationError(
                _(f"Item {i}: progress is required")
            )
    
    return True


# ==================== CERTIFICATE VALIDATORS ====================

def validate_certificate_generation(user, course):
    """
    Validate user is eligible for certificate.
    
    Args:
        user: User object
        course: Course object
        
    Raises:
        ValidationError: If not eligible
    """
    # Check if course offers certificates
    if not course.certificate_available:
        raise ValidationError(
            _("This course does not offer certificates")
        )
    
    # Check if user completed course
    enrollment = UserCourseEnrollment.objects.filter(
        user=user,
        course=course
    ).first()
    
    if not enrollment:
        raise ValidationError(_("Not enrolled in this course"))
    
    if enrollment.status != 'completed':
        raise ValidationError(
            _("Course must be completed to receive certificate")
        )
    
    if enrollment.progress_percentage < 100:
        raise ValidationError(
            _(f"Course completion is {enrollment.progress_percentage}%. "
              f"Must be 100% to receive certificate")
        )
    
    # Check if certificate already exists
    from .models import Certificate
    if Certificate.objects.filter(
        user=user,
        course=course,
        status='issued'
    ).exists():
        raise ValidationError(
            _("Certificate has already been issued for this course")
        )
    
    return True


# ==================== LEARNING PATH VALIDATORS ====================

def validate_learning_path_sequence(learning_path):
    """
    Validate learning path has valid sequence.
    
    Args:
        learning_path: LearningPath object
        
    Raises:
        ValidationError: If sequence is invalid
    """
    steps = learning_path.steps.filter(is_active=True).order_by('order')
    
    if not steps.exists():
        raise ValidationError(
            _("Learning path must have at least one step")
        )
    
    # Check for duplicate order numbers
    orders = list(steps.values_list('order', flat=True))
    if len(orders) != len(set(orders)):
        raise ValidationError(
            _("Learning path has duplicate step orders")
        )
    
    # Validate each step has valid content
    for step in steps:
        if step.step_type == 'topic' and not step.topic:
            raise ValidationError(
                _(f"Step {step.order}: Topic is required for topic steps")
            )
        
        if step.step_type == 'course' and not step.course:
            raise ValidationError(
                _(f"Step {step.order}: Course is required for course steps")
            )
    
    return True


def validate_learning_path_enrollment(user, learning_path):
    """
    Validate user can enroll in learning path.
    
    Args:
        user: User object
        learning_path: LearningPath object
        
    Raises:
        ValidationError: If cannot enroll
    """
    # Check if path is available
    if not learning_path.is_active or not learning_path.is_published:
        raise ValidationError(_("Learning path is not available"))
    
    # Check if already enrolled
    from .models import UserLearningPathProgress
    if UserLearningPathProgress.objects.filter(
        user=user,
        learning_path=learning_path,
        status='active'
    ).exists():
        raise ValidationError(
            _("Already enrolled in this learning path")
        )
    
    return True


# ==================== PRONUNCIATION VALIDATORS ====================

def validate_pronunciation_audio(audio_file, expected_duration=None):
    """
    Validate pronunciation audio submission.
    
    Args:
        audio_file: UploadedFile object
        expected_duration: Expected duration range (min, max) in seconds
        
    Raises:
        ValidationError: If validation fails
    """
    # Basic audio validation
    validate_audio_file(audio_file)
    
    # If expected duration provided, validate
    if expected_duration:
        import tempfile
        
        # Save to temp file for duration check
        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp:
            for chunk in audio_file.chunks():
                tmp.write(chunk)
            tmp_path = tmp.name
        
        try:
            duration = librosa.get_duration(path=tmp_path)
            min_dur, max_dur = expected_duration
            
            if duration < min_dur or duration > max_dur:
                raise ValidationError(
                    _(f'Audio duration ({duration:.1f}s) outside expected range '
                      f'{min_dur}-{max_dur}s')
                )
        finally:
            os.unlink(tmp_path)
    
    return True


# ==================== BATCH VALIDATORS ====================

def validate_batch_operation(items, max_items=100):
    """
    Validate batch operation size.
    
    Args:
        items: List of items to process
        max_items: Maximum allowed items
        
    Raises:
        ValidationError: If validation fails
    """
    if not items:
        raise ValidationError(_("No items provided"))
    
    if not isinstance(items, (list, tuple)):
        raise ValidationError(_("Items must be a list"))
    
    if len(items) > max_items:
        raise ValidationError(
            _(f'Too many items ({len(items)}). Maximum is {max_items}')
        )
    
    return True


# ==================== UTILITY VALIDATORS ====================

def validate_url(url):
    """
    Validate URL format.
    
    Args:
        url: URL string
        
    Raises:
        ValidationError: If URL is invalid
    """
    if not url:
        return True  # Empty URLs are allowed
    
    url_pattern = re.compile(
        r'^https?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
        r'localhost|'  # localhost...
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    
    if not url_pattern.match(url):
        raise ValidationError(_("Invalid URL format"))
    
    return True


def validate_slug(slug):
    """
    Validate slug format.
    
    Args:
        slug: Slug string
        
    Raises:
        ValidationError: If slug is invalid
    """
    if not slug:
        raise ValidationError(_("Slug is required"))
    
    slug_pattern = re.compile(r'^[-a-zA-Z0-9_]+$')
    
    if not slug_pattern.match(slug):
        raise ValidationError(
            _("Slug can only contain letters, numbers, hyphens, and underscores")
        )
    
    if len(slug) > 255:
        raise ValidationError(_("Slug too long. Maximum is 255 characters"))
    
    return True