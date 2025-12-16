# user_profiles/apps.py
"""
App Configuration for User Profiles
====================================
"""
from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class UserProfilesConfig(AppConfig):
    """Configuration for the user_profiles application."""
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'user_profiles'
    verbose_name = _('User Profiles')
    
    def ready(self):
        """
        Import signals when the app is ready.
        This ensures signals are registered.
        """
        import user_profiles.signals  # noqa