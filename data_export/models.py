from django.db import models
from django.contrib.auth.models import User


class ExportJob(models.Model):
    """Track data export jobs"""
    EXPORT_TYPES = (
        ('students', 'Students Data'),
        ('companies', 'Companies Data'),
        ('applications', 'Applications Data'),
        ('placements', 'Placements Data'),
        ('analytics', 'Analytics Data'),
        ('custom', 'Custom Export'),
    )
    
    FORMAT_CHOICES = (
        ('csv', 'CSV'),
        ('excel', 'Excel'),
        ('pdf', 'PDF'),
        ('json', 'JSON'),
    )
    
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    )
    
    name = models.CharField(max_length=200)
    export_type = models.CharField(max_length=50, choices=EXPORT_TYPES)
    format = models.CharField(max_length=10, choices=FORMAT_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Filter parameters (stored as JSON)
    filters = models.JSONField(default=dict, blank=True)
    
    # File information
    file_path = models.CharField(max_length=500, blank=True)
    file_size = models.PositiveIntegerField(null=True, blank=True)
    
    # Statistics
    total_records = models.PositiveIntegerField(default=0)
    exported_records = models.PositiveIntegerField(default=0)
    
    # Timestamps
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='export_jobs')
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} - {self.get_export_type_display()}"

