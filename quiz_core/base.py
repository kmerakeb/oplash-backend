# quiz_core/base.py
"""
Base utilities for quiz_core
=============================
Handles database creation and notification logic.

IMPORTANT: All model imports are done inside functions to avoid
AppRegistryNotReady errors.
"""

from .enums import NotificationType
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync


def create_notification(recipient, message, url=None, notification_type=NotificationType.SYSTEM):
    """
    Create a notification in the database.
    
    Args:
        recipient: User to receive the notification
        message: Notification message text
        url: Optional URL for the notification
        notification_type: Type of notification (from NotificationType enum)
    
    Returns:
        Created Notification instance
    """
    # Import here to avoid AppRegistryNotReady error
    from .models import Notification
    
    return Notification.objects.create(
        recipient=recipient,
        message=message,
        url=url,
        type=notification_type,
    )


def notify_admins_on_llm_failure(session, prompt, models_tried, error):
    """
    Notify admins when LLM (Language Model) fails.
    
    Sends a WebSocket message to the admin_notifications group with
    details about the failure.
    
    Args:
        session: The session where the failure occurred
        prompt: The prompt that was attempted
        models_tried: List of models that were tried
        error: The error that occurred
    """
    channel_layer = get_channel_layer()
    
    event = {
        "type": "llm.failure",
        "session_id": str(session.id),  # Convert to string for JSON serialization
        "user": session.user.username,
        "topic": session.topic,
        "models": models_tried,
        "error": str(error),
        "prompt": prompt[:300]  # Truncate to avoid flooding
    }
    
    async_to_sync(channel_layer.group_send)(
        "admin_notifications",  # Target group
        {
            "type": "send_admin_notification",
            "event": event
        }
    )