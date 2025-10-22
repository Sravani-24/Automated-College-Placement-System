from django.db import models


class Admin(models.Model):
    ROLE_CHOICES = (
        ("placement_admin", "Placement Admin"),
        ("management", "College Management"),
    )
    username = models.CharField(max_length=150, unique=True)
    password = models.CharField(max_length=255)
    role = models.CharField(max_length=32, choices=ROLE_CHOICES)

    def __str__(self) -> str:
        return f"{self.username} ({self.get_role_display()})"









