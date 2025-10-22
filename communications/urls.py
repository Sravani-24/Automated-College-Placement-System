from django.urls import path
from . import views

app_name = 'communications'

urlpatterns = [
    path('notifications/', views.notifications, name='notifications'),
    path('notifications/<int:notification_id>/read/', views.mark_notification_read, name='mark_read'),
    path('notifications/mark-all-read/', views.mark_all_read, name='mark_all_read'),
    path('notifications/<int:notification_id>/delete/', views.delete_notification, name='delete_notification'),
    path('preferences/', views.communication_preferences, name='preferences'),
    path('announcements/', views.announcements, name='announcements'),
    path('announcements/create/', views.create_announcement, name='create_announcement'),
    path('announcements/manage/', views.manage_announcements, name='manage_announcements'),
    path('announcements/<int:announcement_id>/toggle/', views.toggle_announcement, name='toggle_announcement'),
    path('announcements/<int:announcement_id>/delete/', views.delete_announcement, name='delete_announcement'),
    path('api/notification-count/', views.notification_count_api, name='notification_count_api'),
    path('api/recent-notifications/', views.recent_notifications_api, name='recent_notifications_api'),
    
    # Mass Email Campaign URLs
    path('mass-email/', views.mass_email_campaigns, name='mass_email_campaigns'),
    path('mass-email/create/', views.create_mass_email_campaign, name='create_mass_email_campaign'),
    path('mass-email/campaign/<int:campaign_id>/preview/', views.preview_campaign, name='preview_campaign'),
    path('mass-email/campaign/<int:campaign_id>/', views.campaign_detail, name='campaign_detail'),
    path('mass-email/campaign/<int:campaign_id>/delete/', views.delete_campaign, name='delete_campaign'),
]
