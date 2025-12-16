# quiz_core/validators.py
"""
Validators for Quiz Core - Enterprise Edition
=============================================
Centralized validation logic for questions and related models.
"""

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.utils.translation import gettext_lazy as _
import re


# ==================== QUESTION VALIDATORS ====================

def validate_question_text(value):
    """
    Validate question text.
    
    Rules:
    - Minimum 10 characters
    - Maximum 1000 characters
    - Must end with a question mark
    """
    if len(value) < 10:
        raise ValidationError(
            _("Question text must be at least 10 characters long."),
            code='question_too_short'
        )
    
    if len(value) > 1000:
        raise ValidationError(
            _("Question text cannot exceed 1000 characters."),
            code='question_too_long'
        )
    
    if not value.strip().endswith('?'):
        raise ValidationError(
            _("Question text should end with a question mark."),
            code='missing_question_mark'
        )


def validate_question_type(question_type, choices_count):
    """
    Validate question type matches choices.
    
    Args:
        question_type: Type of question (MC, TF, etc.)
        choices_count: Number of choices provided
    """
    if question_type == 'TF' and choices_count != 2:
        raise ValidationError(
            _("True/False questions must have exactly 2 choices."),
            code='invalid_tf_choices'
        )
    
    if question_type == 'MC' and choices_count < 2:
        raise ValidationError(
            _("Multiple choice questions must have at least 2 choices."),
            code='insufficient_choices'
        )
    
    if question_type == 'ES' and choices_count > 0:
        raise ValidationError(
            _("Essay questions should not have choices."),
            code='essay_has_choices'
        )


def validate_correct_answers(choices):
    """
    Validate correct answers in choices.
    
    Args:
        choices: List of choice dicts with 'is_correct' field
    """
    correct_count = sum(1 for c in choices if c.get('is_correct', False))
    
    if correct_count == 0:
        raise ValidationError(
            _("At least one choice must be marked as correct."),
            code='no_correct_answer'
        )
    
    # Warn if all choices are correct
    if correct_count == len(choices):
        raise ValidationError(
            _("Not all choices can be correct."),
            code='all_choices_correct'
        )


def validate_choice_text(value):
    """Validate choice text."""
    if not value or not value.strip():
        raise ValidationError(
            _("Choice text cannot be empty."),
            code='empty_choice'
        )
    
    if len(value) > 500:
        raise ValidationError(
            _("Choice text cannot exceed 500 characters."),
            code='choice_too_long'
        )


def validate_explanation(value):
    """Validate question explanation."""
    if value and len(value) > 2000:
        raise ValidationError(
            _("Explanation cannot exceed 2000 characters."),
            code='explanation_too_long'
        )


# ==================== IMAGE VALIDATORS ====================

def validate_question_image_size(value):
    """
    Validate question image file size.
    Max 5MB.
    """
    if value.size > 5 * 1024 * 1024:  # 5MB
        raise ValidationError(
            _("Image file size cannot exceed 5MB."),
            code='image_too_large'
        )


def validate_choice_image_size(value):
    """
    Validate choice image file size.
    Max 2MB.
    """
    if value.size > 2 * 1024 * 1024:  # 2MB
        raise ValidationError(
            _("Choice image size cannot exceed 2MB."),
            code='image_too_large'
        )


# Allowed image extensions
image_extension_validator = FileExtensionValidator(
    allowed_extensions=['jpg', 'jpeg', 'png', 'gif', 'webp'],
    message=_("Only JPG, PNG, GIF, and WebP images are allowed.")
)


# ==================== CATEGORY VALIDATORS ====================

def validate_category_name(value):
    """Validate category name."""
    if len(value) < 2:
        raise ValidationError(
            _("Category name must be at least 2 characters."),
            code='name_too_short'
        )
    
    if len(value) > 100:
        raise ValidationError(
            _("Category name cannot exceed 100 characters."),
            code='name_too_long'
        )
    
    # Only letters, numbers, spaces, and hyphens
    if not re.match(r'^[a-zA-Z0-9\s\-]+$', value):
        raise ValidationError(
            _("Category name can only contain letters, numbers, spaces, and hyphens."),
            code='invalid_characters'
        )


def validate_slug(value):
    """Validate URL slug."""
    if not re.match(r'^[a-z0-9\-]+$', value):
        raise ValidationError(
            _("Slug can only contain lowercase letters, numbers, and hyphens."),
            code='invalid_slug'
        )


# ==================== TAG VALIDATORS ====================

def validate_tag_name(value):
    """Validate tag name."""
    if len(value) < 2:
        raise ValidationError(
            _("Tag name must be at least 2 characters."),
            code='tag_too_short'
        )
    
    if len(value) > 50:
        raise ValidationError(
            _("Tag name cannot exceed 50 characters."),
            code='tag_too_long'
        )
    
    # No special characters except hyphens and underscores
    if not re.match(r'^[a-zA-Z0-9\-_]+$', value):
        raise ValidationError(
            _("Tag name can only contain letters, numbers, hyphens, and underscores."),
            code='invalid_tag_characters'
        )


# ==================== POOL VALIDATORS ====================

def validate_pool_name(value):
    """Validate question pool name."""
    if len(value) < 3:
        raise ValidationError(
            _("Pool name must be at least 3 characters."),
            code='name_too_short'
        )
    
    if len(value) > 200:
        raise ValidationError(
            _("Pool name cannot exceed 200 characters."),
            code='name_too_long'
        )


def validate_pool_questions_limit(question_count):
    """
    Validate question pool size.
    Max 1000 questions per pool.
    """
    if question_count > 1000:
        raise ValidationError(
            _("A pool cannot contain more than 1000 questions."),
            code='pool_too_large'
        )


# ==================== FEEDBACK VALIDATORS ====================

def validate_feedback_text(value):
    """Validate feedback description."""
    if value and len(value) > 1000:
        raise ValidationError(
            _("Feedback text cannot exceed 1000 characters."),
            code='feedback_too_long'
        )


def validate_rating(value):
    """
    Validate rating value.
    Must be between 1 and 5.
    """
    if not (1 <= value <= 5):
        raise ValidationError(
            _("Rating must be between 1 and 5."),
            code='invalid_rating'
        )


# ==================== IMPORT VALIDATORS ====================

def validate_import_file_size(value):
    """
    Validate import file size.
    Max 10MB.
    """
    if value.size > 10 * 1024 * 1024:  # 10MB
        raise ValidationError(
            _("Import file size cannot exceed 10MB."),
            code='file_too_large'
        )


def validate_csv_headers(headers, required_headers):
    """
    Validate CSV file has required headers.
    
    Args:
        headers: List of headers from CSV
        required_headers: List of required header names
    """
    missing = set(required_headers) - set(headers)
    
    if missing:
        raise ValidationError(
            _("CSV file is missing required columns: %(columns)s") % {
                'columns': ', '.join(missing)
            },
            code='missing_columns'
        )


# ==================== REVIEW VALIDATORS ====================

def validate_review_comments(value):
    """Validate review comments."""
    if value and len(value) < 10:
        raise ValidationError(
            _("Review comments must be at least 10 characters if provided."),
            code='comments_too_short'
        )
    
    if value and len(value) > 2000:
        raise ValidationError(
            _("Review comments cannot exceed 2000 characters."),
            code='comments_too_long'
        )


# ==================== COLLABORATION VALIDATORS ====================

def validate_permission_level(value):
    """Validate permission level value."""
    valid_levels = ['view', 'edit', 'admin']
    
    if value not in valid_levels:
        raise ValidationError(
            _("Invalid permission level. Must be one of: %(levels)s") % {
                'levels': ', '.join(valid_levels)
            },
            code='invalid_permission_level'
        )


# ==================== COMPOSITE VALIDATORS ====================

class QuestionValidator:
    """
    Composite validator for question data.
    Validates entire question structure.
    """
    
    @staticmethod
    def validate(question_data, choices_data=None):
        """
        Validate complete question data.
        
        Args:
            question_data: Dict with question fields
            choices_data: Optional list of choice dicts
        
        Raises:
            ValidationError: If validation fails
        """
        errors = {}
        
        # Validate question text
        try:
            validate_question_text(question_data.get('text', ''))
        except ValidationError as e:
            errors['text'] = e.messages
        
        # Validate explanation
        if explanation := question_data.get('explanation'):
            try:
                validate_explanation(explanation)
            except ValidationError as e:
                errors['explanation'] = e.messages
        
        # Validate question type with choices
        if choices_data:
            try:
                validate_question_type(
                    question_data.get('type'),
                    len(choices_data)
                )
            except ValidationError as e:
                errors['type'] = e.messages
            
            # Validate correct answers
            try:
                validate_correct_answers(choices_data)
            except ValidationError as e:
                errors['choices'] = e.messages
            
            # Validate each choice
            for i, choice in enumerate(choices_data):
                try:
                    validate_choice_text(choice.get('text', ''))
                except ValidationError as e:
                    errors[f'choice_{i}'] = e.messages
        
        # If any errors, raise
        if errors:
            raise ValidationError(errors)
        
        return True


class ImportValidator:
    """
    Validator for import data.
    """
    
    @staticmethod
    def validate_csv_data(file, required_headers):
        """
        Validate CSV import data.
        
        Args:
            file: File object
            required_headers: List of required column names
        
        Raises:
            ValidationError: If validation fails
        """
        # Validate file size
        validate_import_file_size(file)
        
        # Read and validate headers
        import csv
        file.seek(0)
        reader = csv.DictReader(file)
        
        try:
            validate_csv_headers(reader.fieldnames, required_headers)
        except ValidationError as e:
            raise e
        
        return True


# ==================== UTILITY VALIDATORS ====================

def validate_non_empty_string(value, field_name="Field"):
    """Generic validator for non-empty strings."""
    if not value or not value.strip():
        raise ValidationError(
            _("%(field)s cannot be empty.") % {'field': field_name},
            code='empty_field'
        )


def validate_positive_number(value, field_name="Value"):
    """Validate positive number."""
    if value < 0:
        raise ValidationError(
            _("%(field)s must be a positive number.") % {'field': field_name},
            code='negative_value'
        )


def validate_range(value, min_val, max_val, field_name="Value"):
    """Validate value is within range."""
    if not (min_val <= value <= max_val):
        raise ValidationError(
            _("%(field)s must be between %(min)s and %(max)s.") % {
                'field': field_name,
                'min': min_val,
                'max': max_val
            },
            code='out_of_range'
        )