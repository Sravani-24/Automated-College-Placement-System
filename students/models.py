from django.db import models
from django.contrib.auth.models import User


class Student(models.Model):
    STATUS_CHOICES = (
        ("placed", "Placed"),
        ("unplaced", "Unplaced"),
    )

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="student_profile")
    name = models.CharField(max_length=150)
    roll_no = models.CharField(max_length=30, unique=True)
    email = models.EmailField(unique=True)
    dept = models.CharField(max_length=100)
    cgpa = models.DecimalField(max_digits=4, decimal_places=2)
    resume = models.FileField(upload_to="resumes/", blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="unplaced")

    def __str__(self) -> str:
        return f"{self.name} ({self.roll_no})"









