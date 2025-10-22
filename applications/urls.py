from django.urls import path
from .views import (
    list_applications,
    approve_application,
    reject_application,
    schedule_interview,
    my_job_applications,
    admin_company_applications,
    company_approve,
    company_reject,
    company_schedule,
)

app_name = "applications"

urlpatterns = [
    path("", list_applications, name="list"),
    path("company/<int:company_id>/", admin_company_applications, name="company_apps"),
    path("my-jobs/", my_job_applications, name="my_job_applications"),
    path("<int:pk>/approve/", approve_application, name="approve"),
    path("<int:pk>/reject/", reject_application, name="reject"),
    path("<int:pk>/schedule/", schedule_interview, name="schedule"),
    path("my/<int:pk>/approve/", company_approve, name="company_approve"),
    path("my/<int:pk>/reject/", company_reject, name="company_reject"),
    path("my/<int:pk>/schedule/", company_schedule, name="company_schedule"),
]
