# user_profiles/signals.py
"""
Signal Handlers for User Profiles
==================================
Contains signal handlers for automatic profile creation and updates.
"""
from django.db.models.signals import post_save, pre_delete
from django.dispatch import receiver
from django.contrib.auth import get_user_model

from .models import UserProfile, Activity

User = get_user_model()


@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    """
    Automatically create a UserProfile when a User is created.
    Update the profile when the user is saved.
    """
    if created:
        UserProfile.objects.create(user=instance)
        
        # Log account creation activity
        Activity.objects.create(
            user=instance,
            activity_type=Activity.ActivityType.PROFILE,
            description="Account created"
        )
    else:
        # Only save if profile exists (prevents recursion)
        if hasattr(instance, 'userprofile'):
            instance.userprofile.save()


@receiver(pre_delete, sender=User)
def delete_user_profile(sender, instance, **kwargs):
    """
    Clean up profile when user is deleted.
    The profile will be automatically deleted due to CASCADE,
    but we can log this or perform additional cleanup here.
    """
    try:
        profile = instance.userprofile
        # Log account deletion
        Activity.objects.create(
            user=instance,
            activity_type=Activity.ActivityType.PROFILE,
            description="Account deleted"
        )
    except UserProfile.DoesNotExist:
        pass


@receiver(post_save, sender=UserProfile)
def profile_updated(sender, instance, created, **kwargs):
    """
    Handle profile updates for logging or triggering other actions.
    """
    if not created:
        # Log profile update activity
        Activity.objects.create(
            user=instance.user,
            activity_type=Activity.ActivityType.PROFILE,
            description="Profile updated"
        )