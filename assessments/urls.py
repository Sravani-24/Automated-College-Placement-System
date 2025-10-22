from django.urls import path
from django.http import HttpResponseRedirect
from . import views

app_name = 'assessments'

def redirect_to_executive_create(request):
    """Redirect old create URL to executive namespace"""
    return HttpResponseRedirect('/executive/admin/assessments/create/')

def redirect_to_executive_view(request, assessment_id):
    """Redirect old view URL to executive namespace"""
    return HttpResponseRedirect(f'/executive/admin/assessments/view/{assessment_id}/')

def redirect_to_executive_edit(request, assessment_id):
    """Redirect old edit URL to executive namespace"""
    return HttpResponseRedirect(f'/executive/admin/assessments/edit/{assessment_id}/')

def redirect_to_executive_analytics(request, assessment_id):
    """Redirect old analytics URL to executive namespace"""
    return HttpResponseRedirect(f'/executive/admin/assessments/analytics/{assessment_id}/')

urlpatterns = [
    # Assessment Dashboard
    path('', views.assessment_dashboard, name='dashboard'),
    path('list/', views.assessment_list, name='assessment_list'),
    
    # Assessment Taking
    path('start/<int:assessment_id>/', views.start_assessment, name='start_assessment'),
    path('take/<int:attempt_id>/', views.take_assessment, name='take_assessment'),
    path('submit-answer/<int:attempt_id>/', views.submit_answer, name='submit_answer'),
    path('submit/<int:attempt_id>/', views.submit_assessment, name='submit_assessment'),
    path('result/<int:attempt_id>/', views.assessment_result, name='assessment_result'),
    
    # Soft Skills Assessment
    path('soft-skills/', views.soft_skills_assessment, name='soft_skills_assessment'),
    path('soft-skills/result/', views.soft_skills_result, name='soft_skills_result'),
    
    # Mock Interviews
    path('mock-interviews/', views.mock_interview_list, name='mock_interview_list'),
    path('mock-interviews/request/', views.request_mock_interview, name='request_mock_interview'),
    
    # Redirect old CRUD URLs to executive namespace
    path('create/', redirect_to_executive_create, name='create_assessment'),
    path('view/<int:assessment_id>/', redirect_to_executive_view, name='view_assessment'),
    path('edit/<int:assessment_id>/', redirect_to_executive_edit, name='edit_assessment'),
    path('analytics/<int:assessment_id>/', redirect_to_executive_analytics, name='assessment_analytics'),
    
]
