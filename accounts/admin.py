from django.contrib import admin
from .models import Admin


@admin.register(Admin)
class AdminModelAdmin(admin.ModelAdmin):
    list_display = ("username", "role")
    search_fields = ("username",)
    list_filter = ("role",)









