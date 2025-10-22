from django.contrib import admin
from .models import Company


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "job_role", "package", "drive_date", "location", "posted_by")
    search_fields = ("name", "job_role", "location")
    list_filter = ("drive_date", "location")
