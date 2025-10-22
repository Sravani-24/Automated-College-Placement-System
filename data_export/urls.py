from django.urls import path
from . import views

app_name = 'data_export'

urlpatterns = [
    path('', views.export_dashboard, name='dashboard'),
    path('create/', views.create_export, name='create_export'),
    path('job/<int:job_id>/', views.export_detail, name='export_detail'),
    path('job/<int:job_id>/process/', views.process_export, name='process_export'),
    path('job/<int:job_id>/delete/', views.delete_export, name='delete_export'),
    path('preview/', views.export_preview, name='export_preview'),
]

