from django.db import models
from students.models import Student
from companies.models import Company


class Application(models.Model):
    STATUS_CHOICES = (
        ("applied", "Applied"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
        ("interview_scheduled", "Interview Scheduled"),
        ("offer", "Offer"),
    )

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="applications")
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="applications")
    status = models.CharField(max_length=32, choices=STATUS_CHOICES, default="applied")
    applied_at = models.DateTimeField(auto_now_add=True)

    # Applicant snapshot (captured at time of applying)
    applicant_name = models.CharField(max_length=150, blank=True, default="")
    applicant_email = models.EmailField(blank=True, default="")
    phone_number = models.CharField(max_length=20, blank=True, default="")
    branch = models.CharField(max_length=100, blank=True, default="")
    graduation_year = models.IntegerField(null=True, blank=True)
    gender = models.CharField(max_length=20, blank=True, default="")
    skills = models.TextField(blank=True, default="")
    resume_file = models.FileField(upload_to="applications/resumes/", null=True, blank=True)

    cover_letter = models.TextField(blank=True, default="")
    interview_datetime = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("student", "company")

    def __str__(self) -> str:
        return f"{self.student.roll_no} -> {self.company.name} [{self.status}]"
