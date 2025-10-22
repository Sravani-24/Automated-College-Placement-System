from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Portfolio(models.Model):
    """Student's portfolio"""
    student = models.OneToOneField(User, on_delete=models.CASCADE, related_name='portfolio')
    
    # Portfolio settings
    title = models.CharField(max_length=200, default="My Portfolio")
    description = models.TextField(blank=True)
    is_public = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    
    # Personal branding
    tagline = models.CharField(max_length=300, blank=True)
    profile_picture = models.ImageField(upload_to='portfolio/profile_pictures/', blank=True, null=True)
    cover_image = models.ImageField(upload_to='portfolio/cover_images/', blank=True, null=True)
    
    # Contact information
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    location = models.CharField(max_length=200, blank=True)
    
    # Social links
    linkedin_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    twitter_url = models.URLField(blank=True)
    website_url = models.URLField(blank=True)
    behance_url = models.URLField(blank=True)
    dribbble_url = models.URLField(blank=True)
    
    # Portfolio statistics
    view_count = models.PositiveIntegerField(default=0)
    like_count = models.PositiveIntegerField(default=0)
    share_count = models.PositiveIntegerField(default=0)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_viewed = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-updated_at']
    
    def __str__(self):
        return f"{self.student.username} - Portfolio"


class PortfolioProject(models.Model):
    """Projects in portfolio"""
    PROJECT_CATEGORIES = (
        ('web_development', 'Web Development'),
        ('mobile_development', 'Mobile Development'),
        ('data_science', 'Data Science'),
        ('machine_learning', 'Machine Learning'),
        ('artificial_intelligence', 'Artificial Intelligence'),
        ('blockchain', 'Blockchain'),
        ('game_development', 'Game Development'),
        ('ui_ux', 'UI/UX Design'),
        ('graphic_design', 'Graphic Design'),
        ('research', 'Research'),
        ('other', 'Other'),
    )
    
    PROJECT_STATUS = (
        ('completed', 'Completed'),
        ('in_progress', 'In Progress'),
        ('planned', 'Planned'),
        ('on_hold', 'On Hold'),
    )
    
    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='projects')
    
    # Project details
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=50, choices=PROJECT_CATEGORIES)
    status = models.CharField(max_length=20, choices=PROJECT_STATUS, default='completed')
    
    # Project content
    long_description = models.TextField(blank=True)
    technologies_used = models.JSONField(default=list, blank=True)  # List of technologies
    features = models.JSONField(default=list, blank=True)  # List of features
    
    # Media
    cover_image = models.ImageField(upload_to='portfolio/projects/covers/', blank=True, null=True)
    images = models.JSONField(default=list, blank=True)  # List of image URLs
    videos = models.JSONField(default=list, blank=True)  # List of video URLs
    
    # Links
    live_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    demo_url = models.URLField(blank=True)
    documentation_url = models.URLField(blank=True)
    
    # Project details
    team_size = models.PositiveIntegerField(default=1)
    role = models.CharField(max_length=200, blank=True)
    duration = models.CharField(max_length=100, blank=True)  # e.g., "3 months", "2 weeks"
    
    # Dates
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    
    # Project metrics
    view_count = models.PositiveIntegerField(default=0)
    like_count = models.PositiveIntegerField(default=0)
    
    # Additional information
    challenges = models.TextField(blank=True)
    learnings = models.TextField(blank=True)
    achievements = models.TextField(blank=True)
    
    # Settings
    is_featured = models.BooleanField(default=False)
    is_public = models.BooleanField(default=True)
    
    # Ordering
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['-order', '-end_date', '-start_date']
    
    def __str__(self):
        return f"{self.portfolio.student.username} - {self.title}"


class PortfolioSkill(models.Model):
    """Skills showcased in portfolio"""
    SKILL_CATEGORIES = (
        ('programming', 'Programming Languages'),
        ('frameworks', 'Frameworks & Libraries'),
        ('databases', 'Databases'),
        ('tools', 'Tools & Technologies'),
        ('design', 'Design Tools'),
        ('soft_skills', 'Soft Skills'),
        ('languages', 'Languages'),
        ('other', 'Other'),
    )
    
    SKILL_LEVELS = (
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'),
        ('expert', 'Expert'),
    )
    
    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='skills')
    
    # Skill details
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=50, choices=SKILL_CATEGORIES)
    proficiency_level = models.CharField(max_length=20, choices=SKILL_LEVELS)
    
    # Additional information
    years_of_experience = models.PositiveIntegerField(null=True, blank=True)
    description = models.TextField(blank=True)
    certifications = models.TextField(blank=True)
    
    # Visual representation
    proficiency_percentage = models.PositiveIntegerField(default=50)  # 0-100
    color = models.CharField(max_length=7, default='#007bff')  # Hex color code
    
    # Ordering
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['-order', 'name']
    
    def __str__(self):
        return f"{self.name} ({self.proficiency_level})"


class PortfolioExperience(models.Model):
    """Work experience in portfolio"""
    EXPERIENCE_TYPES = (
        ('full_time', 'Full-time'),
        ('part_time', 'Part-time'),
        ('contract', 'Contract'),
        ('internship', 'Internship'),
        ('freelance', 'Freelance'),
        ('volunteer', 'Volunteer'),
        ('project', 'Project'),
    )
    
    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='experiences')
    
    # Experience details
    title = models.CharField(max_length=200)
    company = models.CharField(max_length=200)
    location = models.CharField(max_length=200, blank=True)
    experience_type = models.CharField(max_length=50, choices=EXPERIENCE_TYPES)
    
    # Dates
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    is_current = models.BooleanField(default=False)
    
    # Description
    description = models.TextField()
    achievements = models.TextField(blank=True)
    skills_used = models.JSONField(default=list, blank=True)
    
    # Media
    company_logo = models.ImageField(upload_to='portfolio/company_logos/', blank=True, null=True)
    
    # Ordering
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['-order', '-end_date', '-start_date']
    
    def __str__(self):
        return f"{self.title} at {self.company}"


class PortfolioEducation(models.Model):
    """Education in portfolio"""
    DEGREE_TYPES = (
        ('bachelor', 'Bachelor\'s Degree'),
        ('master', 'Master\'s Degree'),
        ('phd', 'PhD'),
        ('diploma', 'Diploma'),
        ('certificate', 'Certificate'),
        ('other', 'Other'),
    )
    
    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='educations')
    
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
    
    # Media
    institution_logo = models.ImageField(upload_to='portfolio/institution_logos/', blank=True, null=True)
    
    # Ordering
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['-order', '-end_date', '-start_date']
    
    def __str__(self):
        return f"{self.degree} - {self.institution}"


class PortfolioAchievement(models.Model):
    """Achievements in portfolio"""
    ACHIEVEMENT_TYPES = (
        ('academic', 'Academic Achievement'),
        ('professional', 'Professional Achievement'),
        ('competition', 'Competition/Contest'),
        ('award', 'Award/Recognition'),
        ('publication', 'Publication'),
        ('patent', 'Patent'),
        ('certification', 'Certification'),
        ('other', 'Other'),
    )
    
    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='achievements')
    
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
    verification_document = models.FileField(upload_to='portfolio/achievements/', blank=True, null=True)
    
    # Media
    image = models.ImageField(upload_to='portfolio/achievements/images/', blank=True, null=True)
    
    # Ordering
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['-order', '-date']
    
    def __str__(self):
        return self.title


class PortfolioTestimonial(models.Model):
    """Testimonials for portfolio"""
    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='testimonials')
    
    # Testimonial details
    name = models.CharField(max_length=200)
    title = models.CharField(max_length=200, blank=True)
    company = models.CharField(max_length=200, blank=True)
    content = models.TextField()
    rating = models.PositiveIntegerField(default=5)  # 1-5 stars
    
    # Media
    photo = models.ImageField(upload_to='portfolio/testimonials/', blank=True, null=True)
    
    # Settings
    is_featured = models.BooleanField(default=False)
    is_public = models.BooleanField(default=True)
    
    # Ordering
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['-order', '-id']
    
    def __str__(self):
        return f"Testimonial from {self.name}"


class PortfolioView(models.Model):
    """Track portfolio views"""
    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='views')
    viewer_ip = models.GenericIPAddressField()
    user_agent = models.TextField(blank=True)
    referrer = models.URLField(blank=True)
    viewed_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-viewed_at']
    
    def __str__(self):
        return f"View of {self.portfolio.student.username} portfolio"


class PortfolioLike(models.Model):
    """Portfolio likes"""
    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='likes')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='portfolio_likes')
    liked_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['portfolio', 'user']
        ordering = ['-liked_at']
    
    def __str__(self):
        return f"{self.user.username} liked {self.portfolio.student.username} portfolio"


class PortfolioComment(models.Model):
    """Portfolio comments"""
    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='portfolio_comments')
    content = models.TextField()
    is_approved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Comment by {self.user.username} on {self.portfolio.student.username} portfolio"
