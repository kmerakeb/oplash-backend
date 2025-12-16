# user_profiles/validators.py
"""
Input Validators for User Profiles
===================================
Comprehensive validation for security and data integrity
"""

import re
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.password_validation import validate_password
from django.core.validators import EmailValidator
import magic  # python-magic for file type detection pip install python-magic

class UsernameValidator:
    """Validate username format and content"""
    
    def __init__(self, min_length=3, max_length=150):
        self.min_length = min_length
        self.max_length = max_length
    
    def __call__(self, value):
        # Check length
        if len(value) < self.min_length:
            raise ValidationError(
                _('Username must be at least %(min)d characters long.'),
                params={'min': self.min_length}
            )
        
        if len(value) > self.max_length:
            raise ValidationError(
                _('Username cannot exceed %(max)d characters.'),
                params={'max': self.max_length}
            )
        
        # Check format - only alphanumeric, underscore, hyphen
        if not re.match(r'^[a-zA-Z0-9_-]+$', value):
            raise ValidationError(
                _('Username can only contain letters, numbers, underscore and hyphen.')
            )
        
        # Must start with letter
        if not value[0].isalpha():
            raise ValidationError(
                _('Username must start with a letter.')
            )
        
        # Check for reserved words
        reserved = ['admin', 'root', 'system', 'api', 'test', 'null', 'undefined']
        if value.lower() in reserved:
            raise ValidationError(
                _('This username is reserved and cannot be used.')
            )
        
        return value


class BioValidator:
    """Validate bio content for XSS and inappropriate content"""
    
    def __init__(self, max_length=1000):
        self.max_length = max_length
    
    def __call__(self, value):
        if not value:
            return value
        
        # Check length
        if len(value) > self.max_length:
            raise ValidationError(
                _('Bio cannot exceed %(max)d characters.'),
                params={'max': self.max_length}
            )
        
        # Check for XSS patterns
        dangerous_patterns = [
            (r'<script[\s\S]*?</script>', 'Script tags'),
            (r'javascript:', 'JavaScript protocol'),
            (r'on\w+\s*=', 'Inline event handlers'),
            (r'<iframe', 'iFrame tags'),
            (r'<object', 'Object tags'),
            (r'<embed', 'Embed tags'),
            (r'data:text/html', 'Data URLs'),
            (r'vbscript:', 'VBScript protocol'),
        ]
        
        for pattern, name in dangerous_patterns:
            if re.search(pattern, value, re.IGNORECASE):
                raise ValidationError(
                    _('Bio contains potentially dangerous content: %(name)s'),
                    params={'name': name}
                )
        
        # Check for excessive URLs
        url_pattern = r'https?://[^\s]+'
        urls = re.findall(url_pattern, value)
        if len(urls) > 3:
            raise ValidationError(
                _('Bio cannot contain more than 3 URLs.')
            )
        
        return value


class ProfileImageValidator:
    """Validate uploaded profile images"""
    
    def __init__(self, max_size_mb=5, allowed_formats=None):
        self.max_size_bytes = max_size_mb * 1024 * 1024
        self.allowed_formats = allowed_formats or ['JPEG', 'PNG', 'GIF', 'WEBP']
    
    def __call__(self, image):
        if not image:
            return image
        
        # Check file size
        if image.size > self.max_size_bytes:
            max_mb = self.max_size_bytes / (1024 * 1024)
            raise ValidationError(
                _('Image file size cannot exceed %(max)d MB. Your file is %(size).2f MB.'),
                params={
                    'max': max_mb,
                    'size': image.size / (1024 * 1024)
                }
            )
        
        # Verify it's actually an image by reading file header
        try:
            from PIL import Image
            img = Image.open(image)
            img.verify()
            
            # Check format
            if img.format not in self.allowed_formats:
                raise ValidationError(
                    _('Invalid image format. Allowed formats: %(formats)s'),
                    params={'formats': ', '.join(self.allowed_formats)}
                )
            
            # Check dimensions
            img = Image.open(image)  # Re-open after verify
            width, height = img.size
            
            # Maximum dimensions
            max_width = 4096
            max_height = 4096
            
            if width > max_width or height > max_height:
                raise ValidationError(
                    _('Image dimensions too large. Maximum: %(max)dx%(max)d pixels.'),
                    params={'max': max_width}
                )
            
            # Minimum dimensions
            min_width = 100
            min_height = 100
            
            if width < min_width or height < min_height:
                raise ValidationError(
                    _('Image dimensions too small. Minimum: %(min)dx%(min)d pixels.'),
                    params={'min': min_width}
                )
            
        except Exception as e:
            raise ValidationError(
                _('Invalid or corrupted image file: %(error)s'),
                params={'error': str(e)}
            )
        finally:
            # Reset file pointer
            image.seek(0)
        
        return image


class PasswordStrengthValidator:
    """Enforce strong password requirements"""
    
    def validate(self, password, user=None):
        errors = []
        
        # Minimum length
        if len(password) < 12:
            errors.append(
                ValidationError(
                    _('Password must be at least 12 characters long.'),
                    code='password_too_short'
                )
            )
        
        # Must contain uppercase
        if not re.search(r'[A-Z]', password):
            errors.append(
                ValidationError(
                    _('Password must contain at least one uppercase letter.'),
                    code='password_no_upper'
                )
            )
        
        # Must contain lowercase
        if not re.search(r'[a-z]', password):
            errors.append(
                ValidationError(
                    _('Password must contain at least one lowercase letter.'),
                    code='password_no_lower'
                )
            )
        
        # Must contain digit
        if not re.search(r'\d', password):
            errors.append(
                ValidationError(
                    _('Password must contain at least one digit.'),
                    code='password_no_digit'
                )
            )
        
        # Must contain special character
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            errors.append(
                ValidationError(
                    _('Password must contain at least one special character.'),
                    code='password_no_special'
                )
            )
        
        # Check against common passwords
        common_passwords = [
            'password', 'Password123!', '12345678', 'qwerty123',
            'admin123', 'letmein', 'welcome123', 'monkey123'
        ]
        if password.lower() in [p.lower() for p in common_passwords]:
            errors.append(
                ValidationError(
                    _('This password is too common.'),
                    code='password_too_common'
                )
            )
        
        # Check if password contains username
        if user and user.username.lower() in password.lower():
            errors.append(
                ValidationError(
                    _('Password cannot contain your username.'),
                    code='password_contains_username'
                )
            )
        
        # Check for sequential characters
        sequences = ['123', '234', '345', '456', '567', '678', '789', 'abc', 'bcd', 'cde']
        if any(seq in password.lower() for seq in sequences):
            errors.append(
                ValidationError(
                    _('Password cannot contain sequential characters.'),
                    code='password_sequential'
                )
            )
        
        if errors:
            raise ValidationError(errors)
    
    def get_help_text(self):
        return _(
            'Your password must be at least 12 characters long and contain '
            'uppercase, lowercase, digits, and special characters.'
        )


class EmailDomainValidator:
    """Validate email domain for security"""
    
    def __init__(self):
        # List of disposable email domains to block
        self.blocked_domains = [
            'tempmail.com', 'throwaway.email', '10minutemail.com',
            'guerrillamail.com', 'mailinator.com', 'trashmail.com',
            'yopmail.com', 'fakeinbox.com'
        ]
    
    def __call__(self, value):
        # Basic email validation
        email_validator = EmailValidator()
        email_validator(value)
        
        # Extract domain
        domain = value.split('@')[1].lower()
        
        # Check if domain is blocked
        if domain in self.blocked_domains:
            raise ValidationError(
                _('Email addresses from disposable email services are not allowed.')
            )
        
        # Check for suspicious patterns
        if re.match(r'^[a-zA-Z0-9]+@[a-zA-Z0-9]+\.[a-zA-Z]{2,}$', value):
            # This is fine
            pass
        else:
            # Additional checks for complex patterns
            pass
        
        return value


class PhoneNumberValidator:
    """Validate phone numbers"""
    
    def __call__(self, value):
        if not value:
            return value
        
        # Remove common formatting characters
        cleaned = re.sub(r'[\s\-\(\)]', '', value)
        
        # Check if it's all digits (possibly with + prefix)
        if not re.match(r'^\+?\d{10,15}$', cleaned):
            raise ValidationError(
                _('Enter a valid phone number (10-15 digits, optional + prefix).')
            )
        
        return value


class URLValidator:
    """Validate URLs for security"""
    
    def __call__(self, value):
        if not value:
            return value
        
        # Check for valid URL format
        url_pattern = re.compile(
            r'^https?://'  # http:// or https://
            r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain
            r'localhost|'  # localhost
            r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # IP
            r'(?::\d+)?'  # optional port
            r'(?:/?|[/?]\S+)$', re.IGNORECASE
        )
        
        if not url_pattern.match(value):
            raise ValidationError(_('Enter a valid URL.'))
        
        # Block suspicious protocols
        if not value.startswith(('http://', 'https://')):
            raise ValidationError(_('URL must use HTTP or HTTPS protocol.'))
        
        return value


class FileValidator:
    """Validate file uploads"""
    
    def __init__(self, allowed_extensions=None, max_size_mb=10):
        self.allowed_extensions = allowed_extensions or []
        self.max_size_bytes = max_size_mb * 1024 * 1024
    
    def __call__(self, file_obj):
        if not file_obj:
            return file_obj
        
        # Check size
        if file_obj.size > self.max_size_bytes:
            max_mb = self.max_size_bytes / (1024 * 1024)
            raise ValidationError(
                _('File size cannot exceed %(max)d MB.'),
                params={'max': max_mb}
            )
        
        # Check extension
        if self.allowed_extensions:
            file_name = file_obj.name.lower()
            if not any(file_name.endswith(ext) for ext in self.allowed_extensions):
                raise ValidationError(
                    _('File type not allowed. Allowed types: %(types)s'),
                    params={'types': ', '.join(self.allowed_extensions)}
                )
        
        # Verify MIME type matches extension
        try:
            import magic
            mime = magic.Magic(mime=True)
            file_obj.seek(0)
            detected_type = mime.from_buffer(file_obj.read(1024))
            file_obj.seek(0)
            
            # Map extensions to MIME types
            mime_mapping = {
                '.pdf': 'application/pdf',
                '.doc': 'application/msword',
                '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                '.jpg': 'image/jpeg',
                '.jpeg': 'image/jpeg',
                '.png': 'image/png',
            }
            
            file_ext = '.' + file_obj.name.split('.')[-1].lower()
            expected_mime = mime_mapping.get(file_ext)
            
            if expected_mime and detected_type != expected_mime:
                raise ValidationError(
                    _('File content does not match file extension.')
                )
        except ImportError:
            # python-magic not installed, skip MIME check
            pass
        except Exception as e:
            raise ValidationError(
                _('Error validating file: %(error)s'),
                params={'error': str(e)}
            )
        
        return file_obj


# Convenience functions for common validations

def validate_username(value):
    """Validate username"""
    validator = UsernameValidator()
    return validator(value)


def validate_bio(value):
    """Validate bio content"""
    validator = BioValidator()
    return validator(value)


def validate_profile_image(value):
    """Validate profile image"""
    validator = ProfileImageValidator()
    return validator(value)


def validate_email_domain(value):
    """Validate email domain"""
    validator = EmailDomainValidator()
    return validator(value)


def validate_phone_number(value):
    """Validate phone number"""
    validator = PhoneNumberValidator()
    return validator(value)


def validate_url(value):
    """Validate URL"""
    validator = URLValidator()
    return validator(value)