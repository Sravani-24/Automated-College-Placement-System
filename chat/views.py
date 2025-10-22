from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth.models import User
from .models import ChatRoom, Message, MessageReadStatus
from .forms import MessageForm
import json


@login_required
def chat_list(request):
    """Display list of chat rooms for the user"""
    user_rooms = ChatRoom.objects.filter(participants=request.user, is_active=True)
    return render(request, 'chat/chat_list.html', {'rooms': user_rooms})


@login_required
def chat_room(request, room_id):
    """Display a specific chat room"""
    room = get_object_or_404(ChatRoom, id=room_id, participants=request.user)
    messages = room.messages.all()[:50]  # Last 50 messages
    
    # Mark messages as read
    unread_messages = room.messages.filter(is_read=False).exclude(sender=request.user)
    for message in unread_messages:
        MessageReadStatus.objects.get_or_create(message=message, user=request.user)
        message.is_read = True
        message.save()
    
    return render(request, 'chat/chat_room.html', {
        'room': room,
        'messages': messages,
        'form': MessageForm()
    })


@login_required
def start_chat(request, user_id):
    """Start a new chat with a specific user"""
    other_user = get_object_or_404(User, id=user_id)
    
    # Check if chat room already exists
    existing_room = ChatRoom.objects.filter(
        participants=request.user
    ).filter(
        participants=other_user
    ).filter(is_active=True).first()
    
    if existing_room:
        return redirect('chat:chat_room', room_id=existing_room.id)
    
    # Create new chat room
    room = ChatRoom.objects.create(
        name=f"Chat between {request.user.username} and {other_user.username}"
    )
    room.participants.add(request.user, other_user)
    
    return redirect('chat:chat_room', room_id=room.id)


@login_required
@require_http_methods(["POST"])
def send_message(request, room_id):
    """Send a message via AJAX"""
    room = get_object_or_404(ChatRoom, id=room_id, participants=request.user)
    
    if request.method == 'POST':
        form = MessageForm(request.POST, request.FILES)
        if form.is_valid():
            message = form.save(commit=False)
            message.room = room
            message.sender = request.user
            message.save()
            
            return JsonResponse({
                'success': True,
                'message': {
                    'id': message.id,
                    'content': message.content,
                    'sender': message.sender.username,
                    'created_at': message.created_at.isoformat(),
                    'message_type': message.message_type
                }
            })
    
    return JsonResponse({'success': False, 'error': 'Invalid form data'})


@login_required
def get_messages(request, room_id):
    """Get messages for a chat room via AJAX"""
    room = get_object_or_404(ChatRoom, id=room_id, participants=request.user)
    last_message_id = request.GET.get('last_message_id', 0)
    
    messages = room.messages.filter(id__gt=last_message_id).order_by('created_at')
    
    message_list = []
    for message in messages:
        message_list.append({
            'id': message.id,
            'content': message.content,
            'sender': message.sender.username,
            'created_at': message.created_at.isoformat(),
            'message_type': message.message_type,
            'is_read': message.is_read
        })
    
    return JsonResponse({'messages': message_list})


@login_required
def mark_as_read(request, message_id):
    """Mark a message as read"""
    message = get_object_or_404(Message, id=message_id)
    MessageReadStatus.objects.get_or_create(message=message, user=request.user)
    message.is_read = True
    message.save()
    
    return JsonResponse({'success': True})


@login_required
def get_users(request):
    """Get list of users for new chat"""
    users = User.objects.exclude(id=request.user.id).values('id', 'username', 'first_name', 'last_name')
    return JsonResponse({'users': list(users)})