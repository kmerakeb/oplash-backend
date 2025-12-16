#quiz_app/user_profiles/models.py
# user_profiles/models.py
"""
User Profile Models
==================
Contains all models related to user profiles, badges, and activities.
"""
import uuid
from django.db import models
from django.conf import settings
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils.translation import gettext_lazy as _
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.urls import reverse
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from datetime import timedelta
import secrets
from django.core.validators import URLValidator
from django.contrib.postgres.fields import ArrayField
import json
# ==================== CUSTOM USER MANAGER ====================
from .validators import (
    validate_username,
    validate_bio,
    validate_profile_image,
    validate_email_domain,
    validate_phone_number,
    PasswordStrengthValidator
)

class CustomUserManager(BaseUserManager):
    """Custom user manager for CustomUser model."""
    
    def create_user(self, username, email=None, password=None, **extra_fields):
        """Create and save a regular user with the given username, email, and password."""
        if not username:
            raise ValueError(_('The Username field is required'))
        if not email:
            raise ValueError(_('The Email field is required'))
        
        email = self.normalize_email(email)
        user = self.model(username=username, email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        """Create and save a superuser with the given username, email, and password."""
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError(_('Superuser must have is_staff=True.'))
        if extra_fields.get('is_superuser') is not True:
            raise ValueError(_('Superuser must have is_superuser=True.'))

        return self.create_user(username, email, password, **extra_fields)

# ==================== CUSTOM USER MODEL ====================
class CustomUser(AbstractUser):
    """Extended user model with role-based access."""
    
    class RoleChoices(models.TextChoices):
        GUEST = 'guest', _('Guest')
        CANDIDATE = 'candidate', _('Candidate')
        MENTOR = 'mentor', _('Mentor')
        ADMIN = 'admin', _('Admin')
    
    # Core fields
    uuid = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True,
        db_index=True,
        help_text=_("Unique identifier for the user")
    )
    role = models.CharField(
        max_length=20,
        choices=RoleChoices.choices,
        default=RoleChoices.CANDIDATE,
        db_index=True,
        help_text=_("User role determining access level")
    )

    username = models.CharField(
        max_length=150,
        unique=True,
        validators=[validate_username],  # ADD THIS
        help_text=_("Required. 150 characters or fewer. Letters, digits, underscore and hyphen only."),
        error_messages={
            'unique': _("A user with that username already exists."),
        },
    )
    
    email = models.EmailField(
        _('email address'),
        unique=True,
        validators=[validate_email_domain],  # ADD THIS
        error_messages={
            'unique': _("A user with that email already exists."),
        },
    )
    
    objects = CustomUserManager()

    class Meta:
        verbose_name = _('User')
        verbose_name_plural = _('Users')
        ordering = ['-date_joined']
        indexes = [
            models.Index(fields=['email'], name='user_email_idx'),
            models.Index(fields=['username'], name='user_username_idx'),
            models.Index(fields=['role'], name='user_role_idx'),
            models.Index(fields=['-date_joined'], name='user_date_joined_idx'),
        ]

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

    @property
    def is_candidate(self):
        """Check if user is a candidate."""
        return self.role == self.RoleChoices.CANDIDATE

    @property
    def is_mentor(self):
        """Check if user is a mentor."""
        return self.role == self.RoleChoices.MENTOR
    
    @property
    def is_guest(self):
        """Check if user is a guest."""
        return self.role == self.RoleChoices.GUEST
    
    @property
    def is_admin_role(self):
        """Check if user has admin role."""
        return self.role == self.RoleChoices.ADMIN

    def get_full_name(self):
        """Return the first_name plus the last_name, with a space in between."""
        full_name = f"{self.first_name} {self.last_name}".strip()
        return full_name or self.username

# ==================== USER PROFILE MODEL ====================
class UserProfile(models.Model):
    """Extended profile information for users."""
    
    class ScriptChoices(models.TextChoices):
        TIFINAGH = 'tifinagh', _('Tifinagh')
        KABYLE = 'kabyle', _('Kabyle (Latin)')
    
    # Core identification
    uuid = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True,
        db_index=True,
        help_text=_("Unique identifier for the profile")
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='userprofile',
        help_text=_("Associated user account")
    )
    
    # Personal information
    bio = models.TextField(
        blank=True,
        validators=[validate_bio],  # ADD THIS
        verbose_name=_("Biography"),
        help_text=_("Tell others about yourself (max 1000 characters)")
    )
    
    profile_image = models.ImageField(
        upload_to='profiles/%Y/%m/',
        blank=True,
        null=True,
        validators=[validate_profile_image],  # ADD THIS
        verbose_name=_("Profile Image"),
        help_text=_("Upload your profile picture (max 5MB)")
    )
    
    phone_number = models.CharField(
        max_length=20,
        blank=True,
        validators=[validate_phone_number],
        verbose_name=_("Phone Number"),
        help_text=_("Optional phone number")
    )
    date_of_birth = models.DateField(
        blank=True,
        null=True,
        verbose_name=_("Date of Birth"),
        help_text=_("Your date of birth")
    )
    country = models.CharField(
        max_length=50,
        blank=True,
        verbose_name=_("Country"),
        help_text=_("Your country of residence")
    )
    
    # Preferences
    script_preference = models.CharField(
        max_length=20,
        choices=ScriptChoices.choices,
        default=ScriptChoices.KABYLE,
        verbose_name=_("Preferred Script"),
        help_text=_("Your preferred writing script")
    )
    
    # Gamification
    points = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name=_("Points"),
        help_text=_("Total points earned")
    )
    badges = models.ManyToManyField(
        'Badge',
        blank=True,
        related_name='user_profiles',
        verbose_name=_("Badges"),
        help_text=_("Badges earned by the user")
    )
    
    # Verification status
    email_verified = models.BooleanField(
        default=False,
        verbose_name=_("Email Verified"),
        help_text=_("Whether the user's email has been verified")
    )
    mentor_verified = models.BooleanField(
        default=False,
        verbose_name=_("Mentor Verified"),
        help_text=_("Whether the user is a verified mentor")
    )
    
    # Social features
    followers = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='following',
        blank=True,
        verbose_name=_("Followers"),
        help_text=_("Users following this profile")
    )
    
    # Privacy settings
    is_profile_public = models.BooleanField(
        default=True,
        verbose_name=_("Public Profile"),
        help_text=_("Make your profile visible to others")
    )
    show_email_publicly = models.BooleanField(
        default=False,
        verbose_name=_("Show Email Publicly"),
        help_text=_("Display your email on your public profile")
    )
    show_phone_publicly = models.BooleanField(
        default=False,
        verbose_name=_("Show Phone Publicly"),
        help_text=_("Display your phone number on your public profile")
    )
    show_birthday = models.BooleanField(
        default=False,
        verbose_name=_("Show Birthday"),
        help_text=_("Display your birthday on your public profile")
    )
    show_location = models.BooleanField(
        default=False,
        verbose_name=_("Show Location"),
        help_text=_("Display your location on your public profile")
    )
    allow_search_engines = models.BooleanField(
        default=False,
        verbose_name=_("Allow Search Engines"),
        help_text=_("Allow search engines to index your profile")
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Created At")
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Updated At")
    )

    class Meta:
        verbose_name = _('User Profile')
        verbose_name_plural = _('User Profiles')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user'], name='profile_user_idx'),
            models.Index(fields=['email_verified'], name='profile_email_verified_idx'),
            models.Index(fields=['mentor_verified'], name='profile_mentor_verified_idx'),
            models.Index(fields=['-points'], name='profile_points_idx'),
            models.Index(fields=['-created_at'], name='profile_created_idx'),
        ]

    def __str__(self):
        return f"{self.user.username}'s profile"

    def get_absolute_url(self):
        """Return the URL for this profile."""
        return reverse('user_profiles:public_profile', kwargs={'username': self.user.username})

    def full_name(self):
        """Return full name or username."""
        if self.user.first_name and self.user.last_name:
            return f"{self.user.first_name} {self.user.last_name}"
        return self.user.username
    
    def get_following(self):
        """Get list of users this profile is following."""
        return CustomUser.objects.filter(userprofile__followers=self.user)
   
    def toggle_follow(self, user):
        """
        Toggle follow/unfollow for a user.
        Returns True if now following, False if unfollowed, None if same user.
        """
        if user == self.user:
            return None  # Can't follow yourself
        
        if user in self.followers.all():
            self.followers.remove(user)
            return False
        else:
            self.followers.add(user)
            return True

    @property
    def followers_count(self):
        """Return count of followers."""
        return self.followers.count()

    @property
    def following_count(self):
        """Return count of users being followed."""
        return self.user.following.count()
    
    @property
    def badge_count(self):
        """Return count of badges earned."""
        return self.badges.count()

# ==================== BADGE MODEL ====================
class Badge(models.Model):
    """Badges that can be awarded to users for achievements."""
    
    class BadgeType(models.TextChoices):
        TOPIC = 'topic', _('Topic')
        EXAM = 'exam', _('Exam')
        CHALLENGE = 'challenge', _('Challenge')
        STREAK = 'streak', _('Streak')
        SOCIAL = 'social', _('Social')
        SPECIAL = 'special', _('Special')
    
    # Core identification
    uuid = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True,
        db_index=True,
        help_text=_("Unique identifier for the badge")
    )
    
    # Basic information
    badge_type = models.CharField(
        max_length=20,
        choices=BadgeType.choices,
        default=BadgeType.TOPIC,
        db_index=True,
        verbose_name=_("Badge Type"),
        help_text=_("Type of achievement this badge represents")
    )
    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name=_("Name"),
        help_text=_("Name of the badge")
    )
    description = models.TextField(
        blank=True,
        verbose_name=_("Description"),
        help_text=_("Description of how to earn this badge")
    )
    icon = models.ImageField(
        upload_to='badges/',
        blank=True,
        null=True,
        verbose_name=_("Icon"),
        help_text=_("Badge icon image")
    )
    
    # Basic requirements
    required_min_score = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name=_("Required Minimum Score"),
        help_text=_("Minimum score required (0-100)")
    )
    required_attempts = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        verbose_name=_("Required Attempts"),
        help_text=_("Minimum number of attempts required")
    )
    
    # Learning criteria
    min_topics_completed = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        verbose_name=_("Min Topics Completed"),
        help_text=_("Minimum topics that need to be completed")
    )
    min_subcategories_completed = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        verbose_name=_("Min Subcategories Completed"),
        help_text=_("Minimum subcategories that need to be completed")
    )
    
    # Categorization
    category = models.ForeignKey(
        'quiz_core.Category',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='badges',
        verbose_name=_("Category"),
        help_text=_("Category associated with this badge")
    )
    
    # Exam-based logic
    min_score_percent = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)],
        verbose_name=_("Min Score Percentage"),
        help_text=_("Minimum score percentage required (0-100)")
    )
    min_exams_required = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        verbose_name=_("Min Exams Required"),
        help_text=_("Minimum number of exams that need to be passed")
    )
    
    # Specific linked objects
    specific_exam = models.ForeignKey(
        'exam_management.Exam',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='badges',
        verbose_name=_("Specific Exam"),
        help_text=_("Badge is awarded for a specific exam")
    )
    specific_topic = models.ForeignKey(
        'quiz_core.Topic',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='single_topic_badges',
        verbose_name=_("Specific Topic"),
        help_text=_("Badge is awarded for a specific topic")
    )
    specific_topics = models.ManyToManyField(
        'quiz_core.Topic',
        blank=True,
        related_name='multi_topic_badges',
        verbose_name=_("Specific Topics"),
        help_text=_("Badge is awarded when ALL of these topics are completed")
    )
    
    # Status
    is_active = models.BooleanField(
        default=True,
        db_index=True,
        verbose_name=_("Is Active"),
        help_text=_("Whether this badge can be earned")
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        default=timezone.now,
        editable=False,
        verbose_name=_("Created At")
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Updated At")
    )

    class Meta:
        verbose_name = _('Badge')
        verbose_name_plural = _('Badges')
        ordering = ['-created_at', 'name']
        indexes = [
            models.Index(fields=['badge_type'], name='badge_type_idx'),
            models.Index(fields=['is_active'], name='badge_active_idx'),
            models.Index(fields=['-created_at'], name='badge_created_idx'),
            models.Index(fields=['name'], name='badge_name_idx'),
        ]

    def __str__(self):
        return f"{self.name} ({self.get_badge_type_display()})"

    def get_absolute_url(self):
        """Return the URL for this badge."""
        return reverse('user_profiles:badge_detail', kwargs={'uuid': self.uuid})
    
    def award_to_user(self, user):
        """
        Award this badge to a user if they don't already have it.
        Returns True if awarded, False if already had it.
        """
        try:
            profile = user.userprofile
            if not profile.badges.filter(id=self.id).exists():
                profile.badges.add(self)
                return True
        except UserProfile.DoesNotExist:
            pass
        return False

# ==================== ACTIVITY MODEL ====================
class Activity(models.Model):
    """Track user activities across the platform."""
    
    class ActivityType(models.TextChoices):
        EXAM = 'exam', _('Exam')
        ARTICLE = 'article', _('Article')
        TRAINING = 'training', _('Training')
        BADGE = 'badge', _('Badge')
        PROFILE = 'profile', _('Profile')
        DISCUSSION = 'discussion', _('Discussion')
        ACHIEVEMENT = 'achievement', _('Achievement')
    
    # Core identification
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    # Activity details
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='user_activities',
        verbose_name=_("User"),
        help_text=_("User who performed the activity")
    )
    activity_type = models.CharField(
        max_length=50,
        choices=ActivityType.choices,
        db_index=True,
        verbose_name=_("Activity Type"),
        help_text=_("Type of activity performed")
    )
    description = models.CharField(
        max_length=255,
        verbose_name=_("Description"),
        help_text=_("Description of the activity")
    )

    category = models.ForeignKey(
        'quiz_core.Category',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='activities',
        verbose_name=_("Category"),
        help_text=_("Related category")
    )
    
    # Timestamp
    timestamp = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name=_("Timestamp")
    )
    points_earned = models.IntegerField(
        default=0,
        verbose_name=_("Points Earned")
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name=_("Created At")
    )
    class Meta:
        verbose_name = _('Activity')
        verbose_name_plural = _('Activities')
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', '-timestamp'], name='activity_user_time_idx'),
            models.Index(fields=['activity_type', '-timestamp'], name='activity_type_time_idx'),
            models.Index(fields=['-timestamp'], name='activity_timestamp_idx'),
        ]

    def __str__(self):
        return f"{self.user.username}: {self.description}"

# ==================== SIGNALS ====================
@receiver(post_save, sender=CustomUser)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    """
    Automatically create a UserProfile when a CustomUser is created.
    Update the profile when the user is saved.
    """
    if created:
        UserProfile.objects.create(user=instance)
    else:
        # Only save if profile exists (prevents recursion)
        if hasattr(instance, 'userprofile'):
            instance.userprofile.save()

# ==================== USER SESSION MANAGEMENT ====================
class UserSession(models.Model):
    """Track active user sessions for security management."""
    
    class DeviceType(models.TextChoices):
        DESKTOP = 'desktop', _('Desktop')
        MOBILE = 'mobile', _('Mobile')
        TABLET = 'tablet', _('Tablet')
        UNKNOWN = 'unknown', _('Unknown')
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sessions',
        verbose_name=_("User")
    )
    session_key = models.CharField(
        max_length=40,
        db_index=True,
        verbose_name=_("Session Key")
    )
    
    # Device information
    ip_address = models.GenericIPAddressField(
        verbose_name=_("IP Address")
    )
    user_agent = models.TextField(
        verbose_name=_("User Agent")
    )
    device_type = models.CharField(
        max_length=20,
        choices=DeviceType.choices,
        default=DeviceType.UNKNOWN,
        verbose_name=_("Device Type")
    )
    browser = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_("Browser")
    )
    operating_system = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_("Operating System")
    )
    
    # Location (optional)
    country = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_("Country")
    )
    city = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_("City")
    )
    
    # Session status
    is_current = models.BooleanField(
        default=False,
        verbose_name=_("Is Current Session")
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Created At")
    )
    last_activity = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Last Activity")
    )
    expires_at = models.DateTimeField(
        verbose_name=_("Expires At")
    )
    
    session_fingerprint = models.CharField(
        max_length=64,
        blank=True,
        verbose_name=_("Session Fingerprint"),
        help_text=_("Hash of browser fingerprint for additional security")
    )
    
    class Meta:
        verbose_name = _('User Session')
        verbose_name_plural = _('User Sessions')
        ordering = ['-last_activity']
        indexes = [
            models.Index(fields=['user', '-last_activity'], name='session_user_activity_idx'),
            models.Index(fields=['session_key'], name='session_key_idx'),
            models.Index(fields=['-expires_at'], name='session_expires_idx'),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.device_type} - {self.ip_address}"
    
    
    def create_fingerprint(self, user_agent, ip_address):
        """Create session fingerprint from user agent and IP"""
        import hashlib
        data = f"{user_agent}:{ip_address}"
        return hashlib.sha256(data.encode()).hexdigest()
    
    def verify_fingerprint(self, user_agent, ip_address):
        """Verify session fingerprint matches"""
        expected = self.create_fingerprint(user_agent, ip_address)
        return self.session_fingerprint == expected
    
    def is_expired(self):
        """Check if session is expired."""
        return timezone.now() > self.expires_at
    
    @property
    def is_active(self):
        """Check if session is active (not expired and recent activity)."""
        if self.is_expired():
            return False
        # Consider active if activity within last 30 minutes
        return self.last_activity > timezone.now() - timedelta(minutes=30)

# ==================== LOGIN HISTORY ====================
class LoginAttempt(models.Model):
    """Track login attempts for security monitoring."""
    
    class Status(models.TextChoices):
        SUCCESS = 'success', _('Success')
        FAILED = 'failed', _('Failed')
        BLOCKED = 'blocked', _('Blocked')
        SUSPICIOUS = 'suspicious', _('Suspicious')
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='login_attempts',
        null=True,
        blank=True,
        verbose_name=_("User")
    )
    username = models.CharField(
        max_length=150,
        db_index=True,
        verbose_name=_("Username Attempted")
    )
    
    # Attempt details
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        db_index=True,
        verbose_name=_("Status")
    )
    ip_address = models.GenericIPAddressField(
        verbose_name=_("IP Address")
    )
    user_agent = models.TextField(
        verbose_name=_("User Agent")
    )
    
    # Location
    country = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_("Country")
    )
    city = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_("City")
    )
    
    # Additional info
    failure_reason = models.CharField(
        max_length=255,
        blank=True,
        verbose_name=_("Failure Reason")
    )
    is_suspicious = models.BooleanField(
        default=False,
        db_index=True,
        verbose_name=_("Is Suspicious")
    )
    
    # Timestamp
    timestamp = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name=_("Timestamp")
    )

    class Meta:
        verbose_name = _('Login Attempt')
        verbose_name_plural = _('Login Attempts')
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['username', '-timestamp'], name='login_username_time_idx'),
            models.Index(fields=['ip_address', '-timestamp'], name='login_ip_time_idx'),
            models.Index(fields=['status', '-timestamp'], name='login_status_time_idx'),
            models.Index(fields=['-timestamp'], name='login_timestamp_idx'),
        ]

    def __str__(self):
        return f"{self.username} - {self.status} - {self.timestamp}"

# ==================== TWO-FACTOR AUTHENTICATION ====================
class TwoFactorAuth(models.Model):
    """Two-factor authentication settings for users."""
    
    class Method(models.TextChoices):
        TOTP = 'totp', _('Authenticator App (TOTP)')
        SMS = 'sms', _('SMS')
        EMAIL = 'email', _('Email')
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='two_factor_auth',
        verbose_name=_("User")
    )
    
    # 2FA settings
    is_enabled = models.BooleanField(
        default=False,
        verbose_name=_("Is Enabled")
    )
    method = models.CharField(
        max_length=20,
        choices=Method.choices,
        default=Method.TOTP,
        verbose_name=_("Method")
    )
    
    # TOTP (Time-based One-Time Password)
    secret_key = models.CharField(
        max_length=32,
        blank=True,
        verbose_name=_("Secret Key")
    )
    
    # Backup codes
    backup_codes = models.JSONField(
        default=list,
        verbose_name=_("Backup Codes"),
        help_text=_("List of one-time backup codes")
    )
    
    # Timestamps
    enabled_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Enabled At")
    )
    last_used = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Last Used")
    )

    class Meta:
        verbose_name = _('Two-Factor Authentication')
        verbose_name_plural = _('Two-Factor Authentication')

    def __str__(self):
        status = "Enabled" if self.is_enabled else "Disabled"
        return f"{self.user.username} - 2FA {status}"
    
    def generate_backup_codes(self, count=10):
        """Generate backup codes for 2FA."""
        import secrets
        codes = []
        for _ in range(count):
            code = '-'.join([
                secrets.token_hex(2).upper() 
                for _ in range(4)
            ])
            codes.append(code)
        self.backup_codes = codes
        return codes
    
    def use_backup_code(self, code):
        """Use a backup code (one-time use)."""
        if code in self.backup_codes:
            self.backup_codes.remove(code)
            self.save()
            return True
        return False

# ==================== USER PREFERENCES ====================
class UserPreference(models.Model):
    """User preferences for personalization."""
    
    class Theme(models.TextChoices):
        LIGHT = 'light', _('Light')
        DARK = 'dark', _('Dark')
        AUTO = 'auto', _('Auto (System)')
    
    class Language(models.TextChoices):
        EN = 'en', _('English')
        FR = 'fr', _('French')
        ES = 'es', _('Spanish')
        AR = 'ar', _('Arabic')
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='preferences',
        verbose_name=_("User")
    )
    
    # Display preferences
    theme = models.CharField(
        max_length=20,
        choices=Theme.choices,
        default=Theme.LIGHT,
        verbose_name=_("Theme")
    )
    language = models.CharField(
        max_length=10,
        choices=Language.choices,
        default=Language.EN,
        verbose_name=_("Language")
    )
    timezone = models.CharField(
        max_length=50,
        default='UTC',
        verbose_name=_("Timezone")
    )
    
    # Notification preferences
    email_notifications = models.BooleanField(
        default=True,
        verbose_name=_("Email Notifications")
    )
    push_notifications = models.BooleanField(
        default=True,
        verbose_name=_("Push Notifications")
    )
    sms_notifications = models.BooleanField(
        default=False,
        verbose_name=_("SMS Notifications")
    )
    marketing_emails = models.BooleanField(
        default=False,
        verbose_name=_("Marketing Emails")
    )
    
    # Email notification frequency
    email_digest = models.CharField(
        max_length=20,
        choices=[
            ('instant', _('Instant')),
            ('daily', _('Daily Digest')),
            ('weekly', _('Weekly Digest')),
            ('never', _('Never')),
        ],
        default='instant',
        verbose_name=_("Email Digest")
    )
    
    # Content preferences
    items_per_page = models.PositiveIntegerField(
        default=20,
        validators=[MinValueValidator(10), MaxValueValidator(100)],
        verbose_name=_("Items Per Page")
    )
    show_profile_tips = models.BooleanField(
        default=True,
        verbose_name=_("Show Profile Tips")
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Created At")
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Updated At")
    )

    class Meta:
        verbose_name = _('User Preference')
        verbose_name_plural = _('User Preferences')

    def __str__(self):
        return f"{self.user.username} - Preferences"

# ==================== ACHIEVEMENT SYSTEM ====================
class UserLevel(models.Model):
    """User level/tier system based on points and activity."""
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='level',
        verbose_name=_("User")
    )
    
    # Level information
    level = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(100)],
        verbose_name=_("Level")
    )
    experience_points = models.PositiveIntegerField(
        default=0,
        verbose_name=_("Experience Points (XP)")
    )
    
    # Streaks
    current_streak = models.PositiveIntegerField(
        default=0,
        verbose_name=_("Current Login Streak (days)")
    )
    longest_streak = models.PositiveIntegerField(
        default=0,
        verbose_name=_("Longest Login Streak (days)")
    )
    last_activity_date = models.DateField(
        null=True,
        blank=True,
        verbose_name=_("Last Activity Date")
    )
    
    # Achievements
    total_achievements = models.PositiveIntegerField(
        default=0,
        verbose_name=_("Total Achievements")
    )
    
    # Tier/Rank
    tier = models.CharField(
        max_length=20,
        choices=[
            ('bronze', _('Bronze')),
            ('silver', _('Silver')),
            ('gold', _('Gold')),
            ('platinum', _('Platinum')),
            ('diamond', _('Diamond')),
            ('legend', _('Legend')),
        ],
        default='bronze',
        verbose_name=_("Tier")
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Created At")
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Updated At")
    )

    class Meta:
        verbose_name = _('User Level')
        verbose_name_plural = _('User Levels')
        ordering = ['-level', '-experience_points']
        indexes = [
            models.Index(fields=['-level', '-experience_points'], name='level_rank_idx'),
            models.Index(fields=['-current_streak'], name='level_streak_idx'),
        ]

    def __str__(self):
        return f"{self.user.username} - Level {self.level} ({self.tier})"
    
    def add_xp(self, points):
        """Add experience points and check for level up."""
        self.experience_points += points
        
        # Level up calculation (100 XP per level)
        new_level = (self.experience_points // 100) + 1
        if new_level > self.level:
            self.level = new_level
            self.update_tier()
        
        self.save()
        return self.level
    
    def update_tier(self):
        """Update tier based on level."""
        if self.level >= 50:
            self.tier = 'legend'
        elif self.level >= 40:
            self.tier = 'diamond'
        elif self.level >= 30:
            self.tier = 'platinum'
        elif self.level >= 20:
            self.tier = 'gold'
        elif self.level >= 10:
            self.tier = 'silver'
        else:
            self.tier = 'bronze'
    
    def update_streak(self):
        """Update login streak."""
        today = timezone.now().date()
        
        if self.last_activity_date:
            days_diff = (today - self.last_activity_date).days
            
            if days_diff == 1:
                # Consecutive day
                self.current_streak += 1
            elif days_diff > 1:
                # Streak broken
                self.current_streak = 1
            # If days_diff == 0, same day, no change
        else:
            # First activity
            self.current_streak = 1
        
        # Update longest streak
        if self.current_streak > self.longest_streak:
            self.longest_streak = self.current_streak
        
        self.last_activity_date = today
        self.save()

# ==================== API TOKEN ====================
class APIToken(models.Model):
    """Personal API tokens for programmatic access."""
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='api_tokens',
        verbose_name=_("User")
    )
    
    # Token details
    name = models.CharField(
        max_length=100,
        verbose_name=_("Token Name"),
        help_text=_("Descriptive name for this token")
    )
    key = models.CharField(
        max_length=128,
        unique=True,
        db_index=True,
        verbose_name=_("Token Key")
    )
    
    # ADD KEY HASH for verification without storing plain key
    key_hash = models.CharField(
        max_length=128,
        unique=True,
        verbose_name=_("Key Hash"),
        help_text=_("SHA-256 hash of the key")
    )
    last_used_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Last Used At")
    )   
    rate_limit = models.PositiveIntegerField(
        default=1000,
        verbose_name=_("Rate Limit"),
        help_text=_("Maximum requests per hour")
    )
    # Permissions
    scopes = models.JSONField(
        default=list,
        verbose_name=_("Scopes"),
        help_text=_("List of permission scopes for this token")
    )
    
    # Status
    is_active = models.BooleanField(
        default=True,
        db_index=True,
        verbose_name=_("Is Active")
    )
    
    # Usage tracking
    last_used = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Last Used")
    )
    usage_count = models.PositiveIntegerField(
        default=0,
        verbose_name=_("Usage Count")
    )
    
    # Expiration
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Expires At")
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Created At")
    )

    class Meta:
        verbose_name = _('API Token')
        verbose_name_plural = _('API Tokens')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['key'], name='api_token_key_idx'),
            models.Index(fields=['user', '-created_at'], name='api_token_user_idx'),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.name}"
    
    @staticmethod
    def generate_key():
        """Generate a cryptographically secure token key."""
        import secrets
        return secrets.token_urlsafe(64)  # Increased from 48 to 64
    
    def set_key(self, raw_key):
        """Hash and store the key"""
        import hashlib
        self.key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
        self.key = raw_key  # Store once for user to copy
    
    def verify_key(self, raw_key):
        """Verify a key against the stored hash"""
        import hashlib
        key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
        return key_hash == self.key_hash
    
    def save(self, *args, **kwargs):
        if not self.key:
            raw_key = self.generate_key()
            self.set_key(raw_key)
        super().save(*args, **kwargs)

    
    def is_expired(self):
        """Check if token is expired."""
        if not self.expires_at:
            return False
        return timezone.now() > self.expires_at
    
    def is_valid(self):
        """Check if token is valid (active and not expired)."""
        return self.is_active and not self.is_expired()
    
    def record_usage(self):
        """Record token usage."""
        self.last_used = timezone.now()
        self.usage_count += 1
        self.save(update_fields=['last_used', 'usage_count'])

# ==================== USER BLOCKING ====================
class BlockedUser(models.Model):
    """Manage blocked users for privacy and safety."""
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    blocker = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='blocking',
        verbose_name=_("Blocker")
    )
    blocked = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='blocked_by',
        verbose_name=_("Blocked User")
    )
    
    # Reason
    reason = models.TextField(
        blank=True,
        verbose_name=_("Reason"),
        help_text=_("Optional reason for blocking")
    )
    
    # Timestamp
    blocked_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Blocked At")
    )

    class Meta:
        verbose_name = _('Blocked User')
        verbose_name_plural = _('Blocked Users')
        unique_together = ('blocker', 'blocked')
        ordering = ['-blocked_at']
        indexes = [
            models.Index(fields=['blocker', '-blocked_at'], name='block_blocker_idx'),
            models.Index(fields=['blocked'], name='block_blocked_idx'),
        ]

    def __str__(self):
        return f"{self.blocker.username} blocked {self.blocked.username}"

# ==================== GDPR COMPLIANCE ====================
class DataExportRequest(models.Model):
    """Track user data export requests for GDPR compliance."""
    
    class Status(models.TextChoices):
        PENDING = 'pending', _('Pending')
        PROCESSING = 'processing', _('Processing')
        COMPLETED = 'completed', _('Completed')
        FAILED = 'failed', _('Failed')
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='data_export_requests',
        verbose_name=_("User")
    )
    
    # Request details
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
        verbose_name=_("Status")
    )
    
    # File information
    file_path = models.CharField(
        max_length=255,
        blank=True,
        verbose_name=_("File Path")
    )
    file_size = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name=_("File Size (bytes)")
    )
    
    # Expiration (download link expires after 7 days)
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Expires At")
    )
    
    # Timestamps
    requested_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Requested At")
    )
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Completed At")
    )

    class Meta:
        verbose_name = _('Data Export Request')
        verbose_name_plural = _('Data Export Requests')
        ordering = ['-requested_at']
        indexes = [
            models.Index(fields=['user', '-requested_at'], name='export_user_idx'),
            models.Index(fields=['status'], name='export_status_idx'),
        ]

    def __str__(self):
        return f"{self.user.username} - Export {self.status}"

class ConsentRecord(models.Model):
    """Track user consents for legal compliance."""
    
    class ConsentType(models.TextChoices):
        TERMS_OF_SERVICE = 'terms', _('Terms of Service')
        PRIVACY_POLICY = 'privacy', _('Privacy Policy')
        MARKETING = 'marketing', _('Marketing Communications')
        DATA_PROCESSING = 'data_processing', _('Data Processing')
        COOKIES = 'cookies', _('Cookies')
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='consents',
        verbose_name=_("User")
    )
    
    # Consent details
    consent_type = models.CharField(
        max_length=50,
        choices=ConsentType.choices,
        verbose_name=_("Consent Type")
    )
    accepted = models.BooleanField(
        verbose_name=_("Accepted")
    )
    version = models.CharField(
        max_length=20,
        verbose_name=_("Version"),
        help_text=_("Version of the policy/terms accepted")
    )
    
    # IP and location
    ip_address = models.GenericIPAddressField(
        verbose_name=_("IP Address")
    )
    
    # Timestamp
    timestamp = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Timestamp")
    )

    class Meta:
        verbose_name = _('Consent Record')
        verbose_name_plural = _('Consent Records')
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', 'consent_type'], name='consent_user_type_idx'),
            models.Index(fields=['-timestamp'], name='consent_timestamp_idx'),
        ]

    def __str__(self):
        status = "Accepted" if self.accepted else "Declined"
        return f"{self.user.username} - {self.get_consent_type_display()} - {status}"

# ==================== SOCIAL AUTHENTICATION ====================
class SocialAccount(models.Model):
    """Social media account connections."""
    
    class Provider(models.TextChoices):
        GOOGLE = 'google', _('Google')
        FACEBOOK = 'facebook', _('Facebook')
        GITHUB = 'github', _('GitHub')
        LINKEDIN = 'linkedin', _('LinkedIn')
        TWITTER = 'twitter', _('Twitter')
        MICROSOFT = 'microsoft', _('Microsoft')
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='social_accounts',
        verbose_name=_("User")
    )
    
    # Provider information
    provider = models.CharField(
        max_length=20,
        choices=Provider.choices,
        verbose_name=_("Provider")
    )
    provider_user_id = models.CharField(
        max_length=255,
        verbose_name=_("Provider User ID"),
        help_text=_("Unique ID from the provider")
    )
    
    # Profile data from provider
    email = models.EmailField(
        blank=True,
        verbose_name=_("Email from Provider")
    )
    username = models.CharField(
        max_length=255,
        blank=True,
        verbose_name=_("Username from Provider")
    )
    full_name = models.CharField(
        max_length=255,
        blank=True,
        verbose_name=_("Full Name from Provider")
    )
    avatar_url = models.URLField(
        blank=True,
        verbose_name=_("Avatar URL")
    )
    
    # OAuth tokens
    access_token = models.TextField(
        verbose_name=_("Access Token")
    )
    refresh_token = models.TextField(
        blank=True,
        verbose_name=_("Refresh Token")
    )
    token_expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Token Expires At")
    )
    
    # Additional provider data
    extra_data = models.JSONField(
        default=dict,
        verbose_name=_("Extra Data"),
        help_text=_("Additional data from provider")
    )
    
    # Status
    is_primary = models.BooleanField(
        default=False,
        verbose_name=_("Is Primary Account")
    )
    
    # Timestamps
    connected_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Connected At")
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Updated At")
    )

    class Meta:
        verbose_name = _('Social Account')
        verbose_name_plural = _('Social Accounts')
        unique_together = ('provider', 'provider_user_id')
        ordering = ['-is_primary', '-connected_at']
        indexes = [
            models.Index(fields=['user', 'provider'], name='social_user_provider_idx'),
            models.Index(fields=['provider', 'provider_user_id'], name='social_provider_uid_idx'),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.get_provider_display()}"
    
    def is_token_expired(self):
        """Check if access token is expired."""
        if not self.token_expires_at:
            return False
        return timezone.now() >= self.token_expires_at

# ==================== IN-APP NOTIFICATIONS ====================
class Notification(models.Model):
    """In-app notifications for users."""
    
    class Type(models.TextChoices):
        INFO = 'info', _('Information')
        SUCCESS = 'success', _('Success')
        WARNING = 'warning', _('Warning')
        ERROR = 'error', _('Error')
        BADGE = 'badge', _('Badge Earned')
        LEVEL_UP = 'level_up', _('Level Up')
        FOLLOW = 'follow', _('New Follower')
        MENTION = 'mention', _('Mentioned')
        SHARE = 'share', _('Content Shared')
        COMMENT = 'comment', _('New Comment')
        MESSAGE = 'message', _('New Message')
        SYSTEM = 'system', _('System')
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile_notifications',
        verbose_name=_("User")
    )
    
    # Notification content
    type = models.CharField(
        max_length=20,
        choices=Type.choices,
        default=Type.INFO,
        db_index=True,
        verbose_name=_("Type")
    )
    title = models.CharField(
        max_length=255,
        verbose_name=_("Title")
    )
    message = models.TextField(
        verbose_name=_("Message")
    )
    
    # Action link
    action_url = models.CharField(
        max_length=500,
        blank=True,
        verbose_name=_("Action URL"),
        help_text=_("URL to navigate to when clicked")
    )
    action_text = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_("Action Text"),
        help_text=_("Text for action button")
    )
    
    # Status
    is_read = models.BooleanField(
        default=False,
        db_index=True,
        verbose_name=_("Is Read")
    )
    read_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Read At")
    )
    
    # Related objects (generic)
    related_object_type = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_("Related Object Type")
    )
    related_object_id = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_("Related Object ID")
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name=_("Created At")
    )
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Expires At"),
        help_text=_("Auto-delete after this date")
    )

    class Meta:
        verbose_name = _('Notification')
        verbose_name_plural = _('Notifications')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at'], name='notif_user_created_idx'),
            models.Index(fields=['user', 'is_read'], name='notif_user_read_idx'),
            models.Index(fields=['type', '-created_at'], name='profile_notif_type_created_idx'),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.title}"
    
    def mark_as_read(self):
        """Mark notification as read."""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])

# ==================== USER VERIFICATION ====================
class UserVerification(models.Model):
    """User identity verification system."""
    
    class Status(models.TextChoices):
        PENDING = 'pending', _('Pending')
        UNDER_REVIEW = 'under_review', _('Under Review')
        APPROVED = 'approved', _('Approved')
        REJECTED = 'rejected', _('Rejected')
        EXPIRED = 'expired', _('Expired')
    
    class VerificationType(models.TextChoices):
        EMAIL = 'email', _('Email Verification')
        PHONE = 'phone', _('Phone Verification')
        ID_DOCUMENT = 'id_document', _('ID Document')
        ADDRESS = 'address', _('Address Proof')
        BUSINESS = 'business', _('Business Verification')
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='verifications',
        verbose_name=_("User")
    )
    
    # Verification details
    verification_type = models.CharField(
        max_length=20,
        choices=VerificationType.choices,
        verbose_name=_("Verification Type")
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
        verbose_name=_("Status")
    )
    
    # Documents
    document_front = models.FileField(
        upload_to='verifications/%Y/%m/',
        blank=True,
        verbose_name=_("Document Front")
    )
    document_back = models.FileField(
        upload_to='verifications/%Y/%m/',
        blank=True,
        verbose_name=_("Document Back")
    )
    selfie = models.FileField(
        upload_to='verifications/%Y/%m/',
        blank=True,
        verbose_name=_("Selfie")
    )
    
    # Verification data
    verification_data = models.JSONField(
        default=dict,
        verbose_name=_("Verification Data"),
        help_text=_("Additional verification information")
    )
    
    # Review
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verified_users',
        verbose_name=_("Reviewed By")
    )
    review_notes = models.TextField(
        blank=True,
        verbose_name=_("Review Notes")
    )
    reviewed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Reviewed At")
    )
    
    # Timestamps
    submitted_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Submitted At")
    )
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Expires At")
    )

    class Meta:
        verbose_name = _('User Verification')
        verbose_name_plural = _('User Verifications')
        ordering = ['-submitted_at']
        indexes = [
            models.Index(fields=['user', 'verification_type'], name='verif_user_type_idx'),
            models.Index(fields=['status', '-submitted_at'], name='verif_status_sub_idx'),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.get_verification_type_display()} - {self.status}"

# ==================== AUDIT LOG ====================
class AuditLog(models.Model):
    """Comprehensive audit trail for compliance."""
    
    class Action(models.TextChoices):
        CREATE = 'create', _('Create')
        READ = 'read', _('Read')
        UPDATE = 'update', _('Update')
        DELETE = 'delete', _('Delete')
        LOGIN = 'login', _('Login')
        LOGOUT = 'logout', _('Logout')
        PERMISSION_CHANGE = 'permission_change', _('Permission Change')
        EXPORT = 'export', _('Data Export')
        IMPORT = 'import', _('Data Import')
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    # Who
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='audit_logs',
        verbose_name=_("User")
    )
    
    # What
    action = models.CharField(
        max_length=30,
        choices=Action.choices,
        db_index=True,
        verbose_name=_("Action")
    )
    resource_type = models.CharField(
        max_length=100,
        verbose_name=_("Resource Type"),
        help_text=_("Type of resource affected (e.g., 'user', 'exam', 'badge')")
    )
    resource_id = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_("Resource ID")
    )
    
    # Changes
    changes = models.JSONField(
        default=dict,
        verbose_name=_("Changes"),
        help_text=_("Before/after values")
    )
    
    # Context
    ip_address = models.GenericIPAddressField(
        verbose_name=_("IP Address")
    )
    user_agent = models.TextField(
        blank=True,
        verbose_name=_("User Agent")
    )
    
    # Result
    success = models.BooleanField(
        default=True,
        verbose_name=_("Success")
    )
    error_message = models.TextField(
        blank=True,
        verbose_name=_("Error Message")
    )
    
    # Timestamp
    timestamp = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name=_("Timestamp")
    )

    class Meta:
        verbose_name = _('Audit Log')
        verbose_name_plural = _('Audit Logs')
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', '-timestamp'], name='audit_user_time_idx'),
            models.Index(fields=['action', '-timestamp'], name='audit_action_time_idx'),
            models.Index(fields=['resource_type', 'resource_id'], name='audit_resource_idx'),
            models.Index(fields=['-timestamp'], name='audit_timestamp_idx'),
        ]

    def __str__(self):
        username = self.user.username if self.user else "Anonymous"
        return f"{username} - {self.action} - {self.resource_type}"

# ==================== WEBHOOKS ====================

class Webhook(models.Model):
    """Webhook endpoints for event notifications."""
    
    class Event(models.TextChoices):
        USER_CREATED = 'user.created', _('User Created')
        USER_UPDATED = 'user.updated', _('User Updated')
        USER_DELETED = 'user.deleted', _('User Deleted')
        EXAM_COMPLETED = 'exam.completed', _('Exam Completed')
        BADGE_EARNED = 'badge.earned', _('Badge Earned')
        LEVEL_UP = 'level.up', _('Level Up')
        PAYMENT_SUCCESS = 'payment.success', _('Payment Success')
        PAYMENT_FAILED = 'payment.failed', _('Payment Failed')
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='webhooks',
        verbose_name=_("User")
    )
    
    # Webhook details
    name = models.CharField(
        max_length=255,
        verbose_name=_("Name")
    )
    url = models.URLField(
        max_length=500,
        verbose_name=_("URL"),
        validators=[URLValidator()]
    )
    
    # Events to listen to
    events = models.JSONField(
        default=list,
        verbose_name=_("Events"),
        help_text=_("List of events to send to this webhook")
    )
    
    # Security
    secret = models.CharField(
        max_length=64,
        verbose_name=_("Secret"),
        help_text=_("Used to sign webhook payloads")
    )
    
    # Status
    is_active = models.BooleanField(
        default=True,
        db_index=True,
        verbose_name=_("Is Active")
    )
    
    # Statistics
    total_deliveries = models.PositiveIntegerField(
        default=0,
        verbose_name=_("Total Deliveries")
    )
    successful_deliveries = models.PositiveIntegerField(
        default=0,
        verbose_name=_("Successful Deliveries")
    )
    failed_deliveries = models.PositiveIntegerField(
        default=0,
        verbose_name=_("Failed Deliveries")
    )
    last_delivery_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Last Delivery At")
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Created At")
    )

    class Meta:
        verbose_name = _('Webhook')
        verbose_name_plural = _('Webhooks')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_active'], name='webhook_user_active_idx'),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.name}"

class WebhookDelivery(models.Model):
    """Record of webhook delivery attempts."""
    
    class Status(models.TextChoices):
        PENDING = 'pending', _('Pending')
        SUCCESS = 'success', _('Success')
        FAILED = 'failed', _('Failed')
        RETRYING = 'retrying', _('Retrying')
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    webhook = models.ForeignKey(
        Webhook,
        on_delete=models.CASCADE,
        related_name='deliveries',
        verbose_name=_("Webhook")
    )
    
    # Event details
    event_type = models.CharField(
        max_length=50,
        verbose_name=_("Event Type")
    )
    payload = models.JSONField(
        verbose_name=_("Payload")
    )
    
    # Delivery details
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
        verbose_name=_("Status")
    )
    status_code = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name=_("HTTP Status Code")
    )
    response_body = models.TextField(
        blank=True,
        verbose_name=_("Response Body")
    )
    error_message = models.TextField(
        blank=True,
        verbose_name=_("Error Message")
    )
    
    # Retry
    retry_count = models.PositiveIntegerField(
        default=0,
        verbose_name=_("Retry Count")
    )
    next_retry_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Next Retry At")
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Created At")
    )
    delivered_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Delivered At")
    )

    class Meta:
        verbose_name = _('Webhook Delivery')
        verbose_name_plural = _('Webhook Deliveries')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['webhook', '-created_at'], name='delivery_webhook_idx'),
            models.Index(fields=['status', 'next_retry_at'], name='delivery_retry_idx'),
        ]

    def __str__(self):
        return f"{self.webhook.name} - {self.event_type} - {self.status}"

# ==================== FEATURE FLAGS ====================
class FeatureFlag(models.Model):
    """Feature flags for A/B testing and gradual rollouts."""
    
    class RolloutType(models.TextChoices):
        EVERYONE = 'everyone', _('Everyone')
        PERCENTAGE = 'percentage', _('Percentage')
        WHITELIST = 'whitelist', _('Whitelist')
        STAFF_ONLY = 'staff_only', _('Staff Only')
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    # Flag details
    key = models.CharField(
        max_length=100,
        unique=True,
        db_index=True,
        verbose_name=_("Key"),
        help_text=_("Unique key for this feature flag")
    )
    name = models.CharField(
        max_length=255,
        verbose_name=_("Name")
    )
    description = models.TextField(
        blank=True,
        verbose_name=_("Description")
    )
    
    # Status
    is_active = models.BooleanField(
        default=False,
        db_index=True,
        verbose_name=_("Is Active")
    )
    
    # Rollout configuration
    rollout_type = models.CharField(
        max_length=20,
        choices=RolloutType.choices,
        default=RolloutType.STAFF_ONLY,
        verbose_name=_("Rollout Type")
    )
    rollout_percentage = models.PositiveIntegerField(
        default=0,
        verbose_name=_("Rollout Percentage"),
        help_text=_("Percentage of users to enable (0-100)")
    )
    
    # Whitelist
    whitelisted_users = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name='feature_flags',
        verbose_name=_("Whitelisted Users")
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Created At")
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Updated At")
    )

    class Meta:
        verbose_name = _('Feature Flag')
        verbose_name_plural = _('Feature Flags')
        ordering = ['key']
        indexes = [
            models.Index(fields=['key', 'is_active'], name='flag_key_active_idx'),
        ]

    def __str__(self):
        return f"{self.key} ({'Active' if self.is_active else 'Inactive'})"
    
    def is_enabled_for_user(self, user):
        """Check if feature is enabled for a specific user."""
        if not self.is_active:
            return False
        
        if self.rollout_type == self.RolloutType.EVERYONE:
            return True
        
        if self.rollout_type == self.RolloutType.STAFF_ONLY:
            return user.is_staff
        
        if self.rollout_type == self.RolloutType.WHITELIST:
            return self.whitelisted_users.filter(id=user.id).exists()
        
        if self.rollout_type == self.RolloutType.PERCENTAGE:
            # Use user ID for consistent percentage
            import hashlib
            user_hash = int(hashlib.md5(str(user.id).encode()).hexdigest(), 16)
            return (user_hash % 100) < self.rollout_percentage
        
        return False

# ==================== TEAMS/ORGANIZATIONS ====================
class Organization(models.Model):
    """Organizations/Teams for group management."""
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    # Organization details
    name = models.CharField(
        max_length=255,
        verbose_name=_("Name")
    )
    slug = models.SlugField(
        max_length=255,
        unique=True,
        verbose_name=_("Slug")
    )
    description = models.TextField(
        blank=True,
        verbose_name=_("Description")
    )
    
    # Branding
    logo = models.ImageField(
        upload_to='organizations/',
        blank=True,
        verbose_name=_("Logo")
    )
    website = models.URLField(
        blank=True,
        verbose_name=_("Website")
    )
    
    # Owner
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='owned_organizations',
        verbose_name=_("Owner")
    )
    
    # Members
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through='OrganizationMembership',
        related_name='organizations',
        verbose_name=_("Members")
    )
    
    # Settings
    is_active = models.BooleanField(
        default=True,
        verbose_name=_("Is Active")
    )
    is_verified = models.BooleanField(
        default=False,
        verbose_name=_("Is Verified")
    )

    max_members = models.PositiveIntegerField(
        default=10,
        verbose_name=_("Max Members")
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Created At")
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Updated At")
    )

    class Meta:
        verbose_name = _('Organization')
        verbose_name_plural = _('Organizations')
        ordering = ['name']
        indexes = [
            models.Index(fields=['slug'], name='org_slug_idx'),
            models.Index(fields=['owner'], name='org_owner_idx'),
        ]

    def __str__(self):
        return self.name

class OrganizationMembership(models.Model):
    """Membership in an organization with roles."""
    
    class Role(models.TextChoices):
        OWNER = 'owner', _('Owner')
        ADMIN = 'admin', _('Admin')
        MEMBER = 'member', _('Member')
        GUEST = 'guest', _('Guest')
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name='memberships',
        verbose_name=_("Organization")
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='organization_memberships',
        verbose_name=_("User")
    )
    
    # Role
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.MEMBER,
        verbose_name=_("Role")
    )
    
    # Status
    is_active = models.BooleanField(
        default=True,
        verbose_name=_("Is Active")
    )
    
    # Timestamps
    joined_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Joined At")
    )

    class Meta:
        verbose_name = _('Organization Membership')
        verbose_name_plural = _('Organization Memberships')
        unique_together = ('organization', 'user')
        ordering = ['-joined_at']
        indexes = [
            models.Index(fields=['organization', 'role'], name='membership_org_role_idx'),
            models.Index(fields=['user', '-joined_at'], name='membership_user_idx'),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.organization.name} ({self.role})"

# ==================== DIRECT MESSAGING ====================
class DirectMessage(models.Model):
    """Direct messages between users."""
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    # Participants
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_messages',
        verbose_name=_("Sender")
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='received_messages',
        verbose_name=_("Recipient")
    )
    
    # Message content
    subject = models.CharField(
        max_length=255,
        blank=True,
        verbose_name=_("Subject")
    )
    body = models.TextField(
        verbose_name=_("Body")
    )
    
    # Attachments
    attachment = models.FileField(
        upload_to='messages/%Y/%m/',
        blank=True,
        verbose_name=_("Attachment")
    )
    
    # Status
    is_read = models.BooleanField(
        default=False,
        db_index=True,
        verbose_name=_("Is Read")
    )
    read_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Read At")
    )
    
    # Thread
    thread_id = models.UUIDField(
        null=True,
        blank=True,
        db_index=True,
        verbose_name=_("Thread ID"),
        help_text=_("Groups messages in same conversation")
    )
    parent_message = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='replies',
        verbose_name=_("Parent Message")
    )
    
    # Timestamps
    sent_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name=_("Sent At")
    )

    class Meta:
        verbose_name = _('Direct Message')
        verbose_name_plural = _('Direct Messages')
        ordering = ['-sent_at']
        indexes = [
            models.Index(fields=['sender', '-sent_at'], name='dm_sender_time_idx'),
            models.Index(fields=['recipient', 'is_read'], name='dm_recipient_read_idx'),
            models.Index(fields=['thread_id', '-sent_at'], name='dm_thread_idx'),
        ]

    def __str__(self):
        return f"{self.sender.username} → {self.recipient.username}"
    
    def mark_as_read(self):
        """Mark message as read."""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])

# ==================== USER BLOCKING ====================
class Achievement(models.Model):
    """Achievement system"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    description = models.TextField()
    icon = models.ImageField(upload_to='achievements/')
    xp_reward = models.IntegerField(default=0)
    badge = models.ForeignKey('Badge', on_delete=models.SET_NULL, null=True, blank=True)
    criteria = models.JSONField(default=dict)  # Flexible criteria
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

class UserAchievement(models.Model):
    """Track user achievements"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='user_achievements')
    achievement = models.ForeignKey(Achievement, on_delete=models.CASCADE)
    earned_at = models.DateTimeField(auto_now_add=True)
    progress = models.IntegerField(default=0)
    is_completed = models.BooleanField(default=False)
    
    class Meta:
        unique_together = ['user', 'achievement']

class ActivityLog(models.Model):
    """User activity tracking"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='activities')
    activity_type = models.CharField(max_length=50)  # 'completed_item', 'earned_badge', etc.
    description = models.TextField()
    metadata = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
        ]