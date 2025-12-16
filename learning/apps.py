# learning/apps.py
from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _

class LearningConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'learning'
    verbose_name = _('Learning Management')
    
    def ready(self):
        try:
            import learning.signals
        except ImportError:
            pass
