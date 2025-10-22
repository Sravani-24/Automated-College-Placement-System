from django.db import models
from django.contrib.auth.models import User
from students.models import Student


class LinkedInProfile(models.Model):
    """LinkedIn profile data for users"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='linkedin_profile')
    linkedin_id = models.CharField(max_length=100, unique=True)
    first_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100, blank=True)
    headline = models.CharField(max_length=200, blank=True)
    summary = models.TextField(blank=True)
    profile_url = models.URLField(blank=True)
    profile_picture_url = models.URLField(blank=True)
    location = models.CharField(max_length=200, blank=True)
    industry = models.CharField(max_length=100, blank=True)
    public_profile_url = models.URLField(blank=True)
    
    # Professional information
    current_position = models.CharField(max_length=200, blank=True)
    current_company = models.CharField(max_length=200, blank=True)
    experience_years = models.IntegerField(null=True, blank=True)
    
    # Contact information
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    
    # Social links
    website_url = models.URLField(blank=True)
    twitter_url = models.URLField(blank=True)
    
    # Sync information
    last_synced = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-last_synced']
    
    def __str__(self):
        return f"LinkedIn Profile: {self.user.username}"


class LinkedInExperience(models.Model):
    """LinkedIn work experience"""
    profile = models.ForeignKey(LinkedInProfile, on_delete=models.CASCADE, related_name='experiences')
    company_name = models.CharField(max_length=200)
    position_title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_current = models.BooleanField(default=False)
    location = models.CharField(max_length=200, blank=True)
    
    class Meta:
        ordering = ['-start_date']
    
    def __str__(self):
        return f"{self.position_title} at {self.company_name}"


class LinkedInEducation(models.Model):
    """LinkedIn education"""
    profile = models.ForeignKey(LinkedInProfile, on_delete=models.CASCADE, related_name='educations')
    school_name = models.CharField(max_length=200)
    degree = models.CharField(max_length=200, blank=True)
    field_of_study = models.CharField(max_length=200, blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    grade = models.CharField(max_length=50, blank=True)
    activities = models.TextField(blank=True)
    description = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-start_date']
    
    def __str__(self):
        return f"{self.degree} from {self.school_name}"


class LinkedInSkill(models.Model):
    """LinkedIn skills"""
    profile = models.ForeignKey(LinkedInProfile, on_delete=models.CASCADE, related_name='skills')
    skill_name = models.CharField(max_length=100)
    endorsements_count = models.IntegerField(default=0)
    
    class Meta:
        unique_together = ['profile', 'skill_name']
        ordering = ['-endorsements_count', 'skill_name']
    
    def __str__(self):
        return f"{self.skill_name} ({self.endorsements_count} endorsements)"


class LinkedInConnection(models.Model):
    """LinkedIn connections"""
    profile = models.ForeignKey(LinkedInProfile, on_delete=models.CASCADE, related_name='connections')
    connected_profile = models.ForeignKey(LinkedInProfile, on_delete=models.CASCADE, related_name='connected_by')
    connection_date = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['profile', 'connected_profile']
    
    def __str__(self):
        return f"{self.profile.user.username} -> {self.connected_profile.user.username}"






