#quiz_app/user_profiles/forms.py
from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser, UserProfile
from django.contrib.auth import get_user_model
from django.conf import settings
from django.forms.widgets import RadioSelect, Textarea, HiddenInput, CheckboxSelectMultiple

# user_profiles/forms.py - CORRECTED to match your actual model
from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm, PasswordChangeForm
from .models import CustomUser, UserProfile
from django.contrib.auth import get_user_model
from django.conf import settings
from django.forms.widgets import RadioSelect, Textarea
from django_recaptcha.fields import ReCaptchaField
from django_recaptcha.widgets import ReCaptchaV2Checkbox
from django.core.exceptions import ValidationError

User = get_user_model()


# user_profiles/forms.py
"""
User Profile Forms
==================
Contains all forms related to user authentication, profiles, and settings.
"""
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    UserCreationForm,
    AuthenticationForm,
    PasswordChangeForm
)
from django.core.exceptions import ValidationError
from django.conf import settings
from django.utils.translation import gettext_lazy as _

try:
    from django_recaptcha.fields import ReCaptchaField
    from django_recaptcha.widgets import ReCaptchaV2Checkbox
    RECAPTCHA_AVAILABLE = True
except ImportError:
    RECAPTCHA_AVAILABLE = False

from .models import CustomUser, UserProfile

User = get_user_model()


# ==================== USER CREATION & AUTHENTICATION FORMS ====================

class CustomUserCreationForm(UserCreationForm):
    """Enhanced user registration form with email validation and reCAPTCHA."""
    
    email = forms.EmailField(
        required=True,
        label=_("Email Address"),
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': _('Enter your email address'),
            'autocomplete': 'email'
        })
    )
    
    first_name = forms.CharField(
        required=False,
        max_length=150,
        label=_("First Name"),
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('First name (optional)'),
            'autocomplete': 'given-name'
        })
    )
    
    last_name = forms.CharField(
        required=False,
        max_length=150,
        label=_("Last Name"),
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('Last name (optional)'),
            'autocomplete': 'family-name'
        })
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Add reCAPTCHA if available
        if RECAPTCHA_AVAILABLE:
            self.fields['captcha'] = ReCaptchaField(
                widget=ReCaptchaV2Checkbox,
                label=_("Verification")
            )
        
        # Update password fields
        self.fields['password1'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': _('Choose a strong password'),
            'autocomplete': 'new-password'
        })
        self.fields['password2'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': _('Confirm your password'),
            'autocomplete': 'new-password'
        })

    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'first_name', 'last_name', 'role', 'password1', 'password2')
        widgets = {
            'username': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('Choose a username'),
                'autocomplete': 'username'
            }),
            'role': forms.Select(attrs={
                'class': 'form-control'
            }),
        }
        labels = {
            'username': _('Username'),
            'role': _('I want to register as'),
        }

    def clean_email(self):
        """Ensure email is unique."""
        email = self.cleaned_data.get('email')
        if email and User.objects.filter(email=email).exists():
            raise ValidationError(_("This email address is already registered."))
        return email
    
    def clean_username(self):
        """Ensure username meets requirements."""
        username = self.cleaned_data.get('username')
        if username and len(username) < 3:
            raise ValidationError(_("Username must be at least 3 characters long."))
        return username


class CaptchaLoginForm(AuthenticationForm):
    """Login form with optional reCAPTCHA (enabled in production)."""
    
    username = forms.CharField(
        label=_("Username or Email"),
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('Username or Email'),
            'autofocus': True,
            'autocomplete': 'username'
        })
    )
    
    password = forms.CharField(
        label=_("Password"),
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': _('Password'),
            'autocomplete': 'current-password'
        })
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Add reCAPTCHA in production only
        if not settings.DEBUG and RECAPTCHA_AVAILABLE:
            self.fields['captcha'] = ReCaptchaField(
                widget=ReCaptchaV2Checkbox,
                label=_("Verification")
            )


# ==================== PROFILE FORMS ====================

class UserProfileForm(forms.ModelForm):
    """Form for editing user profile information."""
    
    script_preference = forms.ChoiceField(
        choices=UserProfile.ScriptChoices.choices,
        widget=forms.RadioSelect(attrs={
            'class': 'form-check-input'
        }),
        label=_("Preferred Script")
    )
    
    bio = forms.CharField(
        required=False,
        label=_("Biography"),
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 5,
            'placeholder': _('Tell us about yourself...'),
            'maxlength': 1000
        }),
        help_text=_("Maximum 1000 characters")
    )
    
    date_of_birth = forms.DateField(
        required=False,
        label=_("Date of Birth"),
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        help_text=_("Your date of birth (not shown publicly unless you enable it)")
    )
    
    country = forms.CharField(
        required=False,
        max_length=50,
        label=_("Country"),
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('Country'),
            'autocomplete': 'country-name'
        })
    )

    class Meta:
        model = UserProfile
        fields = [
            'bio',
            'profile_image',
            'date_of_birth',
            'country',
            'script_preference'
        ]
        widgets = {
            'profile_image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
        }
        labels = {
            'profile_image': _('Profile Picture'),
        }

    def clean_profile_image(self):
        """Validate profile image size and type."""
        image = self.cleaned_data.get('profile_image')
        if image:
            # Check file size (5MB limit)
            max_size = 5 * 1024 * 1024  # 5MB
            if image.size > max_size:
                raise forms.ValidationError(
                    _("Image file size exceeds 5MB. Please upload a smaller image.")
                )
            
            # Check file type
            if hasattr(image, 'content_type'):
                allowed_types = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/webp']
                if image.content_type not in allowed_types:
                    raise forms.ValidationError(
                        _("File must be an image (JPEG, PNG, GIF, or WebP).")
                    )
        return image
    
    def clean_bio(self):
        """Validate bio length."""
        bio = self.cleaned_data.get('bio', '')
        if len(bio) > 1000:
            raise forms.ValidationError(
                _("Biography cannot exceed 1000 characters.")
            )
        return bio


class AdminUserProfileForm(forms.ModelForm):
    """Admin form for profile editing with all fields including gamification."""
    
    script_preference = forms.ChoiceField(
        choices=UserProfile.ScriptChoices.choices,
        widget=forms.RadioSelect,
        label=_("Preferred Script")
    )
    
    class Meta:
        model = UserProfile
        fields = [
            'bio',
            'profile_image',
            'date_of_birth',
            'country',
            'badges',
            'points',
            'mentor_verified',
            'email_verified',
            'script_preference',
            'is_profile_public',
        ]
        widgets = {
            'badges': forms.CheckboxSelectMultiple(),
            'bio': forms.Textarea(attrs={'rows': 5}),
        }


# ==================== ACCOUNT MANAGEMENT FORMS ====================

class EmailChangeForm(forms.Form):
    """Form to change user's email address."""
    
    new_email = forms.EmailField(
        label=_("New Email Address"),
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': _('Enter new email address'),
            'autocomplete': 'email'
        })
    )
    
    confirm_email = forms.EmailField(
        label=_("Confirm Email Address"),
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': _('Confirm new email address'),
            'autocomplete': 'email'
        })
    )
    
    password = forms.CharField(
        label=_("Current Password"),
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': _('Enter your password to confirm'),
            'autocomplete': 'current-password'
        }),
        help_text=_("Enter your current password to confirm this change")
    )
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
    
    def clean(self):
        """Validate email addresses match and password is correct."""
        cleaned_data = super().clean()
        new_email = cleaned_data.get('new_email')
        confirm_email = cleaned_data.get('confirm_email')
        password = cleaned_data.get('password')
        
        # Check if emails match
        if new_email and confirm_email and new_email != confirm_email:
            raise ValidationError(_("Email addresses do not match."))
        
        # Check if email is already in use
        if new_email and User.objects.filter(email=new_email).exists():
            raise ValidationError(_("This email address is already in use."))
        
        # Verify password
        if password and self.user:
            if not self.user.check_password(password):
                raise ValidationError(_("Incorrect password."))
        
        return cleaned_data


class DeleteAccountForm(forms.Form):
    """Form to confirm account deletion with password verification."""
    
    password = forms.CharField(
        label=_("Password"),
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': _('Enter your password to confirm'),
            'autocomplete': 'current-password'
        }),
        help_text=_("Enter your password to confirm account deletion")
    )
    
    confirmation = forms.CharField(
        label=_('Type "DELETE" to confirm'),
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('Type DELETE'),
            'autocomplete': 'off'
        }),
        help_text=_('To prevent accidental deletions, please type DELETE in all caps')
    )
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
    
    def clean_password(self):
        """Verify the password is correct."""
        password = self.cleaned_data.get('password')
        if password and self.user:
            if not self.user.check_password(password):
                raise ValidationError(_("Incorrect password."))
        return password
    
    def clean_confirmation(self):
        """Verify the user typed DELETE correctly."""
        confirmation = self.cleaned_data.get('confirmation')
        if confirmation != 'DELETE':
            raise ValidationError(
                _('You must type "DELETE" (all caps) to confirm account deletion.')
            )
        return confirmation


class CustomPasswordChangeForm(PasswordChangeForm):
    """Enhanced password change form with better styling."""
    
    old_password = forms.CharField(
        label=_("Current Password"),
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': _('Enter current password'),
            'autocomplete': 'current-password'
        })
    )
    
    new_password1 = forms.CharField(
        label=_("New Password"),
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': _('Enter new password'),
            'autocomplete': 'new-password'
        }),
        help_text=_("Your password must contain at least 8 characters and cannot be entirely numeric.")
    )
    
    new_password2 = forms.CharField(
        label=_("Confirm New Password"),
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': _('Confirm new password'),
            'autocomplete': 'new-password'
        })
    )


# ==================== PRIVACY & SETTINGS FORMS ====================

class PrivacySettingsForm(forms.ModelForm):
    """Form for managing privacy settings."""
    
    class Meta:
        model = UserProfile
        fields = [
            'is_profile_public',
            'show_email_publicly',
            'show_phone_publicly',
            'show_birthday',
            'show_location',
            'allow_search_engines'
        ]
        widgets = {
            'is_profile_public': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'show_email_publicly': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'show_phone_publicly': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'show_birthday': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'show_location': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'allow_search_engines': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        labels = {
            'is_profile_public': _('Make my profile public'),
            'show_email_publicly': _('Show my email address publicly'),
            'show_phone_publicly': _('Show my phone number publicly'),
            'show_birthday': _('Show my birthday'),
            'show_location': _('Show my location'),
            'allow_search_engines': _('Allow search engines to index my profile'),
        }
        help_texts = {
            'is_profile_public': _('If unchecked, only you can view your profile'),
            'show_email_publicly': _('Warning: This may lead to spam'),
            'show_phone_publicly': _('Warning: This may lead to unwanted calls'),
            'show_birthday': _('Your age will be visible to others'),
            'show_location': _('Your country/city will be visible to others'),
            'allow_search_engines': _('Your profile may appear in search results'),
        }


class ScriptPreferenceForm(forms.ModelForm):
    """Simple form for just changing script preference."""
    
    script_preference = forms.ChoiceField(
        choices=UserProfile.ScriptChoices.choices,
        widget=forms.RadioSelect(attrs={
            'class': 'form-check-input'
        }),
        label=_("Preferred Script")
    )
    
    class Meta:
        model = UserProfile
        fields = ['script_preference']
        labels = {
            'script_preference': _('Preferred Script'),
        }
        help_texts = {
            'script_preference': _('Choose your preferred writing script for the interface'),
        }



# user_profiles/forms_advanced.py
"""
Forms for Advanced Enterprise Features
=======================================
Forms for social auth, notifications, verification, messaging, etc.
"""
from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.core.validators import FileExtensionValidator

from .models import (
    UserVerification,
    Webhook,
    Organization,
    OrganizationMembership,
    DirectMessage,
)

User = get_user_model()


# ==================== USER VERIFICATION FORMS ====================

class VerificationSubmitForm(forms.ModelForm):
    """Form to submit verification documents."""
    
    accept_terms = forms.BooleanField(
        required=True,
        label=_("I certify that the information provided is accurate"),
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    
    class Meta:
        model = UserVerification
        fields = ['verification_type', 'document_front', 'document_back', 'selfie']
        widgets = {
            'verification_type': forms.Select(attrs={'class': 'form-control'}),
            'document_front': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*,.pdf'
            }),
            'document_back': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*,.pdf'
            }),
            'selfie': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
        }
        labels = {
            'verification_type': _('What would you like to verify?'),
            'document_front': _('Document (Front Side)'),
            'document_back': _('Document (Back Side - Optional)'),
            'selfie': _('Selfie with ID (Optional)'),
        }
        help_texts = {
            'document_front': _('Upload a clear photo of your document'),
            'document_back': _('Upload back side if applicable'),
            'selfie': _('Take a selfie holding your ID for enhanced verification'),
        }
    
    def clean_document_front(self):
        """Validate document file size and type."""
        doc = self.cleaned_data.get('document_front')
        if doc:
            if doc.size > 10 * 1024 * 1024:  # 10MB
                raise ValidationError(_("File size must be under 10MB"))
        return doc
    
    def clean_selfie(self):
        """Validate selfie file size."""
        selfie = self.cleaned_data.get('selfie')
        if selfie:
            if selfie.size > 5 * 1024 * 1024:  # 5MB
                raise ValidationError(_("File size must be under 5MB"))
        return selfie


class VerificationReviewForm(forms.ModelForm):
    """Form for admin to review verification."""
    
    class Meta:
        model = UserVerification
        fields = ['status', 'review_notes']
        widgets = {
            'status': forms.RadioSelect(attrs={'class': 'form-check-input'}),
            'review_notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': _('Add notes about this review...'),
            }),
        }
        labels = {
            'status': _('Review Decision'),
            'review_notes': _('Review Notes'),
        }


# ==================== WEBHOOK FORMS ====================

class WebhookCreateForm(forms.ModelForm):
    """Form to create a new webhook."""
    
    events = forms.MultipleChoiceField(
        choices=[
            ('user.created', _('User Created')),
            ('user.updated', _('User Updated')),
            ('user.deleted', _('User Deleted')),
            ('exam.completed', _('Exam Completed')),
            ('badge.earned', _('Badge Earned')),
            ('level.up', _('Level Up')),
            ('payment.success', _('Payment Success')),
            ('payment.failed', _('Payment Failed')),
        ],
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
        required=True,
        label=_("Events to Monitor"),
        help_text=_("Select which events should trigger this webhook")
    )
    
    class Meta:
        model = Webhook
        fields = ['name', 'url', 'events']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('My Webhook'),
            }),
            'url': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://example.com/webhook',
            }),
        }
        labels = {
            'name': _('Webhook Name'),
            'url': _('Webhook URL'),
        }
        help_texts = {
            'name': _('A descriptive name for this webhook'),
            'url': _('The URL that will receive webhook POST requests'),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
    
    def save(self, commit=True):
        """Generate secret and set user."""
        webhook = super().save(commit=False)
        webhook.user = self.user
        
        # Generate secret for signing
        import secrets
        webhook.secret = secrets.token_urlsafe(32)
        
        # Convert events to list
        webhook.events = self.cleaned_data['events']
        
        if commit:
            webhook.save()
        
        return webhook


# ==================== ORGANIZATION FORMS ====================

class OrganizationCreateForm(forms.ModelForm):
    """Form to create a new organization."""
    
    class Meta:
        model = Organization
        fields = ['name', 'slug', 'description', 'logo', 'website', 'max_members']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('My Organization'),
            }),
            'slug': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('my-organization'),
                'pattern': '[a-z0-9-]+',
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': _('Describe your organization...'),
            }),
            'logo': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*',
            }),
            'website': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://example.com',
            }),
            'max_members': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'max': '1000',
            }),
        }
        labels = {
            'name': _('Organization Name'),
            'slug': _('URL Slug'),
            'description': _('Description'),
            'logo': _('Logo'),
            'website': _('Website'),
            'max_members': _('Maximum Members'),
        }
        help_texts = {
            'slug': _('Lowercase letters, numbers, and hyphens only'),
            'max_members': _('Maximum number of members allowed'),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
    
    def clean_slug(self):
        """Validate slug is unique."""
        slug = self.cleaned_data.get('slug')
        if Organization.objects.filter(slug=slug).exists():
            raise ValidationError(_("This slug is already taken"))
        return slug
    
    def clean_logo(self):
        """Validate logo size."""
        logo = self.cleaned_data.get('logo')
        if logo and logo.size > 2 * 1024 * 1024:  # 2MB
            raise ValidationError(_("Logo must be under 2MB"))
        return logo
    
    def save(self, commit=True):
        """Set owner."""
        org = super().save(commit=False)
        org.owner = self.user
        
        if commit:
            org.save()
            # Create owner membership
            OrganizationMembership.objects.create(
                organization=org,
                user=self.user,
                role=OrganizationMembership.Role.OWNER
            )
        
        return org


class OrganizationUpdateForm(forms.ModelForm):
    """Form to update organization details."""
    
    class Meta:
        model = Organization
        fields = ['name', 'description', 'logo', 'website', 'max_members']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
            }),
            'logo': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*',
            }),
            'website': forms.URLInput(attrs={'class': 'form-control'}),
            'max_members': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
            }),
        }


class InviteMemberForm(forms.Form):
    """Form to invite a member to organization."""
    
    email_or_username = forms.CharField(
        max_length=255,
        label=_("Email or Username"),
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('user@example.com or username'),
        }),
        help_text=_("Enter the email or username of the person to invite")
    )
    
    role = forms.ChoiceField(
        choices=OrganizationMembership.Role.choices,
        initial=OrganizationMembership.Role.MEMBER,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        label=_("Role"),
        help_text=_("What role should this person have?")
    )
    
    message = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': _('Optional invitation message...'),
        }),
        label=_("Invitation Message (Optional)")
    )
    
    def __init__(self, *args, **kwargs):
        self.organization = kwargs.pop('organization', None)
        super().__init__(*args, **kwargs)
    
    def clean_email_or_username(self):
        """Validate user exists."""
        identifier = self.cleaned_data.get('email_or_username')
        
        try:
            # Try email first
            if '@' in identifier:
                user = User.objects.get(email=identifier)
            else:
                user = User.objects.get(username=identifier)
        except User.DoesNotExist:
            raise ValidationError(_("User not found"))
        
        # Check if already a member
        if self.organization and OrganizationMembership.objects.filter(
            organization=self.organization,
            user=user
        ).exists():
            raise ValidationError(_("This user is already a member"))
        
        return user  # Return user object
    
    def get_user(self):
        """Get the user object from cleaned data."""
        return self.cleaned_data.get('email_or_username')


# ==================== DIRECT MESSAGING FORMS ====================

class DirectMessageForm(forms.ModelForm):
    """Form to send a direct message."""
    
    recipient_username = forms.CharField(
        max_length=150,
        label=_("To"),
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('Username'),
            'autocomplete': 'off',
        }),
        help_text=_("Enter the username of the recipient")
    )
    
    class Meta:
        model = DirectMessage
        fields = ['subject', 'body', 'attachment']
        widgets = {
            'subject': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('Subject (optional)'),
            }),
            'body': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 6,
                'placeholder': _('Write your message...'),
            }),
            'attachment': forms.FileInput(attrs={
                'class': 'form-control',
            }),
        }
        labels = {
            'subject': _('Subject'),
            'body': _('Message'),
            'attachment': _('Attachment (optional)'),
        }
        help_texts = {
            'attachment': _('Max size: 10MB'),
        }
    
    def __init__(self, *args, **kwargs):
        self.sender = kwargs.pop('sender', None)
        self.reply_to = kwargs.pop('reply_to', None)
        super().__init__(*args, **kwargs)
        
        # If replying, pre-fill recipient
        if self.reply_to:
            self.fields['recipient_username'].initial = self.reply_to.sender.username
            self.fields['recipient_username'].widget.attrs['readonly'] = True
            self.fields['subject'].initial = f"Re: {self.reply_to.subject}"
    
    def clean_recipient_username(self):
        """Validate recipient exists."""
        username = self.cleaned_data.get('recipient_username')
        
        try:
            recipient = User.objects.get(username=username)
        except User.DoesNotExist:
            raise ValidationError(_("User not found"))
        
        # Can't send to yourself
        if self.sender and recipient == self.sender:
            raise ValidationError(_("You cannot send a message to yourself"))
        
        # Check if blocked
        from .models_extended import BlockedUser
        if BlockedUser.objects.filter(
            blocker=recipient,
            blocked=self.sender
        ).exists():
            raise ValidationError(_("You cannot send messages to this user"))
        
        return recipient  # Return user object
    
    def clean_attachment(self):
        """Validate attachment size."""
        attachment = self.cleaned_data.get('attachment')
        if attachment and attachment.size > 10 * 1024 * 1024:  # 10MB
            raise ValidationError(_("File size must be under 10MB"))
        return attachment
    
    def save(self, commit=True):
        """Set sender and recipient."""
        message = super().save(commit=False)
        message.sender = self.sender
        message.recipient = self.cleaned_data['recipient_username']
        
        # Set thread
        if self.reply_to:
            message.parent_message = self.reply_to
            message.thread_id = self.reply_to.thread_id or self.reply_to.id
        else:
            import uuid
            message.thread_id = uuid.uuid4()
        
        if commit:
            message.save()
            
            # Create notification for recipient
            from .models_advanced import Notification
            Notification.objects.create(
                user=message.recipient,
                type=Notification.Type.MESSAGE,
                title=_('New Message'),
                message=_('You have a new message from {sender}').format(
                    sender=message.sender.username
                ),
                action_url=f'/messages/{message.thread_id}/',
                action_text=_('View Message')
            )
        
        return message


class MessageReplyForm(forms.ModelForm):
    """Quick reply form for messages."""
    
    class Meta:
        model = DirectMessage
        fields = ['body', 'attachment']
        widgets = {
            'body': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': _('Write your reply...'),
            }),
            'attachment': forms.FileInput(attrs={
                'class': 'form-control',
            }),
        }
        labels = {
            'body': _('Reply'),
            'attachment': _('Attachment (optional)'),
        }


# ==================== NOTIFICATION PREFERENCES FORM ====================

class NotificationSettingsForm(forms.Form):
    """Form to manage notification settings."""
    
    # Email notifications
    email_badge_earned = forms.BooleanField(
        required=False,
        label=_("Badge Earned"),
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    email_level_up = forms.BooleanField(
        required=False,
        label=_("Level Up"),
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    email_new_follower = forms.BooleanField(
        required=False,
        label=_("New Follower"),
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    email_new_message = forms.BooleanField(
        required=False,
        label=_("New Direct Message"),
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    
    # In-app notifications
    inapp_all = forms.BooleanField(
        required=False,
        label=_("Enable In-App Notifications"),
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    
    # Browser notifications
    browser_all = forms.BooleanField(
        required=False,
        label=_("Enable Browser Notifications"),
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )


# ==================== BULK IMPORT FORM ====================

class BulkUserImportForm(forms.Form):
    """Form to import users in bulk."""
    
    csv_file = forms.FileField(
        label=_("CSV File"),
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': '.csv',
        }),
        help_text=_("Upload a CSV file with columns: username, email, first_name, last_name"),
        validators=[FileExtensionValidator(allowed_extensions=['csv'])]
    )
    
    send_welcome_email = forms.BooleanField(
        required=False,
        initial=True,
        label=_("Send welcome emails to imported users"),
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    
    default_role = forms.ChoiceField(
        choices=[
            ('student', _('Student')),
            ('candidate', _('Candidate')),
        ],
        initial='student',
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        label=_("Default Role for Imported Users")
    )
    
    def clean_csv_file(self):
        """Validate CSV file."""
        csv_file = self.cleaned_data.get('csv_file')
        
        if csv_file.size > 5 * 1024 * 1024:  # 5MB
            raise ValidationError(_("File size must be under 5MB"))
        
        # Try to read CSV to validate format
        try:
            import csv
            import io
            
            content = csv_file.read().decode('utf-8')
            csv_file.seek(0)  # Reset file pointer
            
            reader = csv.DictReader(io.StringIO(content))
            required_columns = ['username', 'email']
            
            if not all(col in reader.fieldnames for col in required_columns):
                raise ValidationError(
                    _("CSV must contain columns: username, email")
                )
        except Exception as e:
            raise ValidationError(
                _("Invalid CSV file: {error}").format(error=str(e))
            )
        
        return csv_file


""" 
# ==================== USER CREATION & AUTH FORMS ====================

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your email'
        })
    )
    first_name = forms.CharField(
        required=False,
        max_length=30,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'First name'
        })
    )
    last_name = forms.CharField(
        required=False,
        max_length=30,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Last name'
        })
    )
    captcha = ReCaptchaField(widget=ReCaptchaV2Checkbox)

    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'first_name', 'last_name', 'role', 'password1', 'password2')
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Choose a username'}),
            'role': forms.Select(attrs={'class': 'form-control'}),
        }

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise ValidationError("This email is already registered.")
        return email


class CaptchaLoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Username or Email',
            'autofocus': True
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Password'
        })
    )
    
    if not settings.DEBUG:
        captcha = ReCaptchaField(widget=ReCaptchaV2Checkbox)


# ==================== PROFILE FORMS - MATCHING YOUR MODEL ====================

class UserProfileForm(forms.ModelForm):
 

  
    script_preference = forms.ChoiceField(
        choices=UserProfile.SCRIPT_CHOICES,
        widget=RadioSelect,
        label="Preferred Script"
    )
    
    bio = forms.CharField(
        required=False,
        widget=Textarea(attrs={
            'class': 'form-control',
            'rows': 5,
            'placeholder': 'Tell us about yourself...'
        })
    )
    
    date_of_birth = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    country = forms.CharField(
        required=False,
        max_length=50,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Country'
        })
    )

    class Meta:
        model = UserProfile
        fields = [
            'bio',
            'profile_image',
            'date_of_birth',
            'country',
            'script_preference'
        ]
        widgets = {
            'profile_image': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def save(self, commit=True):
        profile = super().save(commit=False)
        profile.script_preference = self.cleaned_data['script_preference']
        if commit:
            profile.save()
        return profile

    def clean_profile_image(self):
        image = self.cleaned_data.get('profile_image')
        if image:
            # Check file size (5MB limit)
            if image.size > 5 * 1024 * 1024:
                raise forms.ValidationError("Image file size exceeds 5MB")
            # Check file type
            if hasattr(image, 'content_type') and not image.content_type.startswith('image/'):
                raise forms.ValidationError("File must be an image")
        return image


class CustomUserProfileForm(forms.ModelForm):
  
    script_preference = forms.ChoiceField(
        choices=UserProfile.SCRIPT_CHOICES,
        widget=RadioSelect,
        label="Preferred Script"
    )
    
    class Meta:
        model = UserProfile
        fields = [
            'bio',
            'profile_image',
            'date_of_birth',
            'country',
            'badges',
            'points',
            'mentor_verified',
            'script_preference'
        ]


# ==================== ACCOUNT MANAGEMENT FORMS ====================

class EmailChangeForm(forms.Form):

    new_email = forms.EmailField(
        label="New Email Address",
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter new email address'
        })
    )
    confirm_email = forms.EmailField(
        label="Confirm Email Address",
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirm new email address'
        })
    )
    password = forms.CharField(
        label="Current Password",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your password to confirm'
        })
    )
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
    
    def clean(self):
        cleaned_data = super().clean()
        new_email = cleaned_data.get('new_email')
        confirm_email = cleaned_data.get('confirm_email')
        password = cleaned_data.get('password')
        
        # Check if emails match
        if new_email and confirm_email and new_email != confirm_email:
            raise ValidationError("Email addresses do not match.")
        
        # Check if email is already in use
        if new_email and User.objects.filter(email=new_email).exists():
            raise ValidationError("This email is already in use.")
        
        # Verify password
        if password and self.user:
            if not self.user.check_password(password):
                raise ValidationError("Incorrect password.")
        
        return cleaned_data


class DeleteAccountForm(forms.Form):

    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your password to confirm'
        })
    )
    confirmation = forms.CharField(
        label='Type "DELETE" to confirm',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Type DELETE'
        })
    )
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
    
    def clean_password(self):
        password = self.cleaned_data.get('password')
        if password and self.user:
            if not self.user.check_password(password):
                raise ValidationError("Incorrect password.")
        return password
    
    def clean_confirmation(self):
        confirmation = self.cleaned_data.get('confirmation')
        if confirmation != 'DELETE':
            raise ValidationError('You must type "DELETE" to confirm account deletion.')
        return confirmation


class PasswordChangeFormWithOld(PasswordChangeForm):
 
    old_password = forms.CharField(
        label="Current Password",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter current password'
        })
    )
    new_password1 = forms.CharField(
        label="New Password",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter new password'
        })
    )
    new_password2 = forms.CharField(
        label="Confirm New Password",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirm new password'
        })
    )

# ==================== PRIVACY & SETTINGS FORMS ====================

class PrivacySettingsForm(forms.ModelForm):

    class Meta:
        model = UserProfile
        fields = [
            'is_profile_public',
            'show_email_publicly',
            'show_phone_publicly',
            'show_birthday',
            'show_location',
            'allow_search_engines'
        ]
        widgets = {
            'is_profile_public': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'show_email_publicly': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'show_phone_publicly': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'show_birthday': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'show_location': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'allow_search_engines': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class NotificationSettingsForm(forms.ModelForm):
   
    class Meta:
        model = UserProfile
        fields = [
            'email_notifications',
            'push_notifications',
            'sms_notifications',
            'marketing_emails'
        ]
        widgets = {
            'email_notifications': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'push_notifications': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'sms_notifications': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'marketing_emails': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class ThemePreferenceForm(forms.ModelForm):

    class Meta:
        model = UserProfile
        fields = ['theme', 'language']
        widgets = {
            'theme': forms.RadioSelect(attrs={'class': 'form-check-input'}),
            'language': forms.Select(attrs={'class': 'form-control'}),
        } """