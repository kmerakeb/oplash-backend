# quiz_core/apps.py
from django.apps import AppConfig


class QuizCoreConfig(AppConfig):
    """Configuration for the quiz_core application."""
    default_auto_field = "django.db.models.BigAutoField"
    name = "quiz_core"
    verbose_name = "Quiz Core"
    
    def ready(self):
        try:
            import quiz_core.signals
        except ImportError:
            pass