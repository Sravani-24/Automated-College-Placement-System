import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import User
from .models import ChatRoom, Message, MessageReadStatus


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_id = self.scope['url_route']['kwargs']['room_id']
        self.room_group_name = f'chat_{self.room_id}'
        
        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
    
    async def disconnect(self, close_code):
        # Leave room group
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )
    
    # Receive message from WebSocket
    async def receive(self, text_data):
        text_data_json = json.loads(text_data)
        message_type = text_data_json['type']
        
        if message_type == 'chat_message':
            message = text_data_json['message']
            sender = text_data_json['sender']
            
            # Save message to database
            await self.save_message(message, sender)
            
            # Send message to room group
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'chat_message',
                    'message': message,
                    'sender': sender,
                    'timestamp': text_data_json.get('timestamp', '')
                }
            )
        
        elif message_type == 'typing':
            # Send typing indicator to room group
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'typing',
                    'user': text_data_json['user'],
                    'is_typing': text_data_json['is_typing']
                }
            )
    
    # Receive message from room group
    async def chat_message(self, event):
        message = event['message']
        sender = event['sender']
        timestamp = event['timestamp']
        
        # Send message to WebSocket
        await self.send(text_data=json.dumps({
            'type': 'chat_message',
            'message': message,
            'sender': sender,
            'timestamp': timestamp
        }))
    
    # Receive typing indicator from room group
    async def typing(self, event):
        user = event['user']
        is_typing = event['is_typing']
        
        # Send typing indicator to WebSocket
        await self.send(text_data=json.dumps({
            'type': 'typing',
            'user': user,
            'is_typing': is_typing
        }))
    
    @database_sync_to_async
    def save_message(self, content, sender_username):
        """Save message to database"""
        try:
            room = ChatRoom.objects.get(id=self.room_id)
            sender = User.objects.get(username=sender_username)
            
            message = Message.objects.create(
                room=room,
                sender=sender,
                content=content,
                message_type='text'
            )
            return message
        except Exception as e:
            print(f"Error saving message: {e}")
            return None






