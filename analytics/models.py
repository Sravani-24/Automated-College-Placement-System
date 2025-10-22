from django.db import models
from django.contrib.auth.models import User
from students.models import Student
from companies.models import Company
from applications.models import Application
from django.utils import timezone


class AnalyticsSnapshot(models.Model):
    """Store daily analytics snapshots for trend analysis"""
    date = models.DateField(unique=True)
    total_students = models.IntegerField(default=0)
    placed_students = models.IntegerField(default=0)
    unplaced_students = models.IntegerField(default=0)
    total_companies = models.IntegerField(default=0)
    total_applications = models.IntegerField(default=0)
    total_jobs = models.IntegerField(default=0)
    avg_package = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    max_package = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    min_package = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f"Analytics Snapshot - {self.date}"


class DepartmentAnalytics(models.Model):
    """Department-wise analytics for trend analysis"""
    snapshot = models.ForeignKey(AnalyticsSnapshot, on_delete=models.CASCADE, related_name='department_data')
    department = models.CharField(max_length=100)
    total_students = models.IntegerField(default=0)
    placed_students = models.IntegerField(default=0)
    placement_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    avg_package = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    total_applications = models.IntegerField(default=0)

    class Meta:
        unique_together = ['snapshot', 'department']

    def __str__(self):
        return f"{self.department} - {self.snapshot.date}"


class CompanyAnalytics(models.Model):
    """Company-wise analytics for trend analysis"""
    snapshot = models.ForeignKey(AnalyticsSnapshot, on_delete=models.CASCADE, related_name='company_data')
    company_name = models.CharField(max_length=200)
    total_jobs = models.IntegerField(default=0)
    total_applications = models.IntegerField(default=0)
    total_hires = models.IntegerField(default=0)
    avg_package = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    class Meta:
        unique_together = ['snapshot', 'company_name']

    def __str__(self):
        return f"{self.company_name} - {self.snapshot.date}"


class SkillDemand(models.Model):
    """Track skill demand trends"""
    skill_name = models.CharField(max_length=100, unique=True)
    demand_count = models.IntegerField(default=0)
    last_updated = models.DateTimeField(auto_now=True)
    is_trending = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.skill_name} (Demand: {self.demand_count})"


class PlacementTrend(models.Model):
    """Track placement trends over time"""
    year = models.IntegerField()
    month = models.IntegerField()
    total_placements = models.IntegerField(default=0)
    avg_package = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    top_company = models.CharField(max_length=200, blank=True)
    top_department = models.CharField(max_length=100, blank=True)

    class Meta:
        unique_together = ['year', 'month']
        ordering = ['-year', '-month']

    def __str__(self):
        return f"Trend - {self.year}-{self.month:02d}"


class ReportTemplate(models.Model):
    """Predefined report templates"""
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    template_type = models.CharField(max_length=50, choices=[
        ('placement_summary', 'Placement Summary'),
        ('department_wise', 'Department-wise Analysis'),
        ('company_wise', 'Company-wise Analysis'),
        ('skill_analysis', 'Skill Analysis'),
        ('trend_analysis', 'Trend Analysis'),
    ])
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class GeneratedReport(models.Model):
    """Store generated reports"""
    template = models.ForeignKey(ReportTemplate, on_delete=models.CASCADE)
    generated_by = models.ForeignKey(User, on_delete=models.CASCADE)
    file_path = models.CharField(max_length=500)
    file_format = models.CharField(max_length=10, choices=[
        ('pdf', 'PDF'),
        ('excel', 'Excel'),
        ('csv', 'CSV'),
    ])
    generated_at = models.DateTimeField(auto_now_add=True)
    parameters = models.JSONField(default=dict)  # Store report parameters

    class Meta:
        ordering = ['-generated_at']

    def __str__(self):
        return f"{self.template.name} - {self.generated_at.strftime('%Y-%m-%d %H:%M')}"
