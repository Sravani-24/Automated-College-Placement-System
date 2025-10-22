from django.db import models
from django.contrib.auth.models import User
from students.models import Student


class AssessmentCategory(models.Model):
    """Categories for different types of assessments"""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name


class Assessment(models.Model):
    """Base assessment model"""
    ASSESSMENT_TYPES = (
        ('coding', 'Coding Test'),
        ('technical', 'Technical Quiz'),
        ('soft_skills', 'Soft Skills Assessment'),
        ('mock_interview', 'Mock Interview'),
    )
    
    DIFFICULTY_LEVELS = (
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
        ('expert', 'Expert'),
    )
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    assessment_type = models.CharField(max_length=20, choices=ASSESSMENT_TYPES)
    category = models.ForeignKey(AssessmentCategory, on_delete=models.CASCADE, related_name='assessments')
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_LEVELS, default='medium')
    duration_minutes = models.PositiveIntegerField(help_text="Duration in minutes")
    max_attempts = models.PositiveIntegerField(default=3)
    passing_score = models.PositiveIntegerField(default=60, help_text="Passing percentage")
    external_link = models.URLField(blank=True, null=True, help_text="External assessment link (optional)")
    is_external = models.BooleanField(default=False, help_text="Check if this is an external assessment")
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} ({self.get_assessment_type_display()})"


class Question(models.Model):
    """Questions for assessments"""
    QUESTION_TYPES = (
        ('multiple_choice', 'Multiple Choice'),
        ('coding', 'Coding Problem'),
        ('essay', 'Essay Question'),
        ('true_false', 'True/False'),
        ('fill_blank', 'Fill in the Blank'),
    )
    
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name='questions')
    question_text = models.TextField()
    question_type = models.CharField(max_length=20, choices=QUESTION_TYPES)
    points = models.PositiveIntegerField(default=1)
    order = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['order']
    
    def __str__(self):
        return f"Q{self.order}: {self.question_text[:50]}..."


class QuestionOption(models.Model):
    """Options for multiple choice questions"""
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='options')
    option_text = models.TextField()
    is_correct = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=1)
    
    class Meta:
        ordering = ['order']
    
    def __str__(self):
        return f"{self.question.question_text[:30]}... - {self.option_text[:30]}..."


class CodingTestCase(models.Model):
    """Test cases for coding questions"""
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='test_cases')
    input_data = models.TextField()
    expected_output = models.TextField()
    is_hidden = models.BooleanField(default=False, help_text="Hidden test case")
    points = models.PositiveIntegerField(default=1)
    
    def __str__(self):
        return f"Test case for {self.question.question_text[:30]}..."


class AssessmentAttempt(models.Model):
    """Student attempts at assessments"""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='assessment_attempts')
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name='attempts')
    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    score = models.PositiveIntegerField(null=True, blank=True)
    percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    is_passed = models.BooleanField(default=False)
    time_taken_minutes = models.PositiveIntegerField(null=True, blank=True)
    
    class Meta:
        unique_together = ['student', 'assessment']
        ordering = ['-submitted_at']
    
    def __str__(self):
        return f"{self.student.name} - {self.assessment.title} ({self.percentage}%)"


class Answer(models.Model):
    """Student answers to questions"""
    attempt = models.ForeignKey(AssessmentAttempt, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    answer_text = models.TextField(blank=True)
    selected_options = models.ManyToManyField(QuestionOption, blank=True)
    is_correct = models.BooleanField(default=False)
    points_earned = models.PositiveIntegerField(default=0)
    submitted_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['attempt', 'question']
    
    def __str__(self):
        return f"{self.attempt.student.name} - {self.question.question_text[:30]}..."


class SoftSkillsQuestion(models.Model):
    """Soft skills assessment questions"""
    CATEGORIES = (
        ('communication', 'Communication'),
        ('leadership', 'Leadership'),
        ('teamwork', 'Teamwork'),
        ('problem_solving', 'Problem Solving'),
        ('time_management', 'Time Management'),
        ('adaptability', 'Adaptability'),
    )
    
    question_text = models.TextField()
    category = models.CharField(max_length=20, choices=CATEGORIES)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.get_category_display()}: {self.question_text[:50]}..."


class SoftSkillsResponse(models.Model):
    """Student responses to soft skills questions"""
    RATING_CHOICES = (
        (1, 'Strongly Disagree'),
        (2, 'Disagree'),
        (3, 'Neutral'),
        (4, 'Agree'),
        (5, 'Strongly Agree'),
    )
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='soft_skills_responses')
    question = models.ForeignKey(SoftSkillsQuestion, on_delete=models.CASCADE)
    rating = models.PositiveIntegerField(choices=RATING_CHOICES)
    response_text = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['student', 'question']
    
    def __str__(self):
        return f"{self.student.name} - {self.question.category}: {self.rating}"


class MockInterview(models.Model):
    """Mock interview sessions"""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='mock_interviews')
    interviewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mock_interviews_conducted')
    scheduled_at = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(default=60)
    status = models.CharField(max_length=20, choices=[
        ('scheduled', 'Scheduled'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ], default='scheduled')
    feedback = models.TextField(blank=True)
    overall_rating = models.PositiveIntegerField(null=True, blank=True, help_text="Rating out of 10")
    technical_rating = models.PositiveIntegerField(null=True, blank=True)
    communication_rating = models.PositiveIntegerField(null=True, blank=True)
    problem_solving_rating = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.student.name} - {self.scheduled_at.strftime('%Y-%m-%d %H:%M')}"