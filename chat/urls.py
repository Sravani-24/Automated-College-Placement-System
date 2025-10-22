from django.urls import path
from . import views

app_name = 'chat'

urlpatterns = [
    path('', views.chat_list, name='chat_list'),
    path('room/<int:room_id>/', views.chat_room, name='chat_room'),
    path('start/<int:user_id>/', views.start_chat, name='start_chat'),
    path('api/send/<int:room_id>/', views.send_message, name='send_message'),
    path('api/messages/<int:room_id>/', views.get_messages, name='get_messages'),
    path('api/read/<int:message_id>/', views.mark_as_read, name='mark_as_read'),
    path('api/users/', views.get_users, name='get_users'),
]






