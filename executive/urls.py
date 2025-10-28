from django.urls import path
from . import views
from assessments.admin_views import (
    admin_assessment_dashboard, manage_assessments, bulk_operations,
    handle_mass_email, handle_bulk_application_processing, 
    handle_batch_status_updates, handle_export_data, handle_import_data,
    create_assessment, view_assessment, edit_assessment, assessment_analytics,
    toggle_assessment_status, bulk_assessment_action
)
from schedule_management.admin_views import (
    admin_schedule_dashboard, admin_manage_drives, admin_drive_analytics,
    admin_round_management, admin_export_drive_data, admin_export_round_feedback,
    admin_company_performance, admin_send_notification
)

app_name = 'executive'

urlpatterns = [
    path('', views.executive_dashboard, name='dashboard'),
    path('api/data/', views.get_analytics_data, name='analytics_data'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/students/', views.admin_students, name='admin_students'),
    path('admin/students/create/', views.create_student_admin, name='create_student'),
    path('admin/companies/', views.admin_companies, name='admin_companies'),
    path('admin/companies/<int:company_id>/mark-completed/', views.mark_company_completed, name='mark_company_completed'),
    path('admin/companies/<int:company_id>/delete/', views.delete_company, name='delete_company'),
    
    # Assessment Management
    path('admin/assessments/', admin_assessment_dashboard, name='admin_assessments'),
    path('admin/assessments/manage/', manage_assessments, name='manage_assessments'),
    path('admin/assessments/create/', create_assessment, name='create_assessment'),
    path('admin/assessments/view/<int:assessment_id>/', view_assessment, name='view_assessment'),
    path('admin/assessments/edit/<int:assessment_id>/', edit_assessment, name='edit_assessment'),
    path('admin/assessments/analytics/<int:assessment_id>/', assessment_analytics, name='assessment_analytics'),
    path('admin/assessments/toggle-status/', toggle_assessment_status, name='toggle_assessment_status'),
    path('admin/assessments/bulk-action/', bulk_assessment_action, name='bulk_assessment_action'),
    
    # Bulk Operations
    path('admin/bulk-operations/', bulk_operations, name='bulk_operations'),
    path('admin/bulk-operations/mass-email/', handle_mass_email, name='mass_email'),
    path('admin/bulk-operations/bulk-applications/', handle_bulk_application_processing, name='bulk_applications'),
    path('admin/bulk-operations/batch-status/', handle_batch_status_updates, name='batch_status'),
    path('admin/bulk-operations/export/', handle_export_data, name='export_data'),
    path('admin/bulk-operations/import/', handle_import_data, name='import_data'),
    
    # Schedule Management
    path('admin/schedule/', admin_schedule_dashboard, name='admin_schedule'),
    path('admin/schedule/drives/', admin_manage_drives, name='admin_manage_drives'),
    path('admin/schedule/drives/<int:drive_id>/analytics/', admin_drive_analytics, name='admin_drive_analytics'),
    path('admin/schedule/rounds/<int:round_id>/manage/', admin_round_management, name='admin_round_management'),
    path('admin/schedule/drives/<int:drive_id>/export/', admin_export_drive_data, name='admin_export_drive_data'),
    path('admin/schedule/rounds/<int:round_id>/export/', admin_export_round_feedback, name='admin_export_round_feedback'),
    path('admin/schedule/company-performance/', admin_company_performance, name='admin_company_performance'),
    path('admin/schedule/drives/<int:drive_id>/notify/', admin_send_notification, name='admin_send_notification'),
]






