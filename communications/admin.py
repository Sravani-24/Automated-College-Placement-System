from django.contrib import admin
from .models import (
    Notification, Announcement, SMSLog, WhatsAppLog, 
    EmailTemplate, CommunicationPreference
)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['recipient', 'title', 'notification_type', 'priority', 'is_read', 'created_at']
    list_filter = ['notification_type', 'priority', 'is_read', 'created_at']
    search_fields = ['recipient__username', 'title', 'message']
    readonly_fields = ['created_at', 'read_at']
    ordering = ['-created_at']


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ['title', 'announcement_type', 'target_audience', 'is_active', 'is_pinned', 'created_by', 'created_at']
    list_filter = ['announcement_type', 'target_audience', 'is_active', 'is_pinned', 'created_at']
    search_fields = ['title', 'content', 'created_by__username']
    readonly_fields = ['created_at']
    ordering = ['-created_at']


@admin.register(SMSLog)
class SMSLogAdmin(admin.ModelAdmin):
    list_display = ['recipient_phone', 'status', 'sent_at', 'delivered_at', 'created_at']
    list_filter = ['status', 'sent_at', 'created_at']
    search_fields = ['recipient_phone', 'message']
    readonly_fields = ['created_at', 'sent_at', 'delivered_at']
    ordering = ['-created_at']


@admin.register(WhatsAppLog)
class WhatsAppLogAdmin(admin.ModelAdmin):
    list_display = ['recipient_phone', 'status', 'sent_at', 'delivered_at', 'read_at', 'created_at']
    list_filter = ['status', 'sent_at', 'created_at']
    search_fields = ['recipient_phone', 'message']
    readonly_fields = ['created_at', 'sent_at', 'delivered_at', 'read_at']
    ordering = ['-created_at']


@admin.register(EmailTemplate)
class EmailTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'template_type', 'is_active', 'created_at', 'updated_at']
    list_filter = ['template_type', 'is_active', 'created_at']
    search_fields = ['name', 'subject']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']


@admin.register(CommunicationPreference)
class CommunicationPreferenceAdmin(admin.ModelAdmin):
    list_display = ['user', 'email_notifications', 'sms_notifications', 'whatsapp_notifications', 'in_app_notifications']
    list_filter = ['email_notifications', 'sms_notifications', 'whatsapp_notifications', 'in_app_notifications']
    search_fields = ['user__username', 'phone_number', 'whatsapp_number']
    ordering = ['user__username']
