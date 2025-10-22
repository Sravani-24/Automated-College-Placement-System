from django.urls import path
from . import views

app_name = 'calendar_integration'

urlpatterns = [
    path('', views.calendar_settings, name='settings'),
    path('google/', views.connect_google_calendar, name='connect_google'),
    path('google/callback/', views.google_callback, name='google_callback'),
    path('outlook/', views.connect_outlook_calendar, name='connect_outlook'),
    path('outlook/callback/', views.outlook_callback, name='outlook_callback'),
    path('sync/<int:connection_id>/', views.sync_calendar, name='sync_calendar'),
    path('sync-interview/<int:interview_id>/', views.sync_interview, name='sync_interview'),
    path('events/', views.calendar_events, name='events'),
]






