# notifications/utils/__init__.py

#Main entry point for notification logic:
#Purpose: Unified helper to send a notification to the DB + WebSocket.

from .base import create_notification
from .websocket import send_ws_notification

# from notifications.utils.base import create_notification
# from notifications.utils.websocket import send_ws_notification

def notify_user(recipient, message, url=None, notification_type=None):
    notification = create_notification(
        recipient=recipient,
        message=message,
        url=url,
        notification_type=notification_type,
    )
    send_ws_notification(recipient.id, message, url, notification_type)
    return notification

