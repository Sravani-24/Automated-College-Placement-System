from django.urls import path
from . import views

app_name = 'video_conference'

urlpatterns = [
    path('create/<int:interview_id>/', views.create_conference, name='create_conference'),
    path('join/<int:conference_id>/', views.join_conference, name='join_conference'),
    path('settings/<int:conference_id>/', views.conference_settings, name='conference_settings'),
    path('end/<int:conference_id>/', views.end_conference, name='end_conference'),
    path('list/', views.conference_list, name='conference_list'),
]






