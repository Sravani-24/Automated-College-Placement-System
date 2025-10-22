from django.db import models
from django.contrib.auth.models import User
from students.models import Student
from companies.models import Company
from applications.models import Application


class PlacementDrive(models.Model):
    """Placement drives scheduled by admin"""
    DRIVE_TYPES = (
        ('placement', 'Placement Drive'),
        ('internship', 'Internship Drive'),
        ('pre_placement', 'Pre-Placement Talk'),
        ('pool_campus', 'Pool Campus Drive'),
    )
    
    STATUS_CHOICES = (
        ('scheduled', 'Scheduled'),
        ('ongoing', 'Ongoing'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    )
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    drive_type = models.CharField(max_length=20, choices=DRIVE_TYPES)
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='placement_drives')
    scheduled_date = models.DateTimeField()
    end_date = models.DateTimeField(null=True, blank=True)
    venue = models.CharField(max_length=200)
    max_participants = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='scheduled')
    eligibility_criteria = models.TextField(blank=True)
    selection_process = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='schedule_placement_drives')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-scheduled_date']
    
    def __str__(self):
        return f"{self.title} - {self.company.name}"


class DriveRegistration(models.Model):
    """Student registrations for placement drives"""
    drive = models.ForeignKey(PlacementDrive, on_delete=models.CASCADE, related_name='registrations')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='drive_registrations')
    registered_at = models.DateTimeField(auto_now_add=True)
    is_shortlisted = models.BooleanField(default=False)
    shortlist_round = models.CharField(max_length=50, blank=True)
    
    class Meta:
        unique_together = ['drive', 'student']
        ordering = ['-registered_at']
    
    def __str__(self):
        return f"{self.student.name} - {self.drive.title}"


class InterviewRound(models.Model):
    """Interview rounds for placement drives"""
    ROUND_TYPES = (
        ('aptitude', 'Aptitude Test'),
        ('technical', 'Technical Round'),
        ('hr', 'HR Round'),
        ('group_discussion', 'Group Discussion'),
        ('presentation', 'Presentation'),
        ('case_study', 'Case Study'),
        ('final', 'Final Interview'),
    )
    
    drive = models.ForeignKey(PlacementDrive, on_delete=models.CASCADE, related_name='interview_rounds')
    round_name = models.CharField(max_length=100)
    round_type = models.CharField(max_length=20, choices=ROUND_TYPES)
    scheduled_date = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(default=60)
    venue = models.CharField(max_length=200)
    max_candidates = models.PositiveIntegerField(null=True, blank=True)
    instructions = models.TextField(blank=True)
    is_mandatory = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['order', 'scheduled_date']
    
    def __str__(self):
        return f"{self.drive.title} - {self.round_name}"


class RoundParticipation(models.Model):
    """Student participation in interview rounds"""
    round = models.ForeignKey(InterviewRound, on_delete=models.CASCADE, related_name='participations')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='round_participations')
    is_present = models.BooleanField(default=False)
    attended_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    
    class Meta:
        unique_together = ['round', 'student']
    
    def __str__(self):
        return f"{self.student.name} - {self.round.round_name}"


class InterviewFeedback(models.Model):
    """Interview feedback from companies"""
    RATING_CHOICES = (
        (1, 'Poor'),
        (2, 'Fair'),
        (3, 'Good'),
        (4, 'Very Good'),
        (5, 'Excellent'),
    )
    
    DECISION_CHOICES = (
        ('selected', 'Selected'),
        ('rejected', 'Rejected'),
        ('on_hold', 'On Hold'),
        ('next_round', 'Next Round'),
    )
    
    round = models.ForeignKey(InterviewRound, on_delete=models.CASCADE, related_name='feedbacks')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='interview_feedbacks')
    interviewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='interview_feedbacks_conducted')
    
    # Technical Skills
    technical_knowledge = models.PositiveIntegerField(choices=RATING_CHOICES, null=True, blank=True)
    problem_solving = models.PositiveIntegerField(choices=RATING_CHOICES, null=True, blank=True)
    coding_skills = models.PositiveIntegerField(choices=RATING_CHOICES, null=True, blank=True)
    
    # Soft Skills
    communication = models.PositiveIntegerField(choices=RATING_CHOICES, null=True, blank=True)
    confidence = models.PositiveIntegerField(choices=RATING_CHOICES, null=True, blank=True)
    attitude = models.PositiveIntegerField(choices=RATING_CHOICES, null=True, blank=True)
    teamwork = models.PositiveIntegerField(choices=RATING_CHOICES, null=True, blank=True)
    
    # Overall Assessment
    overall_rating = models.PositiveIntegerField(choices=RATING_CHOICES)
    decision = models.CharField(max_length=20, choices=DECISION_CHOICES)
    feedback_text = models.TextField()
    strengths = models.TextField(blank=True)
    areas_for_improvement = models.TextField(blank=True)
    
    # Additional Information
    interview_duration = models.PositiveIntegerField(null=True, blank=True, help_text="Duration in minutes")
    additional_notes = models.TextField(blank=True)
    
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['round', 'student', 'interviewer']
        ordering = ['-submitted_at']
    
    def __str__(self):
        return f"{self.student.name} - {self.round.round_name} - {self.get_decision_display()}"
    
    @property
    def average_rating(self):
        """Calculate average rating"""
        ratings = [
            self.technical_knowledge, self.problem_solving, self.coding_skills,
            self.communication, self.confidence, self.attitude, self.teamwork
        ]
        valid_ratings = [r for r in ratings if r is not None]
        return sum(valid_ratings) / len(valid_ratings) if valid_ratings else 0


class JobHistory(models.Model):
    """Historical record of recruitment drives and selected candidates"""
    drive = models.ForeignKey(PlacementDrive, on_delete=models.CASCADE, related_name='job_history')
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='job_history')
    
    # Drive Statistics
    total_applications = models.PositiveIntegerField(default=0)
    shortlisted_candidates = models.PositiveIntegerField(default=0)
    interviewed_candidates = models.PositiveIntegerField(default=0)
    selected_candidates = models.PositiveIntegerField(default=0)
    offers_made = models.PositiveIntegerField(default=0)
    offers_accepted = models.PositiveIntegerField(default=0)
    
    # Financial Information
    package_offered = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    total_packages_value = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    
    # Timeline
    drive_started_at = models.DateTimeField()
    drive_completed_at = models.DateTimeField(null=True, blank=True)
    duration_days = models.PositiveIntegerField(null=True, blank=True)
    
    # Additional Information
    special_notes = models.TextField(blank=True)
    success_rate = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-drive_started_at']
    
    def __str__(self):
        return f"{self.company.name} - {self.drive.title} ({self.drive_started_at.year})"
    
    def calculate_success_rate(self):
        """Calculate success rate"""
        if self.total_applications > 0:
            return (self.selected_candidates / self.total_applications) * 100
        return 0


class SelectedCandidate(models.Model):
    """Candidates selected in placement drives"""
    job_history = models.ForeignKey(JobHistory, on_delete=models.CASCADE, related_name='candidates_selected')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='selections')
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name='selections')
    
    # Selection Details
    package_offered = models.DecimalField(max_digits=10, decimal_places=2)
    job_role = models.CharField(max_length=200)
    joining_date = models.DateField(null=True, blank=True)
    offer_letter_sent = models.BooleanField(default=False)
    offer_accepted = models.BooleanField(default=False)
    offer_declined = models.BooleanField(default=False)
    
    # Additional Information
    selection_round = models.CharField(max_length=100, blank=True)
    special_notes = models.TextField(blank=True)
    
    selected_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['job_history', 'student']
        ordering = ['-selected_at']
    
    def __str__(self):
        return f"{self.student.name} - {self.job_role} - {self.package_offered} LPA"


class DriveNotification(models.Model):
    """Notifications for placement drives"""
    NOTIFICATION_TYPES = (
        ('drive_announced', 'Drive Announced'),
        ('registration_open', 'Registration Open'),
        ('registration_closed', 'Registration Closed'),
        ('shortlist_released', 'Shortlist Released'),
        ('round_scheduled', 'Round Scheduled'),
        ('results_released', 'Results Released'),
        ('offer_made', 'Offer Made'),
    )
    
    drive = models.ForeignKey(PlacementDrive, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=30, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    target_audience = models.CharField(max_length=50, choices=[
        ('all_students', 'All Students'),
        ('registered_students', 'Registered Students'),
        ('shortlisted_students', 'Shortlisted Students'),
        ('selected_students', 'Selected Students'),
    ])
    is_sent = models.BooleanField(default=False)
    sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.drive.title} - {self.get_notification_type_display()}"
