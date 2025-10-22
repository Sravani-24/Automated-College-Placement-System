from django.contrib import admin
from .models import PlacementDrive, OfferLetter


@admin.register(PlacementDrive)
class PlacementDriveAdmin(admin.ModelAdmin):
    list_display = ("title", "company", "date", "time", "mode")
    list_filter = ("mode", "date")
    search_fields = ("title", "company", "eligible_departments")


@admin.register(OfferLetter)
class OfferLetterAdmin(admin.ModelAdmin):
    list_display = ("student_name", "student_roll", "company", "package", "uploaded_at")
    search_fields = ("student_name", "student_roll", "company")









