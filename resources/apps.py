# resources/apps.py
from django.apps import AppConfig


class ResourcesConfig(AppConfig):
    """Configuration for the resources application."""
    default_auto_field = "django.db.models.BigAutoField"
    name = "resources"
    verbose_name = "Resources"
    
    def ready(self):
        try:
            import resources.signals
        except ImportError:
            pass