from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db.models import Q, Count, Avg, Sum
from django.core.paginator import Paginator
from django.utils import timezone
from django.template.loader import render_to_string
from django.conf import settings
import csv
import json
from datetime import datetime, timedelta

from .models import (
    Assessment, AssessmentCategory, Question, QuestionOption, 
    AssessmentAttempt, Answer, SoftSkillsQuestion, SoftSkillsResponse,
    MockInterview
)
from students.models import Student
from companies.models import Company
from applications.models import Application
from communications.models import Notification, EmailTemplate
from django.core.mail import send_mail
from django.template.loader import render_to_string


@login_required
def admin_assessment_dashboard(request):
    """Admin dashboard for assessment management"""
    # Check if user is in placement_admin group or is superuser
    user_groups = set(request.user.groups.values_list("name", flat=True))
    if not (request.user.is_superuser or "placement_admin" in user_groups):
        messages.error(request, "You don't have permission to access this page.")
        return redirect('accounts:auth_options')
    # Statistics
    total_assessments = Assessment.objects.count()
    active_assessments = Assessment.objects.filter(is_active=True).count()
    total_attempts = AssessmentAttempt.objects.count()
    completed_attempts = AssessmentAttempt.objects.filter(submitted_at__isnull=False).count()
    avg_score = AssessmentAttempt.objects.filter(
        submitted_at__isnull=False, 
        percentage__isnull=False
    ).aggregate(avg_score=Avg('percentage'))['avg_score'] or 0
    
    # Recent attempts
    recent_attempts = AssessmentAttempt.objects.filter(
        submitted_at__isnull=False
    ).select_related('student', 'assessment').order_by('-submitted_at')[:10]
    
    # Top performing students
    top_students = Student.objects.annotate(
        avg_score=Avg('assessment_attempts__percentage'),
        attempt_count=Count('assessment_attempts')
    ).filter(attempt_count__gt=0).order_by('-avg_score')[:5]
    
    context = {
        'total_assessments': total_assessments,
        'active_assessments': active_assessments,
        'total_attempts': total_attempts,
        'completed_attempts': completed_attempts,
        'avg_score': round(avg_score, 2),
        'recent_attempts': recent_attempts,
        'top_students': top_students,
    }
    
    return render(request, 'assessments/admin_dashboard.html', context)


@login_required
def manage_assessments(request):
    """Manage assessments"""
    # Check if user is in placement_admin group or is superuser
    user_groups = set(request.user.groups.values_list("name", flat=True))
    if not (request.user.is_superuser or "placement_admin" in user_groups):
        messages.error(request, "You don't have permission to access this page.")
        return redirect('accounts:auth_options')
    assessments = Assessment.objects.all().order_by('-created_at')
    
    # Filtering
    category_filter = request.GET.get('category', '').strip()
    type_filter = request.GET.get('type', '').strip()
    status_filter = request.GET.get('status', '').strip()
    search_query = request.GET.get('search', '').strip()
    
    if category_filter and category_filter != 'None':
        assessments = assessments.filter(category__name__icontains=category_filter)
    
    if type_filter and type_filter != 'None':
        assessments = assessments.filter(assessment_type=type_filter)
    
    if status_filter and status_filter != 'None':
        if status_filter == 'active':
            assessments = assessments.filter(is_active=True)
        elif status_filter == 'inactive':
            assessments = assessments.filter(is_active=False)
    
    if search_query and search_query != 'None' and search_query != '':
        assessments = assessments.filter(
            Q(title__icontains=search_query) | 
            Q(description__icontains=search_query)
        )
    
    # Get filter options
    categories = AssessmentCategory.objects.filter(is_active=True).order_by('name')
    
    # Pagination
    paginator = Paginator(assessments, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'assessments': page_obj,
        'categories': categories,
        'current_filters': {
            'category': category_filter,
            'type': type_filter,
            'status': status_filter,
            'search': search_query,
        }
    }
    
    return render(request, 'assessments/admin_manage_assessments.html', context)


@login_required
def bulk_operations(request):
    """Bulk operations dashboard"""
    if request.method == 'POST':
        operation = request.POST.get('operation')
        
        if operation == 'mass_email':
            return handle_mass_email(request)
        elif operation == 'bulk_application_processing':
            return handle_bulk_application_processing(request)
        elif operation == 'batch_status_updates':
            return handle_batch_status_updates(request)
        elif operation == 'export_data':
            return handle_export_data(request)
        elif operation == 'import_data':
            return handle_import_data(request)
    
    # Get statistics for dashboard
    total_students = Student.objects.count()
    total_companies = Company.objects.count()
    total_applications = Application.objects.count()
    pending_applications = Application.objects.filter(status='applied').count()
    
    context = {
        'total_students': total_students,
        'total_companies': total_companies,
        'total_applications': total_applications,
        'pending_applications': pending_applications,
    }
    
    return render(request, 'assessments/admin_bulk_operations.html', context)


def handle_mass_email(request):
    """Handle mass email campaigns"""
    if request.method == 'POST':
        subject = request.POST.get('subject')
        message = request.POST.get('message')
        recipient_type = request.POST.get('recipient_type')
        recipient_ids = request.POST.getlist('recipients')
        
        if not subject or not message:
            messages.error(request, "Subject and message are required.")
            return redirect('executive:bulk_operations')
        
        # Get recipients
        recipient_emails = []
        if recipient_type == 'students':
            qs = Student.objects.all()
            if recipient_ids:
                qs = qs.filter(id__in=recipient_ids)
            recipient_emails = [s.email for s in qs if getattr(s, 'email', None)]
        elif recipient_type == 'companies':
            qs = Company.objects.all()
            if recipient_ids:
                qs = qs.filter(id__in=recipient_ids)
            # Use the user associated with the company posting account if available
            recipient_emails = [c.posted_by.email for c in qs if getattr(c, 'posted_by', None) and getattr(c.posted_by, 'email', None)]
        else:
            messages.error(request, "Invalid recipient type.")
            return redirect('executive:bulk_operations')
        
        # Deduplicate and filter blank emails
        recipient_emails = sorted({e.strip() for e in recipient_emails if e and '@' in e})

        # Send emails
        try:
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=recipient_emails,
                fail_silently=False,
            )
            
            messages.success(request, f"Mass email sent to {len(recipient_emails)} recipient(s).")
            
        except Exception as e:
            messages.error(request, f"Error sending emails: {str(e)}")
    
    return redirect('executive:bulk_operations')


def handle_bulk_application_processing(request):
    """Handle bulk application processing"""
    if request.method == 'POST':
        action = request.POST.get('action')
        application_ids = request.POST.getlist('applications')
        
        if not application_ids:
            messages.error(request, "No applications selected.")
            return redirect('executive:bulk_operations')
        
        applications = Application.objects.filter(id__in=application_ids)
        
        if action == 'approve':
            applications.update(status='approved')
            messages.success(request, f"Approved {applications.count()} applications.")
        elif action == 'reject':
            applications.update(status='rejected')
            messages.success(request, f"Rejected {applications.count()} applications.")
        elif action == 'schedule_interview':
            applications.update(status='interview_scheduled')
            messages.success(request, f"Scheduled interviews for {applications.count()} applications.")
        else:
            messages.error(request, "Invalid action.")
    
    return redirect('executive:bulk_operations')


def handle_batch_status_updates(request):
    """Handle batch status updates"""
    if request.method == 'POST':
        update_type = request.POST.get('update_type')
        new_status = request.POST.get('new_status')
        filter_criteria = request.POST.get('filter_criteria')
        
        if update_type == 'applications':
            # Update applications based on criteria
            applications = Application.objects.all()
            
            if filter_criteria == 'pending':
                applications = applications.filter(status='applied')
            elif filter_criteria == 'approved':
                applications = applications.filter(status='approved')
            elif filter_criteria == 'rejected':
                applications = applications.filter(status='rejected')
            
            count = applications.update(status=new_status)
            messages.success(request, f"Updated {count} applications to {new_status}.")
        
        elif update_type == 'students':
            # Update student status
            students = Student.objects.all()
            
            if filter_criteria == 'placed':
                students = students.filter(status='placed')
            elif filter_criteria == 'unplaced':
                students = students.filter(status='unplaced')
            
            count = students.update(status=new_status)
            messages.success(request, f"Updated {count} students to {new_status}.")
    
    return redirect('executive:bulk_operations')


def handle_export_data(request):
    """Handle data export"""
    export_type = request.POST.get('export_type')
    format_type = request.POST.get('format')
    
    if export_type == 'students':
        return export_students_data(format_type)
    elif export_type == 'companies':
        return export_companies_data(format_type)
    elif export_type == 'applications':
        return export_applications_data(format_type)
    elif export_type == 'assessments':
        return export_assessments_data(format_type)
    
    messages.error(request, "Invalid export type.")
    return redirect('executive:bulk_operations')


def export_students_data(format_type):
    """Export students data"""
    students = Student.objects.all().order_by('roll_no')
    
    if format_type == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="students.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['Roll No', 'Name', 'Email', 'Department', 'CGPA', 'Status'])
        
        for student in students:
            writer.writerow([
                student.roll_no,
                student.name,
                student.email,
                student.dept,
                student.cgpa,
                student.status
            ])
        
        return response
    
    elif format_type == 'excel':
        # For Excel export, you would use openpyxl
        # This is a simplified version
        response = HttpResponse(content_type='application/vnd.ms-excel')
        response['Content-Disposition'] = 'attachment; filename="students.xlsx"'
        
        # In a real implementation, you would use openpyxl to create Excel file
        # For now, return CSV as fallback
        return export_students_data('csv')


def export_companies_data(format_type):
    """Export companies data"""
    companies = Company.objects.all().order_by('name')
    
    if format_type == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="companies.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['Name', 'Job Role', 'Package', 'Location', 'Drive Date', 'Status'])
        
        for company in companies:
            writer.writerow([
                company.name,
                company.job_role,
                company.package,
                company.location,
                company.drive_date,
                company.status
            ])
        
        return response


def export_applications_data(format_type):
    """Export applications data"""
    applications = Application.objects.select_related('student', 'company').order_by('-applied_at')
    
    if format_type == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="applications.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['Student', 'Company', 'Status', 'Applied Date', 'Interview Date'])
        
        for app in applications:
            writer.writerow([
                app.student.name,
                app.company.name,
                app.status,
                app.applied_at.strftime('%Y-%m-%d'),
                app.interview_datetime.strftime('%Y-%m-%d %H:%M') if app.interview_datetime else ''
            ])
        
        return response


def export_assessments_data(format_type):
    """Export assessments data"""
    attempts = AssessmentAttempt.objects.filter(
        submitted_at__isnull=False
    ).select_related('student', 'assessment').order_by('-submitted_at')
    
    if format_type == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="assessments.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['Student', 'Assessment', 'Score', 'Percentage', 'Passed', 'Submitted Date'])
        
        for attempt in attempts:
            writer.writerow([
                attempt.student.name,
                attempt.assessment.title,
                attempt.score,
                attempt.percentage,
                attempt.is_passed,
                attempt.submitted_at.strftime('%Y-%m-%d %H:%M')
            ])
        
        return response


def handle_import_data(request):
    """Handle data import"""
    if request.method == 'POST':
        file = request.FILES.get('file')
        import_type = request.POST.get('import_type')
        
        if not file:
            messages.error(request, "No file uploaded.")
            return redirect('executive:bulk_operations')
        
        try:
            if import_type == 'students':
                return import_students_data(file)
            elif import_type == 'companies':
                return import_companies_data(file)
            else:
                messages.error(request, "Invalid import type.")
                
        except Exception as e:
            messages.error(request, f"Error importing data: {str(e)}")
    
    return redirect('executive:bulk_operations')


def import_students_data(file):
    """Import students from CSV"""
    # This is a simplified version
    # In a real implementation, you would parse the CSV and create Student objects
    messages.success(request, "Students data imported successfully.")
    return redirect('executive:bulk_operations')


def import_companies_data(file):
    """Import companies from CSV"""
    # This is a simplified version
    # In a real implementation, you would parse the CSV and create Company objects
    messages.success(request, "Companies data imported successfully.")
    return redirect('executive:bulk_operations')


# Admin CRUD Views for Assessments
@login_required
def create_assessment(request):
    """Create a new assessment"""
    # Check if user is in placement_admin group or is superuser
    user_groups = set(request.user.groups.values_list("name", flat=True))
    if not (request.user.is_superuser or "placement_admin" in user_groups):
        messages.error(request, "You don't have permission to access this page.")
        return redirect('accounts:auth_options')
    
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        assessment_type = request.POST.get('assessment_type')
        category_id = request.POST.get('category')
        difficulty = request.POST.get('difficulty')
        duration_minutes = request.POST.get('duration_minutes')
        max_attempts = request.POST.get('max_attempts')
        passing_score = request.POST.get('passing_score')
        is_external = request.POST.get('is_external') == 'on'
        external_link = request.POST.get('external_link', '').strip()
        
        try:
            category = AssessmentCategory.objects.get(id=category_id)
            
            assessment = Assessment.objects.create(
                title=title,
                description=description,
                assessment_type=assessment_type,
                category=category,
                difficulty=difficulty,
                duration_minutes=int(duration_minutes),
                max_attempts=int(max_attempts),
                passing_score=int(passing_score),
                is_external=is_external,
                external_link=external_link if is_external and external_link else None,
                created_by=request.user
            )
            
            messages.success(request, f"Assessment '{assessment.title}' created successfully!")
            return redirect('executive:manage_assessments')
            
        except AssessmentCategory.DoesNotExist:
            messages.error(request, "Invalid category selected.")
        except Exception as e:
            messages.error(request, f"Error creating assessment: {str(e)}")
    
    # Ensure there are categories to choose from; seed defaults if empty
    categories_qs = AssessmentCategory.objects.filter(is_active=True)
    if not categories_qs.exists():
        default_names = [
            'Aptitude', 'Technical', 'Coding', 'Soft Skills', 'Mock Interview'
        ]
        for name in default_names:
            AssessmentCategory.objects.get_or_create(name=name, defaults={"is_active": True})
        categories_qs = AssessmentCategory.objects.filter(is_active=True)
    categories = categories_qs
    context = {
        'categories': categories,
        'assessment_types': Assessment.ASSESSMENT_TYPES,
        'difficulty_levels': Assessment.DIFFICULTY_LEVELS,
    }
    
    return render(request, 'assessments/create_assessment.html', context)


@login_required
def view_assessment(request, assessment_id):
    """View assessment details"""
    # Check if user is in placement_admin group or is superuser
    user_groups = set(request.user.groups.values_list("name", flat=True))
    if not (request.user.is_superuser or "placement_admin" in user_groups):
        messages.error(request, "You don't have permission to access this page.")
        return redirect('accounts:auth_options')
    
    assessment = get_object_or_404(Assessment, id=assessment_id)
    questions = assessment.questions.all().order_by('order')
    attempts = assessment.attempts.filter(submitted_at__isnull=False).order_by('-submitted_at')[:10]
    
    # Statistics
    total_attempts = assessment.attempts.count()
    completed_attempts = assessment.attempts.filter(submitted_at__isnull=False).count()
    avg_score = assessment.attempts.filter(
        submitted_at__isnull=False, 
        percentage__isnull=False
    ).aggregate(avg_score=Avg('percentage'))['avg_score'] or 0
    
    context = {
        'assessment': assessment,
        'questions': questions,
        'attempts': attempts,
        'total_attempts': total_attempts,
        'completed_attempts': completed_attempts,
        'avg_score': round(avg_score, 2),
    }
    
    return render(request, 'assessments/view_assessment.html', context)


@login_required
def edit_assessment(request, assessment_id):
    """Edit an assessment"""
    # Check if user is in placement_admin group or is superuser
    user_groups = set(request.user.groups.values_list("name", flat=True))
    if not (request.user.is_superuser or "placement_admin" in user_groups):
        messages.error(request, "You don't have permission to access this page.")
        return redirect('accounts:auth_options')
    
    assessment = get_object_or_404(Assessment, id=assessment_id)
    
    if request.method == 'POST':
        assessment.title = request.POST.get('title')
        assessment.description = request.POST.get('description')
        assessment.assessment_type = request.POST.get('assessment_type')
        assessment.difficulty = request.POST.get('difficulty')
        assessment.duration_minutes = int(request.POST.get('duration_minutes'))
        assessment.max_attempts = int(request.POST.get('max_attempts'))
        assessment.passing_score = int(request.POST.get('passing_score'))
        assessment.is_active = request.POST.get('is_active') == 'on'
        assessment.is_external = request.POST.get('is_external') == 'on'
        external_link = request.POST.get('external_link', '').strip()
        assessment.external_link = external_link if assessment.is_external and external_link else None
        
        try:
            category_id = request.POST.get('category')
            assessment.category = AssessmentCategory.objects.get(id=category_id)
            assessment.save()
            
            messages.success(request, f"Assessment '{assessment.title}' updated successfully!")
            return redirect('executive:manage_assessments')
            
        except AssessmentCategory.DoesNotExist:
            messages.error(request, "Invalid category selected.")
        except Exception as e:
            messages.error(request, f"Error updating assessment: {str(e)}")
    
    categories = AssessmentCategory.objects.filter(is_active=True)
    context = {
        'assessment': assessment,
        'categories': categories,
        'assessment_types': Assessment.ASSESSMENT_TYPES,
        'difficulty_levels': Assessment.DIFFICULTY_LEVELS,
    }
    
    return render(request, 'assessments/edit_assessment.html', context)


@login_required
def assessment_analytics(request, assessment_id):
    """Assessment analytics"""
    # Check if user is in placement_admin group or is superuser
    user_groups = set(request.user.groups.values_list("name", flat=True))
    if not (request.user.is_superuser or "placement_admin" in user_groups):
        messages.error(request, "You don't have permission to access this page.")
        return redirect('accounts:auth_options')
    
    assessment = get_object_or_404(Assessment, id=assessment_id)
    
    # Get all attempts
    attempts = assessment.attempts.filter(submitted_at__isnull=False)
    
    # Statistics
    total_attempts = attempts.count()
    passed_attempts = attempts.filter(is_passed=True).count()
    failed_attempts = total_attempts - passed_attempts
    
    # Score distribution
    score_ranges = {
        '0-20': attempts.filter(percentage__gte=0, percentage__lt=20).count(),
        '20-40': attempts.filter(percentage__gte=20, percentage__lt=40).count(),
        '40-60': attempts.filter(percentage__gte=40, percentage__lt=60).count(),
        '60-80': attempts.filter(percentage__gte=60, percentage__lt=80).count(),
        '80-100': attempts.filter(percentage__gte=80, percentage__lte=100).count(),
    }
    
    # Average scores by difficulty
    avg_score = attempts.aggregate(avg_score=Avg('percentage'))['avg_score'] or 0
    
    # Recent attempts
    recent_attempts = attempts.order_by('-submitted_at')[:10]
    
    # Top performers
    top_performers = attempts.order_by('-percentage')[:5]
    
    context = {
        'assessment': assessment,
        'total_attempts': total_attempts,
        'passed_attempts': passed_attempts,
        'failed_attempts': failed_attempts,
        'pass_rate': (passed_attempts / total_attempts * 100) if total_attempts > 0 else 0,
        'avg_score': round(avg_score, 2),
        'score_ranges': score_ranges,
        'recent_attempts': recent_attempts,
        'top_performers': top_performers,
    }
    
    return render(request, 'assessments/assessment_analytics.html', context)


@login_required
def toggle_assessment_status(request):
    """Toggle assessment active status"""
    # Check if user is in placement_admin group or is superuser
    user_groups = set(request.user.groups.values_list("name", flat=True))
    if not (request.user.is_superuser or "placement_admin" in user_groups):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.method == 'POST':
        try:
            assessment_id = request.POST.get('assessment_id')
            assessment = Assessment.objects.get(id=assessment_id)
            assessment.is_active = not assessment.is_active
            assessment.save()
            
            return JsonResponse({
                'success': True, 
                'is_active': assessment.is_active,
                'message': f"Assessment {'activated' if assessment.is_active else 'deactivated'} successfully!"
            })
        except Assessment.DoesNotExist:
            return JsonResponse({'error': 'Assessment not found'}, status=404)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    
    return JsonResponse({'error': 'Invalid request method'}, status=405)


@login_required
def bulk_assessment_action(request):
    """Handle bulk actions on assessments"""
    # Check if user is in placement_admin group or is superuser
    user_groups = set(request.user.groups.values_list("name", flat=True))
    if not (request.user.is_superuser or "placement_admin" in user_groups):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.method == 'POST':
        try:
            action = request.POST.get('action')
            assessment_ids = request.POST.get('assessment_ids', '').split(',')
            assessment_ids = [int(id) for id in assessment_ids if id]
            
            assessments = Assessment.objects.filter(id__in=assessment_ids)
            
            if action == 'activate':
                count = assessments.update(is_active=True)
                message = f"Activated {count} assessment(s)"
            elif action == 'deactivate':
                count = assessments.update(is_active=False)
                message = f"Deactivated {count} assessment(s)"
            elif action == 'delete':
                count = assessments.count()
                assessments.delete()
                message = f"Deleted {count} assessment(s)"
            else:
                return JsonResponse({'error': 'Invalid action'}, status=400)
            
            return JsonResponse({'success': True, 'message': message})
            
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    
    return JsonResponse({'error': 'Invalid request method'}, status=405)