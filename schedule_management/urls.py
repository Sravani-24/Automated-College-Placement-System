from django.urls import path
from . import views
from .admin_views import (
    create_drive, view_drive, edit_drive, delete_drive, drive_analytics
)

app_name = 'schedule_management'

urlpatterns = [
    # Dashboard
    path('', views.schedule_dashboard, name='dashboard'),
    
    # Drive Management
    path('drives/', views.manage_drives, name='manage_drives'),
    path('drives/create/', views.create_drive, name='create_drive_old'),
    path('drives/<int:drive_id>/', views.drive_detail, name='drive_detail'),
    
    # Round Management
    path('drives/<int:drive_id>/rounds/create/', views.create_round, name='create_round'),
    path('rounds/<int:round_id>/', views.round_detail, name='round_detail'),
    path('rounds/<int:round_id>/feedback/<int:student_id>/', views.submit_feedback, name='submit_feedback'),
    path('rounds/<int:round_id>/select/<int:student_id>/', views.mark_selected, name='mark_selected'),
    
    # Job History
    path('job-history/', views.job_history, name='job_history'),
    path('job-history/<int:job_history_id>/candidates/', views.selected_candidates, name='selected_candidates'),
    
    # Drive CRUD Operations (Admin)
    path('create-drive/', create_drive, name='create_drive'),
    path('view-drive/<int:drive_id>/', view_drive, name='view_drive'),
    path('edit-drive/<int:drive_id>/', edit_drive, name='edit_drive'),
    path('delete-drive/<int:drive_id>/', delete_drive, name='delete_drive'),
    path('analytics-drive/<int:drive_id>/', drive_analytics, name='drive_analytics'),
]
