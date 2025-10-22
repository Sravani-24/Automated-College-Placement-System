from django.db import models
from django.contrib.auth.models import User
from interviews.models import Interview


class VideoConference(models.Model):
    """Represents a video conference session"""
    CONFERENCE_STATUS = [
        ('scheduled', 'Scheduled'),
        ('active', 'Active'),
        ('ended', 'Ended'),
        ('cancelled', 'Cancelled'),
    ]
    
    interview = models.OneToOneField(Interview, on_delete=models.CASCADE, related_name='video_conference')
    conference_id = models.CharField(max_length=100, unique=True)
    meeting_url = models.URLField()
    meeting_password = models.CharField(max_length=50, blank=True, null=True)
    status = models.CharField(max_length=20, choices=CONFERENCE_STATUS, default='scheduled')
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    duration = models.DurationField(null=True, blank=True)
    recording_url = models.URLField(blank=True, null=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Video Conference: {self.interview.student.name} - {self.interview.company.name}"


class ConferenceParticipant(models.Model):
    """Represents participants in a video conference"""
    conference = models.ForeignKey(VideoConference, on_delete=models.CASCADE, related_name='participants')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    joined_at = models.DateTimeField(auto_now_add=True)
    left_at = models.DateTimeField(null=True, blank=True)
    is_host = models.BooleanField(default=False)
    is_present = models.BooleanField(default=True)
    
    class Meta:
        unique_together = ['conference', 'user']
    
    def __str__(self):
        return f"{self.user.username} in {self.conference}"


class ConferenceSettings(models.Model):
    """Settings for video conferences"""
    conference = models.OneToOneField(VideoConference, on_delete=models.CASCADE, related_name='settings')
    allow_screen_sharing = models.BooleanField(default=True)
    allow_recording = models.BooleanField(default=True)
    allow_chat = models.BooleanField(default=True)
    waiting_room_enabled = models.BooleanField(default=True)
    auto_record = models.BooleanField(default=False)
    max_participants = models.IntegerField(default=10)
    
    def __str__(self):
        return f"Settings for {self.conference}"






