from django.db import models
from django.contrib.auth.models import User


class PlacementDrive(models.Model):
    title = models.CharField(max_length=200)
    company = models.CharField(max_length=200)
    date = models.DateField()
    time = models.TimeField()
    mode = models.CharField(max_length=50, choices=(('offline','Offline'),('online','Online')))
    venue_or_link = models.CharField(max_length=255)
    min_cgpa = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    eligible_departments = models.TextField(help_text='Comma-separated departments (e.g., CSE,ECE,ME)', blank=True)
    skills = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='drives_placement_drives')
    created_at = models.DateTimeField(auto_now_add=True)

    def departments_list(self):
        return [d.strip() for d in (self.eligible_departments or '').split(',') if d.strip()]

    def __str__(self) -> str:
        return f"{self.company} - {self.title} ({self.date})"


class OfferLetter(models.Model):
    student_name = models.CharField(max_length=150)
    student_roll = models.CharField(max_length=50)
    company = models.CharField(max_length=200)
    package = models.DecimalField(max_digits=10, decimal_places=2)
    file = models.FileField(upload_to='offers/')
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"Offer: {self.student_roll} - {self.company}"









