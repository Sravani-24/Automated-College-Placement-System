from django.urls import path
from .views import list_jobs, create_job, edit_job, company_dashboard, my_jobs, create_my_job, edit_my_job

app_name = "companies"

urlpatterns = [
    path("jobs/", list_jobs, name="jobs"),
    path("jobs/new/", create_job, name="create_job"),
    path("jobs/<int:pk>/edit/", edit_job, name="edit_job"),
    path("company-dashboard/", company_dashboard, name="company_dashboard"),
    path("my/jobs/", my_jobs, name="my_jobs"),
    path("my/jobs/new/", create_my_job, name="create_my_job"),
    path("my/jobs/<int:pk>/edit/", edit_my_job, name="edit_my_job"),
]
