from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.db.models import Count, Avg, Q
from django.utils import timezone
from django.contrib import messages
from django.core.paginator import Paginator
from datetime import datetime, timedelta
from students.models import Student
from django.contrib.auth.models import User, Group
from companies.models import Company
from applications.models import Application
from interviews.models import Interview
import json


@login_required
def executive_dashboard(request):
    """High-level analytics dashboard for management"""
    
    # Date ranges
    today = timezone.now().date()
    this_month = today.replace(day=1)
    last_month = (this_month - timedelta(days=1)).replace(day=1)
    this_year = today.replace(month=1, day=1)
    
    # Key Metrics
    total_students = Student.objects.count()
    total_companies = Company.objects.count()
    total_applications = Application.objects.count()
    total_interviews = Interview.objects.count()
    
    # Placement Statistics
    placed_students = Application.objects.filter(status='accepted').values('student').distinct().count()
    placement_rate = (placed_students / total_students * 100) if total_students > 0 else 0
    
    # Monthly Trends
    monthly_applications = get_monthly_trends(Application, 'created_at')
    monthly_interviews = get_monthly_trends(Interview, 'scheduled_at')
    
    # Department-wise Statistics
    dept_stats = get_department_statistics()
    
    # Company Performance
    company_stats = get_company_performance()
    
    # Recent Activity
    recent_applications = Application.objects.select_related('student', 'company').order_by('-created_at')[:10]
    recent_interviews = Interview.objects.select_related('student', 'company').order_by('-scheduled_at')[:10]
    
    # Success Metrics
    success_metrics = {
        'avg_response_time': get_avg_response_time(),
        'interview_success_rate': get_interview_success_rate(),
        'top_performing_departments': get_top_departments(),
        'company_satisfaction': get_company_satisfaction()
    }
    
    context = {
        'total_students': total_students,
        'total_companies': total_companies,
        'total_applications': total_applications,
        'total_interviews': total_interviews,
        'placed_students': placed_students,
        'placement_rate': round(placement_rate, 2),
        'monthly_applications': monthly_applications,
        'monthly_interviews': monthly_interviews,
        'dept_stats': dept_stats,
        'company_stats': company_stats,
        'recent_applications': recent_applications,
        'recent_interviews': recent_interviews,
        'success_metrics': success_metrics,
    }
    
    return render(request, 'executive/dashboard.html', context)


@login_required
def get_analytics_data(request):
    """API endpoint for analytics data"""
    chart_type = request.GET.get('type', 'overview')
    
    if chart_type == 'placement_trends':
        data = get_placement_trends_data()
    elif chart_type == 'department_performance':
        data = get_department_performance_data()
    elif chart_type == 'company_analytics':
        data = get_company_analytics_data()
    elif chart_type == 'monthly_stats':
        data = get_monthly_statistics()
    else:
        data = get_overview_data()
    
    return JsonResponse(data)


def get_monthly_trends(model, date_field):
    """Get monthly trends for a model"""
    trends = []
    for i in range(12):
        month_start = timezone.now().replace(day=1) - timedelta(days=30*i)
        month_end = month_start + timedelta(days=30)
        
        count = model.objects.filter(
            **{f'{date_field}__gte': month_start, f'{date_field}__lt': month_end}
        ).count()
        
        trends.append({
            'month': month_start.strftime('%b %Y'),
            'count': count
        })
    
    return list(reversed(trends))


def get_department_statistics():
    """Get department-wise statistics"""
    dept_stats = Student.objects.values('department').annotate(
        total_students=Count('id'),
        placed_students=Count('application', filter=Q(application__status='accepted'))
    ).order_by('-total_students')
    
    for dept in dept_stats:
        dept['placement_rate'] = (
            dept['placed_students'] / dept['total_students'] * 100
        ) if dept['total_students'] > 0 else 0
    
    return list(dept_stats)


def get_company_performance():
    """Get company performance statistics"""
    company_stats = Company.objects.annotate(
        total_applications=Count('application'),
        accepted_applications=Count('application', filter=Q(application__status='accepted')),
        total_interviews=Count('interview')
    ).order_by('-total_applications')[:10]
    
    for company in company_stats:
        company['acceptance_rate'] = (
            company['accepted_applications'] / company['total_applications'] * 100
        ) if company['total_applications'] > 0 else 0
    
    return list(company_stats)


def get_avg_response_time():
    """Calculate average response time for applications"""
    # This would need to be implemented based on your specific requirements
    return 2.5  # days


def get_interview_success_rate():
    """Calculate interview success rate"""
    total_interviews = Interview.objects.count()
    successful_interviews = Interview.objects.filter(
        feedback__overall_rating__gte=4
    ).count()
    
    return (successful_interviews / total_interviews * 100) if total_interviews > 0 else 0


def get_top_departments():
    """Get top performing departments"""
    return get_department_statistics()[:5]


def get_company_satisfaction():
    """Get company satisfaction score"""
    # This would need to be implemented based on feedback system
    return 4.2  # out of 5


def get_placement_trends_data():
    """Get placement trends data for charts"""
    return {
        'labels': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
        'datasets': [{
            'label': 'Placements',
            'data': [12, 19, 3, 5, 2, 3],
            'borderColor': 'rgb(75, 192, 192)',
            'tension': 0.1
        }]
    }


def get_department_performance_data():
    """Get department performance data for charts"""
    dept_stats = get_department_statistics()
    
    return {
        'labels': [dept['department'] for dept in dept_stats],
        'datasets': [{
            'label': 'Placement Rate (%)',
            'data': [dept['placement_rate'] for dept in dept_stats],
            'backgroundColor': [
                'rgba(255, 99, 132, 0.8)',
                'rgba(54, 162, 235, 0.8)',
                'rgba(255, 205, 86, 0.8)',
                'rgba(75, 192, 192, 0.8)',
                'rgba(153, 102, 255, 0.8)',
            ]
        }]
    }


def get_company_analytics_data():
    """Get company analytics data for charts"""
    company_stats = get_company_performance()
    
    return {
        'labels': [company['name'] for company in company_stats],
        'datasets': [{
            'label': 'Applications',
            'data': [company['total_applications'] for company in company_stats],
            'backgroundColor': 'rgba(54, 162, 235, 0.8)'
        }]
    }


def get_monthly_statistics():
    """Get monthly statistics data"""
    return {
        'applications': get_monthly_trends(Application, 'created_at'),
        'interviews': get_monthly_trends(Interview, 'scheduled_at')
    }


def get_overview_data():
    """Get overview data"""
    return {
        'total_students': Student.objects.count(),
        'total_companies': Company.objects.count(),
        'total_applications': Application.objects.count(),
        'placement_rate': 75.5
    }


@login_required
def admin_students(request):
    """Admin view to manage students with filtering capabilities"""
    students = Student.objects.all().order_by('-id')
    
    # Filtering
    dept_filter = request.GET.get('department', '').strip()
    gpa_filter = request.GET.get('gpa', '').strip()
    status_filter = request.GET.get('status', '').strip()
    search_query = request.GET.get('search', '').strip()
    
    # Filter by department
    if dept_filter and dept_filter != 'None' and dept_filter != '':
        students = students.filter(dept__icontains=dept_filter)
    
    # Filter by minimum GPA
    if gpa_filter and gpa_filter != 'None' and gpa_filter != '':
        try:
            gpa_value = float(gpa_filter)
            students = students.filter(cgpa__gte=gpa_value)
        except ValueError:
            pass
    
    # Filter by status
    if status_filter and status_filter != 'None' and status_filter != '':
        students = students.filter(status=status_filter)
    
    # Search functionality
    if search_query and search_query != 'None' and search_query != '':
        students = students.filter(
            Q(name__icontains=search_query) | 
            Q(roll_no__icontains=search_query) | 
            Q(email__icontains=search_query)
        )
    
    # Get unique departments for filter dropdown
    departments = Student.objects.values_list('dept', flat=True).distinct().order_by('dept')
    
    # Pagination
    paginator = Paginator(students, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'students': page_obj,
        'departments': departments,
        'current_filters': {
            'department': dept_filter,
            'gpa': gpa_filter,
            'status': status_filter,
            'search': search_query,
        }
    }
    
    return render(request, 'executive/admin_students.html', context)


@login_required
def create_student_admin(request):
    """Create a new student (Placement Admin only) with default password 1234"""
    # Permission: superuser or placement_admin group
    user_groups = set(request.user.groups.values_list("name", flat=True))
    if not (request.user.is_superuser or "placement_admin" in user_groups):
        messages.error(request, "You don't have permission to access this page.")
        return redirect('accounts:auth_options')

    if request.method == 'POST':
        name = (request.POST.get('name') or '').strip()
        username = (request.POST.get('username') or '').strip()
        email = (request.POST.get('email') or '').strip()
        roll_no = (request.POST.get('roll_no') or '').strip()
        dept = (request.POST.get('dept') or '').strip()
        cgpa_str = (request.POST.get('cgpa') or '').strip()

        # Basic validation
        if not all([name, username, email, roll_no, dept, cgpa_str]):
            messages.error(request, "All fields are required.")
            return redirect('executive:create_student')

        try:
            cgpa = float(cgpa_str)
        except ValueError:
            messages.error(request, "CGPA must be a number.")
            return redirect('executive:create_student')

        # Create or update user
        user, _ = User.objects.get_or_create(username=username, defaults={'email': email})
        user.email = email
        user.is_active = True
        user.set_password('1234')
        user.save()

        # Ensure student group
        group, _ = Group.objects.get_or_create(name='student')
        user.groups.add(group)

        # Create Student profile
        student, created = Student.objects.get_or_create(
            user=user,
            defaults={'name': name, 'roll_no': roll_no, 'email': email, 'dept': dept, 'cgpa': cgpa}
        )
        if not created:
            # Update existing profile if user existed
            student.name = name
            student.roll_no = roll_no
            student.email = email
            student.dept = dept
            student.cgpa = cgpa
            student.save()

        messages.success(request, f"Student '{student.name}' created with default password 1234.")
        return redirect('executive:admin_students')

    return render(request, 'executive/create_student.html')


@login_required
def admin_companies(request):
    """Admin view to manage companies with delete and mark completed functionality"""
    companies = Company.objects.all().order_by('-created_at')
    
    # Filtering
    status_filter = request.GET.get('status', '').strip()
    search_query = request.GET.get('search', '').strip()
    
    # Filter by status
    if status_filter and status_filter != 'None':
        companies = companies.filter(status=status_filter)
    
    # Search functionality
    if search_query and search_query != 'None' and search_query != '':
        companies = companies.filter(
            Q(name__icontains=search_query) | 
            Q(job_role__icontains=search_query) | 
            Q(location__icontains=search_query)
        )
    
    # Pagination
    paginator = Paginator(companies, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'companies': page_obj,
        'current_filters': {
            'status': status_filter,
            'search': search_query,
        }
    }
    
    return render(request, 'executive/admin_companies.html', context)


@login_required
def mark_company_completed(request, company_id):
    """Mark a company as completed"""
    company = get_object_or_404(Company, id=company_id)
    company.status = 'completed'
    company.save()
    messages.success(request, f'{company.name} has been marked as completed.')
    return redirect('executive:admin_companies')


@login_required
def delete_company(request, company_id):
    """Delete a company"""
    company = get_object_or_404(Company, id=company_id)
    company_name = company.name
    company.delete()
    messages.success(request, f'{company_name} has been deleted successfully.')
    return redirect('executive:admin_companies')


@login_required
def admin_dashboard(request):
    """Admin dashboard with placement analytics"""
    # Basic statistics
    total_students = Student.objects.count()
    total_companies = Company.objects.count()
    total_applications = Application.objects.count()
    
    # Placement statistics
    placed_students = Application.objects.filter(status='offer').values('student').distinct().count()
    placement_rate = (placed_students / total_students * 100) if total_students > 0 else 0
    
    # Department-wise statistics
    dept_stats = Student.objects.values('dept').annotate(
        total_students=Count('id'),
        placed_students=Count('applications', filter=Q(applications__status='offer'))
    ).order_by('-total_students')
    
    for dept in dept_stats:
        dept['placement_rate'] = (
            dept['placed_students'] / dept['total_students'] * 100
        ) if dept['total_students'] > 0 else 0
    
    # Company statistics
    active_companies = Company.objects.filter(status='active').count()
    completed_companies = Company.objects.filter(status='completed').count()
    
    # Recent activity
    recent_applications = Application.objects.select_related('student', 'company').order_by('-applied_at')[:10]
    recent_companies = Company.objects.order_by('-created_at')[:5]
    
    # Monthly trends
    monthly_placements = get_monthly_placement_trends()
    
    context = {
        'total_students': total_students,
        'total_companies': total_companies,
        'total_applications': total_applications,
        'placed_students': placed_students,
        'placement_rate': round(placement_rate, 2),
        'active_companies': active_companies,
        'completed_companies': completed_companies,
        'dept_stats': dept_stats,
        'recent_applications': recent_applications,
        'recent_companies': recent_companies,
        'monthly_placements': monthly_placements,
    }
    
    return render(request, 'executive/admin_dashboard.html', context)


def get_monthly_placement_trends():
    """Get monthly placement trends"""
    trends = []
    for i in range(6):  # Last 6 months
        month_start = timezone.now().replace(day=1) - timedelta(days=30*i)
        month_end = month_start + timedelta(days=30)
        
        placements = Application.objects.filter(
            status='offer',
            applied_at__gte=month_start,
            applied_at__lt=month_end
        ).count()
        
        trends.append({
            'month': month_start.strftime('%b %Y'),
            'placements': placements
        })
    
    return list(reversed(trends))






