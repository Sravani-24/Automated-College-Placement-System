from django.urls import path
from .views import (
    dashboard, profile, upload_resume, apply_job, applications_status, 
    create_profile, manage_students, edit_student, job_detail,
    resume_builder, resume_edit, resume_preview, add_education, 
    add_experience, add_project, add_skill
)

app_name = "students"

urlpatterns = [
    path("dashboard/", dashboard, name="dashboard"),
    path("profile/", profile, name="profile"),
    path("profile/create/", create_profile, name="create_profile"),
    path("resume/", upload_resume, name="upload_resume"),
    path("apply/<int:company_id>/", apply_job, name="apply"),
    path("applications/", applications_status, name="applications"),
    path("manage/", manage_students, name="manage"),
    path("manage/<int:student_id>/edit/", edit_student, name="edit_student"),
    path("job/<int:company_id>/", job_detail, name="job_detail"),
    
    # Resume Builder URLs
    path("resume-builder/", resume_builder, name="resume_builder"),
    path("resume-builder/edit/", resume_edit, name="resume_edit"),
    path("resume-builder/preview/", resume_preview, name="resume_preview"),
    path("resume-builder/add-education/", add_education, name="add_education"),
    path("resume-builder/add-experience/", add_experience, name="add_experience"),
    path("resume-builder/add-project/", add_project, name="add_project"),
    path("resume-builder/add-skill/", add_skill, name="add_skill"),
]
