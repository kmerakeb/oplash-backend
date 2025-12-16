# ai_tutor/apps.py
from django.apps import AppConfig


class AiTutorConfig(AppConfig):
    """Configuration for the ai_tutor application."""
    default_auto_field = "django.db.models.BigAutoField"
    name = "ai_tutor"
    verbose_name = "AI Tutor"
    
    def ready(self):
        try:
            import ai_tutor.signals
        except ImportError:
            pass