from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from applications.models import Application


class Interview(models.Model):
    """Interview scheduling and management"""
    INTERVIEW_TYPES = (
        ('technical', 'Technical Interview'),
        ('hr', 'HR Interview'),
        ('panel', 'Panel Interview'),
        ('group', 'Group Discussion'),
        ('presentation', 'Presentation'),
        ('coding', 'Coding Test'),
        ('final', 'Final Interview'),
    )
    
    INTERVIEW_MODES = (
        ('online', 'Online'),
        ('offline', 'Offline'),
        ('hybrid', 'Hybrid'),
    )
    
    STATUS_CHOICES = (
        ('scheduled', 'Scheduled'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('rescheduled', 'Rescheduled'),
    )
    
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name='interviews')
    interview_type = models.CharField(max_length=50, choices=INTERVIEW_TYPES)
    mode = models.CharField(max_length=20, choices=INTERVIEW_MODES, default='online')
    scheduled_at = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(default=60)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='scheduled')
    
    # Location details
    venue = models.CharField(max_length=200, blank=True)
    meeting_link = models.URLField(blank=True)
    meeting_id = models.CharField(max_length=100, blank=True)
    meeting_password = models.CharField(max_length=100, blank=True)
    
    # Interview panel
    primary_interviewer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='primary_interviews')
    panel_members = models.ManyToManyField(User, blank=True, related_name='panel_interviews')
    
    # Additional details
    instructions = models.TextField(blank=True)
    requirements = models.TextField(blank=True)  # Documents, preparation needed
    notes = models.TextField(blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-scheduled_at']
    
    def __str__(self):
        return f"{self.application.student.name} - {self.application.company.name} ({self.interview_type})"
    
    @property
    def is_upcoming(self):
        return self.scheduled_at > timezone.now() and self.status == 'scheduled'
    
    @property
    def is_past(self):
        return self.scheduled_at < timezone.now() or self.status in ['completed', 'cancelled']


class InterviewFeedback(models.Model):
    """Interview feedback and evaluation"""
    RATING_CHOICES = [
        (1, 'Poor'),
        (2, 'Below Average'),
        (3, 'Average'),
        (4, 'Good'),
        (5, 'Excellent'),
    ]
    
    interview = models.OneToOneField(Interview, on_delete=models.CASCADE, related_name='feedback')
    interviewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='interview_feedback')
    
    # Overall ratings
    technical_skills = models.PositiveIntegerField(choices=RATING_CHOICES)
    communication_skills = models.PositiveIntegerField(choices=RATING_CHOICES)
    problem_solving = models.PositiveIntegerField(choices=RATING_CHOICES)
    attitude = models.PositiveIntegerField(choices=RATING_CHOICES)
    overall_rating = models.PositiveIntegerField(choices=RATING_CHOICES)
    
    # Detailed feedback
    strengths = models.TextField(blank=True)
    weaknesses = models.TextField(blank=True)
    technical_notes = models.TextField(blank=True)
    behavioral_notes = models.TextField(blank=True)
    recommendations = models.TextField(blank=True)
    
    # Decision
    recommendation = models.CharField(max_length=20, choices=[
        ('hire', 'Hire'),
        ('reject', 'Reject'),
        ('consider', 'Consider for other roles'),
        ('next_round', 'Next Round'),
    ])
    
    # Additional details
    salary_expectation_met = models.BooleanField(default=False)
    cultural_fit = models.PositiveIntegerField(choices=RATING_CHOICES, default=3)
    leadership_potential = models.PositiveIntegerField(choices=RATING_CHOICES, default=3)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Feedback for {self.interview} by {self.interviewer.username}"
    
    @property
    def average_rating(self):
        ratings = [
            self.technical_skills,
            self.communication_skills,
            self.problem_solving,
            self.attitude,
            self.overall_rating
        ]
        return sum(ratings) / len(ratings)


class InterviewSlot(models.Model):
    """Available interview time slots"""
    interviewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='interview_slots')
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    is_available = models.BooleanField(default=True)
    max_interviews = models.PositiveIntegerField(default=1)
    current_bookings = models.PositiveIntegerField(default=0)
    
    # Slot details
    location = models.CharField(max_length=200, blank=True)
    meeting_link = models.URLField(blank=True)
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['start_time']
    
    def __str__(self):
        return f"{self.interviewer.username} - {self.start_time.strftime('%Y-%m-%d %H:%M')}"
    
    @property
    def is_fully_booked(self):
        return self.current_bookings >= self.max_interviews
    
    @property
    def remaining_slots(self):
        return self.max_interviews - self.current_bookings


class InterviewReschedule(models.Model):
    """Interview rescheduling requests"""
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    )
    
    interview = models.ForeignKey(Interview, on_delete=models.CASCADE, related_name='reschedule_requests')
    requested_by = models.ForeignKey(User, on_delete=models.CASCADE)
    original_datetime = models.DateTimeField()
    new_datetime = models.DateTimeField()
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Approval details
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_reschedules')
    approved_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Reschedule request for {self.interview}"


class InterviewCalendar(models.Model):
    """Interview calendar integration"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='interview_calendars')
    calendar_type = models.CharField(max_length=20, choices=[
        ('google', 'Google Calendar'),
        ('outlook', 'Outlook Calendar'),
        ('ical', 'iCal'),
    ])
    calendar_id = models.CharField(max_length=200)
    sync_enabled = models.BooleanField(default=True)
    last_sync = models.DateTimeField(null=True, blank=True)
    
    # Calendar settings
    auto_accept = models.BooleanField(default=False)
    buffer_time_minutes = models.PositiveIntegerField(default=15)
    working_hours_start = models.TimeField(default='09:00')
    working_hours_end = models.TimeField(default='17:00')
    working_days = models.CharField(max_length=20, default='1,2,3,4,5')  # Monday to Friday
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.calendar_type}"


class VideoInterview(models.Model):
    """Video interview specific settings"""
    interview = models.OneToOneField(Interview, on_delete=models.CASCADE, related_name='video_settings')
    
    # Video platform settings
    platform = models.CharField(max_length=50, choices=[
        ('zoom', 'Zoom'),
        ('teams', 'Microsoft Teams'),
        ('meet', 'Google Meet'),
        ('custom', 'Custom Platform'),
    ])
    
    # Recording settings
    recording_enabled = models.BooleanField(default=False)
    recording_consent_required = models.BooleanField(default=True)
    recording_url = models.URLField(blank=True)
    
    # Technical requirements
    min_bandwidth = models.CharField(max_length=20, default='1Mbps')
    supported_browsers = models.TextField(default='Chrome, Firefox, Safari, Edge')
    mobile_support = models.BooleanField(default=True)
    
    # Security settings
    password_protected = models.BooleanField(default=True)
    waiting_room_enabled = models.BooleanField(default=True)
    screen_sharing_allowed = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Video settings for {self.interview}"
