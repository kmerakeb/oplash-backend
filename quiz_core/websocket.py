
#quiz_core/websocket.py

# (WebSocket broadcasting)
#Handles WebSocket logic:
#Purpose: Push data to the correct WebSocket group via Channels.

from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync

def send_ws_notification(user_id, message, url=None, badge_image_url=None, notification_type=None,badge_name=None, **extra_fields):
    channel_layer = get_channel_layer()
    payload = {
        "type": "send_notification",
        "message": message,
        "url": url,
        "notification_type": notification_type,
    }
    payload.update(extra_fields)  # 👈 allows badge_name, badge_image_url, etc.
    
    async_to_sync(channel_layer.group_send)(
        f"user_{user_id}",
        payload
    )


    # Optional fields for badge notifications
    if badge_name:
        payload["badge_name"] = badge_name
    if badge_image_url:
        payload["badge_image_url"] = badge_image_url

    async_to_sync(channel_layer.group_send)(
        f"user_{user_id}",
        payload
    )
