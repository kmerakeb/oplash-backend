#quiz_core/consumers.py
#WebSocket consumer that sends real-time notification messages.
#Purpose: Allow the front-end to receive real-time notifications via Django Channels.


import json
from channels.generic.websocket import AsyncWebsocketConsumer

class NotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        if self.scope["user"].is_anonymous:
            await self.close()
        else:
            self.group_name = f'notifications_{self.scope["user"].id}'
            await self.channel_layer.group_add(
                self.group_name,
                self.channel_name
            )
            await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        pass  # This can be used later if needed

    async def send_notification(self, event):
        await self.send(text_data=json.dumps({
            'message': event['message'],
            'url': event['url'],
            'notification_type': event['notification_type'],
        }))


# consumers.py
from channels.generic.websocket import AsyncWebsocketConsumer
import json

class AdminNotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        if self.scope["user"].is_staff:  # restrict to admin users
            await self.channel_layer.group_add("admin_notifications", self.channel_name)
            await self.accept()
        else:
            await self.close()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard("admin_notifications", self.channel_name)

    async def send_admin_notification(self, event):
        await self.send(text_data=json.dumps(event["event"]))
