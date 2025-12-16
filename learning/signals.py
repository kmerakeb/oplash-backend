# learning/signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import UserCourseEnrollment, Certificate
# from notifications.utils import notify_user

@receiver(post_save, sender=UserCourseEnrollment)
def enrollment_created(sender, instance, created, **kwargs):
    """Handle new enrollment."""
    if created:
        # Send notification
        # notify_user(instance.user, 'enrollment_created', {'course': instance.course})
        pass

@receiver(post_save, sender=Certificate)
def certificate_issued(sender, instance, created, **kwargs):
    """Handle certificate issuance."""
    if created and instance.status == 'issued':
        # Send notification
        # notify_user(instance.user, 'certificate_issued', {'certificate': instance})
        pass
