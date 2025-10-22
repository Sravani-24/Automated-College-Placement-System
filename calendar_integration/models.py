from django.db import models
from django.contrib.auth.models import User
from interviews.models import Interview


class CalendarConnection(models.Model):
    """Calendar connection for users"""
    CALENDAR_TYPES = [
        ('google', 'Google Calendar'),
        ('outlook', 'Microsoft Outlook'),
        ('apple', 'Apple Calendar'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='calendar_connections')
    calendar_type = models.CharField(max_length=20, choices=CALENDAR_TYPES)
    access_token = models.TextField()
    refresh_token = models.TextField(blank=True, null=True)
    token_expires_at = models.DateTimeField(null=True, blank=True)
    calendar_id = models.CharField(max_length=200, blank=True)
    calendar_name = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_synced = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['user', 'calendar_type']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.get_calendar_type_display()}"


class CalendarEvent(models.Model):
    """Calendar events synced from external calendars"""
    connection = models.ForeignKey(CalendarConnection, on_delete=models.CASCADE, related_name='events')
    external_event_id = models.CharField(max_length=200)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    location = models.CharField(max_length=200, blank=True)
    attendees = models.JSONField(default=list, blank=True)
    is_all_day = models.BooleanField(default=False)
    event_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['connection', 'external_event_id']
        ordering = ['start_time']
    
    def __str__(self):
        return f"{self.title} - {self.start_time}"


class InterviewCalendarSync(models.Model):
    """Sync interviews with external calendars"""
    interview = models.OneToOneField(Interview, on_delete=models.CASCADE, related_name='calendar_sync')
    calendar_connection = models.ForeignKey(CalendarConnection, on_delete=models.CASCADE)
    external_event_id = models.CharField(max_length=200, blank=True)
    is_synced = models.BooleanField(default=False)
    sync_created_at = models.DateTimeField(auto_now_add=True)
    last_sync_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-sync_created_at']
    
    def __str__(self):
        return f"Sync: {self.interview} -> {self.calendar_connection}"


class CalendarSyncLog(models.Model):
    """Log of calendar sync operations"""
    SYNC_TYPES = [
        ('import', 'Import from Calendar'),
        ('export', 'Export to Calendar'),
        ('update', 'Update Event'),
        ('delete', 'Delete Event'),
    ]
    
    STATUS_TYPES = [
        ('success', 'Success'),
        ('error', 'Error'),
        ('warning', 'Warning'),
    ]
    
    connection = models.ForeignKey(CalendarConnection, on_delete=models.CASCADE, related_name='sync_logs')
    sync_type = models.CharField(max_length=20, choices=SYNC_TYPES)
    status = models.CharField(max_length=20, choices=STATUS_TYPES)
    message = models.TextField()
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.get_sync_type_display()} - {self.get_status_display()}"






