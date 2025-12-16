# exam_management/apps.py
from django.apps import AppConfig


class ExamManagementConfig(AppConfig):
    """Configuration for the exam_management application."""
    default_auto_field = "django.db.models.BigAutoField"
    name = "exam_management"
    verbose_name = "Exam Management"
    
    def ready(self):
        try:
            import exam_management.signals
        except ImportError:
            pass