from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Notification(models.Model):
    """In-app notifications system"""
    NOTIFICATION_TYPES = (
        ('job_posted', 'New Job Posted'),
        ('application_status', 'Application Status Update'),
        ('interview_scheduled', 'Interview Scheduled'),
        ('offer_received', 'Offer Received'),
        ('announcement', 'General Announcement'),
        ('reminder', 'Reminder'),
        ('system', 'System Notification'),
    )
    
    PRIORITY_LEVELS = (
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    )
    
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=50, choices=NOTIFICATION_TYPES)
    priority = models.CharField(max_length=20, choices=PRIORITY_LEVELS, default='medium')
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)
    action_url = models.URLField(blank=True, null=True)
    related_object_id = models.PositiveIntegerField(null=True, blank=True)
    related_object_type = models.CharField(max_length=100, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.recipient.username} - {self.title}"
    
    def mark_as_read(self):
        self.is_read = True
        self.read_at = timezone.now()
        self.save()


class Announcement(models.Model):
    """System-wide announcements"""
    ANNOUNCEMENT_TYPES = (
        ('general', 'General'),
        ('placement', 'Placement Related'),
        ('academic', 'Academic'),
        ('event', 'Event'),
        ('urgent', 'Urgent'),
    )
    
    TARGET_AUDIENCES = (
        ('all', 'All Users'),
        ('students', 'Students Only'),
        ('companies', 'Companies Only'),
        ('admins', 'Admins Only'),
        ('specific_dept', 'Specific Department'),
    )
    
    title = models.CharField(max_length=200)
    content = models.TextField()
    announcement_type = models.CharField(max_length=50, choices=ANNOUNCEMENT_TYPES)
    target_audience = models.CharField(max_length=50, choices=TARGET_AUDIENCES)
    target_department = models.CharField(max_length=100, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    is_pinned = models.BooleanField(default=False)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-is_pinned', '-created_at']
    
    def __str__(self):
        return self.title


class SMSLog(models.Model):
    """SMS sending logs"""
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('sent', 'Sent'),
        ('delivered', 'Delivered'),
        ('failed', 'Failed'),
    )
    
    recipient_phone = models.CharField(max_length=20)
    message = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    sent_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"SMS to {self.recipient_phone} - {self.status}"


class WhatsAppLog(models.Model):
    """WhatsApp message logs"""
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('sent', 'Sent'),
        ('delivered', 'Delivered'),
        ('read', 'Read'),
        ('failed', 'Failed'),
    )
    
    recipient_phone = models.CharField(max_length=20)
    message = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    sent_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    read_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"WhatsApp to {self.recipient_phone} - {self.status}"


class EmailTemplate(models.Model):
    """Email templates for different notification types"""
    TEMPLATE_TYPES = (
        ('job_posted', 'Job Posted'),
        ('application_status', 'Application Status'),
        ('interview_scheduled', 'Interview Scheduled'),
        ('offer_received', 'Offer Received'),
        ('announcement', 'Announcement'),
        ('reminder', 'Reminder'),
        ('mass_campaign', 'Mass Campaign'),
    )
    
    name = models.CharField(max_length=200)
    template_type = models.CharField(max_length=50, choices=TEMPLATE_TYPES)
    subject = models.CharField(max_length=300)
    body_html = models.TextField()
    body_text = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.name


class MassEmailCampaign(models.Model):
    """Mass email campaigns with advanced targeting"""
    CAMPAIGN_TYPES = (
        ('announcement', 'General Announcement'),
        ('job_alert', 'Job Alert'),
        ('placement_update', 'Placement Update'),
        ('event_notification', 'Event Notification'),
        ('custom', 'Custom Campaign'),
    )
    
    TARGET_OPTIONS = (
        ('all_students', 'All Students'),
        ('all_companies', 'All Companies'),
        ('all_users', 'All Users'),
        ('department_wise', 'Department Wise'),
        ('cgpa_based', 'CGPA Based'),
        ('status_based', 'Status Based'),
        ('custom_list', 'Custom List'),
    )
    
    name = models.CharField(max_length=200)
    campaign_type = models.CharField(max_length=50, choices=CAMPAIGN_TYPES)
    subject = models.CharField(max_length=300)
    message = models.TextField()
    html_message = models.TextField(blank=True)
    
    # Targeting options
    target_option = models.CharField(max_length=50, choices=TARGET_OPTIONS)
    target_departments = models.JSONField(default=list, blank=True, help_text="List of departments for department-wise targeting")
    min_cgpa = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    max_cgpa = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    target_status = models.CharField(max_length=50, blank=True, help_text="Student status (placed/unplaced)")
    custom_recipients = models.JSONField(default=list, blank=True, help_text="List of email addresses for custom targeting")
    
    # Campaign settings
    is_scheduled = models.BooleanField(default=False)
    scheduled_at = models.DateTimeField(null=True, blank=True)
    is_sent = models.BooleanField(default=False)
    sent_at = models.DateTimeField(null=True, blank=True)
    
    # Statistics
    total_recipients = models.PositiveIntegerField(default=0)
    emails_sent = models.PositiveIntegerField(default=0)
    emails_failed = models.PositiveIntegerField(default=0)
    
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='email_campaigns')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} - {self.get_campaign_type_display()}"
    
    def get_recipient_count(self):
        """Calculate total recipients based on targeting options"""
        from students.models import Student
        from companies.models import Company
        
        if self.target_option == 'all_students':
            return Student.objects.count()
        elif self.target_option == 'all_companies':
            return Company.objects.count()
        elif self.target_option == 'all_users':
            return User.objects.count()
        elif self.target_option == 'department_wise':
            return Student.objects.filter(dept__in=self.target_departments).count()
        elif self.target_option == 'cgpa_based':
            queryset = Student.objects.all()
            if self.min_cgpa:
                queryset = queryset.filter(cgpa__gte=self.min_cgpa)
            if self.max_cgpa:
                queryset = queryset.filter(cgpa__lte=self.max_cgpa)
            return queryset.count()
        elif self.target_option == 'status_based':
            return Student.objects.filter(status=self.target_status).count()
        elif self.target_option == 'custom_list':
            return len(self.custom_recipients)
        
        return 0


class EmailCampaignLog(models.Model):
    """Log of individual emails sent in campaigns"""
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('sent', 'Sent'),
        ('failed', 'Failed'),
        ('bounced', 'Bounced'),
    )
    
    campaign = models.ForeignKey(MassEmailCampaign, on_delete=models.CASCADE, related_name='email_logs')
    recipient_email = models.EmailField()
    recipient_name = models.CharField(max_length=200, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    sent_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)
    opened_at = models.DateTimeField(null=True, blank=True)
    clicked_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-sent_at']
        unique_together = ['campaign', 'recipient_email']
    
    def __str__(self):
        return f"{self.campaign.name} - {self.recipient_email} - {self.status}"


class CommunicationPreference(models.Model):
    """User communication preferences"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='comm_preferences')
    email_notifications = models.BooleanField(default=True)
    sms_notifications = models.BooleanField(default=False)
    whatsapp_notifications = models.BooleanField(default=False)
    in_app_notifications = models.BooleanField(default=True)
    
    # Specific notification preferences
    job_alerts = models.BooleanField(default=True)
    application_updates = models.BooleanField(default=True)
    interview_reminders = models.BooleanField(default=True)
    offer_notifications = models.BooleanField(default=True)
    general_announcements = models.BooleanField(default=True)
    
    phone_number = models.CharField(max_length=20, blank=True)
    whatsapp_number = models.CharField(max_length=20, blank=True)
    
    def __str__(self):
        return f"{self.user.username} - Communication Preferences"
