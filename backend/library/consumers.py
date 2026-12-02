"""WebSocket consumers for real-time ISBN scanning."""

import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.utils import timezone


class ScannerConsumer(AsyncWebsocketConsumer):
    """WebSocket consumer for scanner sessions.
    
    Desktop connects to ws://host/ws/scanner/<session_id>/
    When mobile sends ISBN, desktop receives it real-time.
    """

    async def connect(self):
        self.session_id = self.scope['url_route']['kwargs']['session_id']
        self.room_group_name = f'scanner_{self.session_id}'

        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        await self.accept()

        # Send connection confirmation
        await self.send(text_data=json.dumps({
            'type': 'connected',
            'session_id': self.session_id,
        }))

    async def disconnect(self, close_code):
        # Leave room group
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    # Receive message from WebSocket
    async def receive(self, text_data):
        data = json.loads(text_data)
        # Desktop can send ping to keep connection alive
        if data.get('type') == 'ping':
            await self.send(text_data=json.dumps({'type': 'pong'}))

    # Receive message from room group (mobile sent ISBN)
    async def isbn_scanned(self, event):
        # Send message to WebSocket (desktop)
        await self.send(text_data=json.dumps({
            'type': 'isbn_scanned',
            'isbn': event['isbn'],
            'google_data': event.get('google_data'),
            'timestamp': event.get('timestamp'),
        }))
