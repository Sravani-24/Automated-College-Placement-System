from django.db import models
from django.contrib.auth.models import User


class Company(models.Model):
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('completed', 'Completed'),
    )
    
    name = models.CharField(max_length=200)
    job_role = models.CharField(max_length=150)
    package = models.DecimalField(max_digits=10, decimal_places=2)
    eligibility = models.TextField()
    drive_date = models.DateField()
    posted_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="posted_jobs")
    description = models.TextField(blank=True)
    location = models.CharField(max_length=200, blank=True)
    selection_process = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)

    def __str__(self) -> str:
        return f"{self.name} - {self.job_role}"
    
    @property
    def is_completed(self):
        return self.status == 'completed'
