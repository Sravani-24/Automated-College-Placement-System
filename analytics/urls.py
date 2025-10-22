from django.urls import path
from . import views

app_name = 'analytics'

urlpatterns = [
    path('', views.analytics_dashboard, name='dashboard'),
    path('api/', views.analytics_api, name='api'),
    path('export/<str:format_type>/', views.export_report, name='export'),
    path('skills/', views.skill_analysis, name='skill_analysis'),
    path('trends/', views.trend_analysis, name='trend_analysis'),
]
