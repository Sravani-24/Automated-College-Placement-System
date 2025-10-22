from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class MockInterviewCategory(models.Model):
    """Categories for mock interviews"""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name


class MockInterview(models.Model):
    """Mock interview sessions"""
    INTERVIEW_TYPES = (
        ('technical', 'Technical Interview'),
        ('hr', 'HR Interview'),
        ('behavioral', 'Behavioral Interview'),
        ('case_study', 'Case Study'),
        ('presentation', 'Presentation'),
        ('group_discussion', 'Group Discussion'),
        ('panel', 'Panel Interview'),
    )
    
    DIFFICULTY_LEVELS = (
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'),
        ('expert', 'Expert'),
    )
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.ForeignKey(MockInterviewCategory, on_delete=models.CASCADE, related_name='mock_interviews')
    interview_type = models.CharField(max_length=50, choices=INTERVIEW_TYPES)
    difficulty_level = models.CharField(max_length=20, choices=DIFFICULTY_LEVELS)
    
    # Duration and settings
    duration_minutes = models.PositiveIntegerField(default=60)
    max_participants = models.PositiveIntegerField(default=1)
    
    # Content
    questions = models.JSONField(default=list, blank=True)  # List of questions
    evaluation_criteria = models.JSONField(default=dict, blank=True)  # Evaluation criteria
    tips_and_guidelines = models.TextField(blank=True)
    
    # Settings
    is_active = models.BooleanField(default=True)
    is_public = models.BooleanField(default=True)
    requires_approval = models.BooleanField(default=False)
    
    # Metadata
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return self.title


class MockInterviewSession(models.Model):
    """Individual mock interview session"""
    STATUS_CHOICES = (
        ('scheduled', 'Scheduled'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('no_show', 'No Show'),
    )
    
    mock_interview = models.ForeignKey(MockInterview, on_delete=models.CASCADE, related_name='sessions')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mock_interview_sessions')
    interviewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='conducted_mock_interviews')
    
    # Scheduling
    scheduled_at = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(default=60)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='scheduled')
    
    # Session details
    meeting_link = models.URLField(blank=True)
    meeting_id = models.CharField(max_length=100, blank=True)
    meeting_password = models.CharField(max_length=100, blank=True)
    
    # Timestamps
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Additional data
    notes = models.TextField(blank=True)
    recording_url = models.URLField(blank=True)
    
    class Meta:
        ordering = ['-scheduled_at']
    
    def __str__(self):
        return f"{self.student.username} - {self.mock_interview.title} ({self.scheduled_at})"
    
    @property
    def is_upcoming(self):
        return self.scheduled_at > timezone.now() and self.status == 'scheduled'
    
    @property
    def is_past(self):
        return self.scheduled_at < timezone.now() or self.status in ['completed', 'cancelled', 'no_show']


class MockInterviewFeedback(models.Model):
    """Feedback for mock interview sessions"""
    RATING_CHOICES = [
        (1, 'Poor'),
        (2, 'Below Average'),
        (3, 'Average'),
        (4, 'Good'),
        (5, 'Excellent'),
    ]
    
    session = models.OneToOneField(MockInterviewSession, on_delete=models.CASCADE, related_name='feedback')
    interviewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mock_interview_feedback')
    
    # Overall ratings
    communication_skills = models.PositiveIntegerField(choices=RATING_CHOICES)
    technical_knowledge = models.PositiveIntegerField(choices=RATING_CHOICES)
    problem_solving = models.PositiveIntegerField(choices=RATING_CHOICES)
    confidence = models.PositiveIntegerField(choices=RATING_CHOICES)
    body_language = models.PositiveIntegerField(choices=RATING_CHOICES)
    overall_performance = models.PositiveIntegerField(choices=RATING_CHOICES)
    
    # Detailed feedback
    strengths = models.TextField(blank=True)
    areas_for_improvement = models.TextField(blank=True)
    technical_feedback = models.TextField(blank=True)
    behavioral_feedback = models.TextField(blank=True)
    specific_recommendations = models.TextField(blank=True)
    
    # Interview-specific feedback
    question_answering_ability = models.PositiveIntegerField(choices=RATING_CHOICES, default=3)
    clarity_of_thought = models.PositiveIntegerField(choices=RATING_CHOICES, default=3)
    time_management = models.PositiveIntegerField(choices=RATING_CHOICES, default=3)
    industry_knowledge = models.PositiveIntegerField(choices=RATING_CHOICES, default=3)
    
    # Additional notes
    general_notes = models.TextField(blank=True)
    recommended_preparation = models.TextField(blank=True)
    mock_interview_rating = models.PositiveIntegerField(choices=RATING_CHOICES, default=3)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Feedback for {self.session} by {self.interviewer.username}"
    
    @property
    def average_rating(self):
        ratings = [
            self.communication_skills,
            self.technical_knowledge,
            self.problem_solving,
            self.confidence,
            self.body_language,
            self.overall_performance,
            self.question_answering_ability,
            self.clarity_of_thought,
            self.time_management,
            self.industry_knowledge,
        ]
        return sum(ratings) / len(ratings)


class MockInterviewSlot(models.Model):
    """Available time slots for mock interviews"""
    interviewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mock_interview_slots')
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    is_available = models.BooleanField(default=True)
    max_sessions = models.PositiveIntegerField(default=1)
    current_bookings = models.PositiveIntegerField(default=0)
    
    # Slot details
    meeting_link = models.URLField(blank=True)
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['start_time']
    
    def __str__(self):
        return f"{self.interviewer.username} - {self.start_time.strftime('%Y-%m-%d %H:%M')}"
    
    @property
    def is_fully_booked(self):
        return self.current_bookings >= self.max_sessions
    
    @property
    def remaining_slots(self):
        return self.max_sessions - self.current_bookings


class MockInterviewRequest(models.Model):
    """Student requests for mock interviews"""
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    )
    
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mock_interview_requests')
    mock_interview = models.ForeignKey(MockInterview, on_delete=models.CASCADE, related_name='requests')
    preferred_datetime = models.DateTimeField()
    preferred_interviewer = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='preferred_mock_interviews'
    )
    
    # Request details
    motivation = models.TextField(blank=True)
    specific_areas = models.TextField(blank=True)  # Areas they want to focus on
    current_level = models.CharField(max_length=20, choices=MockInterview.DIFFICULTY_LEVELS, default='intermediate')
    
    # Status and assignment
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    assigned_interviewer = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='assigned_mock_interviews'
    )
    assigned_session = models.OneToOneField(
        MockInterviewSession, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='request'
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.student.username} - {self.mock_interview.title} ({self.status})"


class MockInterviewResource(models.Model):
    """Resources for mock interview preparation"""
    RESOURCE_TYPES = (
        ('video', 'Video'),
        ('article', 'Article'),
        ('document', 'Document'),
        ('practice_questions', 'Practice Questions'),
        ('tips', 'Tips & Guidelines'),
        ('sample_interviews', 'Sample Interviews'),
    )
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    resource_type = models.CharField(max_length=50, choices=RESOURCE_TYPES)
    category = models.ForeignKey(MockInterviewCategory, on_delete=models.CASCADE, related_name='resources')
    
    # Content
    content = models.TextField(blank=True)
    file = models.FileField(upload_to='mock_interview_resources/', blank=True, null=True)
    url = models.URLField(blank=True)
    
    # Metadata
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    view_count = models.PositiveIntegerField(default=0)
    
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-is_featured', '-created_at']
    
    def __str__(self):
        return self.title


class MockInterviewProgress(models.Model):
    """Track student's progress in mock interviews"""
    student = models.OneToOneField(User, on_delete=models.CASCADE, related_name='mock_interview_progress')
    
    # Statistics
    total_sessions = models.PositiveIntegerField(default=0)
    completed_sessions = models.PositiveIntegerField(default=0)
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    
    # Skill improvements
    communication_improvement = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    technical_improvement = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    confidence_improvement = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    
    # Goals and achievements
    current_goals = models.JSONField(default=list, blank=True)
    achievements = models.JSONField(default=list, blank=True)
    
    # Timestamps
    last_session = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.student.username} - Mock Interview Progress"
