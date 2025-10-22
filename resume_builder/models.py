from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class ResumeTemplate(models.Model):
    """Resume templates for students"""
    TEMPLATE_CATEGORIES = (
        ('modern', 'Modern'),
        ('classic', 'Classic'),
        ('creative', 'Creative'),
        ('minimalist', 'Minimalist'),
        ('professional', 'Professional'),
    )
    
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=50, choices=TEMPLATE_CATEGORIES)
    
    # Template files
    html_template = models.TextField()
    css_template = models.TextField()
    preview_image = models.ImageField(upload_to='resume_templates/previews/', blank=True, null=True)
    
    # Settings
    is_active = models.BooleanField(default=True)
    is_premium = models.BooleanField(default=False)
    is_featured = models.BooleanField(default=False)
    
    # Metadata
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-is_featured', '-created_at']
    
    def __str__(self):
        return self.name


class StudentResume(models.Model):
    """Student's resume data"""
    student = models.OneToOneField(User, on_delete=models.CASCADE, related_name='resume')
    template = models.ForeignKey(ResumeTemplate, on_delete=models.CASCADE, related_name='resumes', null=True, blank=True)
    
    # Personal Information
    full_name = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    pincode = models.CharField(max_length=10, blank=True)
    
    # Professional Summary
    professional_summary = models.TextField(blank=True)
    career_objective = models.TextField(blank=True)
    
    # Social Links
    linkedin_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    portfolio_url = models.URLField(blank=True)
    website_url = models.URLField(blank=True)
    
    # Additional Information
    date_of_birth = models.DateField(null=True, blank=True)
    nationality = models.CharField(max_length=100, blank=True)
    languages = models.JSONField(default=list, blank=True)  # [{'language': 'English', 'proficiency': 'Fluent'}]
    interests = models.TextField(blank=True)
    
    # Additional fields for comprehensive resume
    summary = models.TextField(blank=True, help_text="Professional summary or objective")
    coursework = models.TextField(blank=True, help_text="Relevant coursework")
    additional_info = models.TextField(blank=True, help_text="Any additional information")
    
    # Resume Settings
    is_public = models.BooleanField(default=False)
    is_primary = models.BooleanField(default=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_exported = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-updated_at']
    
    def __str__(self):
        return f"{self.student.username} - Resume"


class Education(models.Model):
    """Education details for resume"""
    DEGREE_TYPES = (
        ('bachelor', 'Bachelor\'s Degree'),
        ('master', 'Master\'s Degree'),
        ('phd', 'PhD'),
        ('diploma', 'Diploma'),
        ('certificate', 'Certificate'),
        ('other', 'Other'),
    )
    
    resume = models.ForeignKey(StudentResume, on_delete=models.CASCADE, related_name='educations')
    
    # Education details
    degree = models.CharField(max_length=100)
    degree_type = models.CharField(max_length=50, choices=DEGREE_TYPES)
    field_of_study = models.CharField(max_length=200)
    institution = models.CharField(max_length=200)
    location = models.CharField(max_length=200, blank=True)
    
    # Dates
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    is_current = models.BooleanField(default=False)
    
    # Academic details
    gpa = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    max_gpa = models.DecimalField(max_digits=4, decimal_places=2, default=10.0)
    percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    # Additional information
    description = models.TextField(blank=True)
    achievements = models.TextField(blank=True)
    relevant_coursework = models.TextField(blank=True)
    
    # Ordering
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['-order', '-end_date', '-start_date']
    
    def __str__(self):
        return f"{self.degree} - {self.institution}"


class WorkExperience(models.Model):
    """Work experience for resume"""
    EMPLOYMENT_TYPES = (
        ('full_time', 'Full-time'),
        ('part_time', 'Part-time'),
        ('contract', 'Contract'),
        ('internship', 'Internship'),
        ('freelance', 'Freelance'),
        ('volunteer', 'Volunteer'),
    )
    
    resume = models.ForeignKey(StudentResume, on_delete=models.CASCADE, related_name='work_experiences')
    
    # Job details
    job_title = models.CharField(max_length=200)
    company_name = models.CharField(max_length=200)
    company_location = models.CharField(max_length=200, blank=True)
    employment_type = models.CharField(max_length=50, choices=EMPLOYMENT_TYPES)
    
    # Dates
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    is_current = models.BooleanField(default=False)
    
    # Job description
    description = models.TextField()
    achievements = models.TextField(blank=True)
    skills_used = models.JSONField(default=list, blank=True)  # List of skills
    
    # Ordering
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['-order', '-end_date', '-start_date']
    
    def __str__(self):
        return f"{self.job_title} at {self.company_name}"


class Project(models.Model):
    """Projects for resume"""
    PROJECT_TYPES = (
        ('academic', 'Academic Project'),
        ('personal', 'Personal Project'),
        ('professional', 'Professional Project'),
        ('open_source', 'Open Source'),
        ('hackathon', 'Hackathon'),
        ('research', 'Research Project'),
    )
    
    resume = models.ForeignKey(StudentResume, on_delete=models.CASCADE, related_name='projects')
    
    # Project details
    title = models.CharField(max_length=200)
    project_type = models.CharField(max_length=50, choices=PROJECT_TYPES)
    description = models.TextField()
    
    # Links and media
    project_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    demo_url = models.URLField(blank=True)
    image = models.ImageField(upload_to='resume_projects/', blank=True, null=True)
    
    # Technical details
    technologies_used = models.JSONField(default=list, blank=True)  # List of technologies
    team_size = models.PositiveIntegerField(default=1)
    role = models.CharField(max_length=200, blank=True)
    
    # Dates
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    is_ongoing = models.BooleanField(default=False)
    
    # Additional information
    achievements = models.TextField(blank=True)
    challenges = models.TextField(blank=True)
    learnings = models.TextField(blank=True)
    
    # Ordering
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['-order', '-end_date', '-start_date']
    
    def __str__(self):
        return self.title


class Skill(models.Model):
    """Skills for resume"""
    SKILL_CATEGORIES = (
        ('technical', 'Technical Skills'),
        ('programming', 'Programming Languages'),
        ('framework', 'Frameworks & Libraries'),
        ('database', 'Databases'),
        ('tools', 'Tools & Technologies'),
        ('soft', 'Soft Skills'),
        ('language', 'Languages'),
        ('other', 'Other'),
    )
    
    SKILL_LEVELS = (
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'),
        ('expert', 'Expert'),
    )
    
    resume = models.ForeignKey(StudentResume, on_delete=models.CASCADE, related_name='skills')
    
    # Skill details
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=50, choices=SKILL_CATEGORIES)
    proficiency_level = models.CharField(max_length=20, choices=SKILL_LEVELS)
    
    # Additional information
    years_of_experience = models.PositiveIntegerField(null=True, blank=True)
    description = models.TextField(blank=True)
    certifications = models.TextField(blank=True)
    
    # Ordering
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['-order', 'name']
    
    def __str__(self):
        return f"{self.name} ({self.proficiency_level})"


class Certification(models.Model):
    """Certifications for resume"""
    resume = models.ForeignKey(StudentResume, on_delete=models.CASCADE, related_name='certifications')
    
    # Certification details
    name = models.CharField(max_length=200)
    issuing_organization = models.CharField(max_length=200)
    credential_id = models.CharField(max_length=100, blank=True)
    credential_url = models.URLField(blank=True)
    
    # Dates
    issue_date = models.DateField()
    expiry_date = models.DateField(null=True, blank=True)
    is_expired = models.BooleanField(default=False)
    
    # Additional information
    description = models.TextField(blank=True)
    skills_covered = models.JSONField(default=list, blank=True)
    
    # Ordering
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['-order', '-issue_date']
    
    def __str__(self):
        return f"{self.name} - {self.issuing_organization}"


class Achievement(models.Model):
    """Achievements for resume"""
    ACHIEVEMENT_TYPES = (
        ('academic', 'Academic Achievement'),
        ('professional', 'Professional Achievement'),
        ('competition', 'Competition/Contest'),
        ('award', 'Award/Recognition'),
        ('publication', 'Publication'),
        ('patent', 'Patent'),
        ('other', 'Other'),
    )
    
    resume = models.ForeignKey(StudentResume, on_delete=models.CASCADE, related_name='achievements')
    
    # Achievement details
    title = models.CharField(max_length=200)
    achievement_type = models.CharField(max_length=50, choices=ACHIEVEMENT_TYPES)
    description = models.TextField()
    
    # Dates
    date = models.DateField()
    
    # Additional information
    organization = models.CharField(max_length=200, blank=True)
    location = models.CharField(max_length=200, blank=True)
    url = models.URLField(blank=True)
    verification_document = models.FileField(upload_to='achievements/', blank=True, null=True)
    
    # Ordering
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['-order', '-date']
    
    def __str__(self):
        return self.title


class ResumeExport(models.Model):
    """Resume export history"""
    EXPORT_FORMATS = (
        ('pdf', 'PDF'),
        ('docx', 'Word Document'),
        ('html', 'HTML'),
        ('txt', 'Plain Text'),
    )
    
    resume = models.ForeignKey(StudentResume, on_delete=models.CASCADE, related_name='exports')
    export_format = models.CharField(max_length=10, choices=EXPORT_FORMATS)
    file_path = models.CharField(max_length=500)
    file_size = models.PositiveIntegerField(null=True, blank=True)
    
    # Export settings
    include_photo = models.BooleanField(default=False)
    include_contact_info = models.BooleanField(default=True)
    include_social_links = models.BooleanField(default=True)
    include_references = models.BooleanField(default=False)
    
    # Timestamps
    exported_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-exported_at']
    
    def __str__(self):
        return f"{self.resume.student.username} - {self.export_format.upper()} ({self.exported_at})"


class ResumeSection(models.Model):
    """Customizable resume sections"""
    SECTION_TYPES = (
        ('personal_info', 'Personal Information'),
        ('summary', 'Professional Summary'),
        ('education', 'Education'),
        ('experience', 'Work Experience'),
        ('projects', 'Projects'),
        ('skills', 'Skills'),
        ('certifications', 'Certifications'),
        ('achievements', 'Achievements'),
        ('interests', 'Interests'),
        ('references', 'References'),
        ('custom', 'Custom Section'),
    )
    
    resume = models.ForeignKey(StudentResume, on_delete=models.CASCADE, related_name='sections')
    
    # Section details
    section_type = models.CharField(max_length=50, choices=SECTION_TYPES)
    title = models.CharField(max_length=200)
    content = models.TextField(blank=True)
    is_visible = models.BooleanField(default=True)
    
    # Ordering
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['order']
    
    def __str__(self):
        return f"{self.resume.student.username} - {self.title}"
