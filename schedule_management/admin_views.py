from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db.models import Q, Count, Avg, Sum
from django.core.paginator import Paginator
from django.utils import timezone
from django.template.loader import render_to_string
from django.conf import settings
import csv
from datetime import datetime, timedelta

from .models import (
    DriveRegistration, InterviewRound, RoundParticipation,
    InterviewFeedback, JobHistory, SelectedCandidate, DriveNotification
)
from drives.models import PlacementDrive
from students.models import Student
from companies.models import Company
from applications.models import Application


@login_required
def admin_schedule_dashboard(request):
    """Admin dashboard for schedule management"""
    # Statistics
    total_drives = PlacementDrive.objects.count()
    # Since PlacementDrive doesn't have status field, we'll use date-based logic
    today = timezone.now().date()
    active_drives = PlacementDrive.objects.filter(date=today).count()
    completed_drives = PlacementDrive.objects.filter(date__lt=today).count()
    total_selections = SelectedCandidate.objects.count()
    
    # This month's drives
    this_month = timezone.now().replace(day=1)
    next_month = (this_month + timedelta(days=32)).replace(day=1)
    monthly_drives = PlacementDrive.objects.filter(
        date__gte=this_month.date(),
        date__lt=next_month.date()
    ).count()
    
    # Upcoming drives
    upcoming_drives = PlacementDrive.objects.filter(
        date__gte=today
    ).order_by('date', 'time')[:5]
    
    # Recent selections
    recent_selections = SelectedCandidate.objects.select_related(
        'student', 'job_history__company'
    ).order_by('-selected_at')[:10]
    
    # Company performance
    company_performance = JobHistory.objects.values('company__name').annotate(
        total_drives=Count('id'),
        total_selections=Sum('selected_candidates'),
        avg_success_rate=Avg('success_rate')
    ).order_by('-total_selections')[:5]
    
    context = {
        'total_drives': total_drives,
        'active_drives': active_drives,
        'completed_drives': completed_drives,
        'total_selections': total_selections,
        'monthly_drives': monthly_drives,
        'upcoming_drives': upcoming_drives,
        'recent_selections': recent_selections,
        'company_performance': company_performance,
    }
    
    return render(request, 'schedule_management/admin_dashboard.html', context)


@login_required
def admin_manage_drives(request):
    """Admin view to manage all drives"""
    drives = PlacementDrive.objects.all().order_by('-date', '-time')
    
    # Filtering
    status_filter = request.GET.get('status', '').strip()
    type_filter = request.GET.get('type', '').strip()
    company_filter = request.GET.get('company', '').strip()
    search_query = request.GET.get('search', '').strip()
    
    if status_filter and status_filter != 'None':
        today = timezone.now().date()
        if status_filter == 'upcoming':
            drives = drives.filter(date__gte=today)
        elif status_filter == 'completed':
            drives = drives.filter(date__lt=today)
        elif status_filter == 'today':
            drives = drives.filter(date=today)
    
    if type_filter and type_filter != 'None':
        drives = drives.filter(mode=type_filter)
    
    if company_filter and company_filter != 'None':
        drives = drives.filter(company__icontains=company_filter)
    
    if search_query and search_query != 'None' and search_query != '':
        drives = drives.filter(
            Q(title__icontains=search_query) | 
            Q(company__icontains=search_query)
        )
    
    # Get filter options - get unique company names from drives
    companies = PlacementDrive.objects.values_list('company', flat=True).distinct().order_by('company')
    
    # Pagination
    paginator = Paginator(drives, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'drives': page_obj,
        'companies': companies,
        'current_filters': {
            'status': status_filter,
            'type': type_filter,
            'company': company_filter,
            'search': search_query,
        }
    }
    
    return render(request, 'schedule_management/admin_manage_drives.html', context)


@login_required
def admin_drive_analytics(request, drive_id):
    """Analytics for a specific drive"""
    drive = get_object_or_404(PlacementDrive, id=drive_id)
    
    # Get registrations
    registrations = DriveRegistration.objects.filter(drive=drive)
    total_registrations = registrations.count()
    shortlisted_count = registrations.filter(is_shortlisted=True).count()
    
    # Get rounds
    rounds = InterviewRound.objects.filter(drive=drive).order_by('order')
    
    # Get feedback statistics
    feedbacks = InterviewFeedback.objects.filter(round__drive=drive)
    total_feedbacks = feedbacks.count()
    
    # Calculate average ratings
    avg_ratings = {}
    for round_obj in rounds:
        round_feedbacks = feedbacks.filter(round=round_obj)
        if round_feedbacks.exists():
            avg_ratings[round_obj.id] = {
                'technical': round_feedbacks.aggregate(avg=Avg('technical_knowledge'))['avg'] or 0,
                'communication': round_feedbacks.aggregate(avg=Avg('communication'))['avg'] or 0,
                'overall': round_feedbacks.aggregate(avg=Avg('overall_rating'))['avg'] or 0,
            }
    
    # Get decisions
    decisions = feedbacks.values('decision').annotate(count=Count('id'))
    
    # Get selected candidates
    selected_candidates = SelectedCandidate.objects.filter(job_history__drive=drive)
    
    context = {
        'drive': drive,
        'total_registrations': total_registrations,
        'shortlisted_count': shortlisted_count,
        'rounds': rounds,
        'total_feedbacks': total_feedbacks,
        'avg_ratings': avg_ratings,
        'decisions': decisions,
        'selected_candidates': selected_candidates,
    }
    
    return render(request, 'schedule_management/admin_drive_analytics.html', context)


@login_required
def admin_round_management(request, round_id):
    """Manage a specific round"""
    round_obj = get_object_or_404(InterviewRound, id=round_id)
    
    # Get participants
    participants = RoundParticipation.objects.filter(round=round_obj).select_related('student')
    
    # Get feedback
    feedbacks = InterviewFeedback.objects.filter(round=round_obj).select_related('student', 'interviewer')
    
    # Get statistics
    total_participants = participants.count()
    present_count = participants.filter(is_present=True).count()
    feedback_count = feedbacks.count()
    
    context = {
        'round': round_obj,
        'participants': participants,
        'feedbacks': feedbacks,
        'total_participants': total_participants,
        'present_count': present_count,
        'feedback_count': feedback_count,
    }
    
    return render(request, 'schedule_management/admin_round_management.html', context)


@login_required
def admin_export_drive_data(request, drive_id):
    """Export drive data to CSV"""
    drive = get_object_or_404(PlacementDrive, id=drive_id)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{drive.title}_data.csv"'
    
    writer = csv.writer(response)
    
    # Write headers
    writer.writerow([
        'Student Name', 'Roll No', 'Email', 'Department', 'CGPA', 
        'Registration Date', 'Shortlisted', 'Round', 'Overall Rating', 
        'Decision', 'Package Offered', 'Job Role'
    ])
    
    # Get all registrations with their feedback
    registrations = DriveRegistration.objects.filter(drive=drive).select_related('student')
    
    for registration in registrations:
        # Get latest feedback
        latest_feedback = InterviewFeedback.objects.filter(
            round__drive=drive,
            student=registration.student
        ).order_by('-submitted_at').first()
        
        # Get selection details
        selection = SelectedCandidate.objects.filter(
            job_history__drive=drive,
            student=registration.student
        ).first()
        
        writer.writerow([
            registration.student.name,
            registration.student.roll_no,
            registration.student.email,
            registration.student.dept,
            registration.student.cgpa,
            registration.registered_at.strftime('%Y-%m-%d'),
            'Yes' if registration.is_shortlisted else 'No',
            latest_feedback.round.round_name if latest_feedback else '',
            latest_feedback.overall_rating if latest_feedback else '',
            latest_feedback.get_decision_display() if latest_feedback else '',
            selection.package_offered if selection else '',
            selection.job_role if selection else '',
        ])
    
    return response


@login_required
def admin_export_round_feedback(request, round_id):
    """Export round feedback to CSV"""
    round_obj = get_object_or_404(InterviewRound, id=round_id)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{round_obj.round_name}_feedback.csv"'
    
    writer = csv.writer(response)
    
    # Write headers
    writer.writerow([
        'Student Name', 'Roll No', 'Interviewer', 'Technical Knowledge',
        'Problem Solving', 'Coding Skills', 'Communication', 'Confidence',
        'Attitude', 'Teamwork', 'Overall Rating', 'Decision', 'Feedback',
        'Strengths', 'Areas for Improvement', 'Interview Duration', 'Submitted At'
    ])
    
    # Get all feedback
    feedbacks = InterviewFeedback.objects.filter(round=round_obj).select_related('student', 'interviewer')
    
    for feedback in feedbacks:
        writer.writerow([
            feedback.student.name,
            feedback.student.roll_no,
            feedback.interviewer.username,
            feedback.technical_knowledge or '',
            feedback.problem_solving or '',
            feedback.coding_skills or '',
            feedback.communication or '',
            feedback.confidence or '',
            feedback.attitude or '',
            feedback.teamwork or '',
            feedback.overall_rating,
            feedback.get_decision_display(),
            feedback.feedback_text,
            feedback.strengths,
            feedback.areas_for_improvement,
            feedback.interview_duration or '',
            feedback.submitted_at.strftime('%Y-%m-%d %H:%M'),
        ])
    
    return response


@login_required
def admin_company_performance(request):
    """Company performance analytics"""
    # Get company performance data
    company_data = JobHistory.objects.values('company__name').annotate(
        total_drives=Count('id'),
        total_applications=Sum('total_applications'),
        total_selections=Sum('selected_candidates'),
        avg_success_rate=Avg('success_rate'),
        total_packages_value=Sum('total_packages_value')
    ).order_by('-total_selections')
    
    # Get recent drives by company
    recent_drives = PlacementDrive.objects.order_by('-date', '-time')[:10]
    
    # Get top performing companies
    top_companies = company_data[:10]
    
    context = {
        'company_data': company_data,
        'recent_drives': recent_drives,
        'top_companies': top_companies,
    }
    
    return render(request, 'schedule_management/admin_company_performance.html', context)


@login_required
def admin_send_notification(request, drive_id):
    """Send notification for a drive"""
    drive = get_object_or_404(PlacementDrive, id=drive_id)
    
    if request.method == 'POST':
        notification_type = request.POST.get('notification_type')
        title = request.POST.get('title')
        message = request.POST.get('message')
        target_audience = request.POST.get('target_audience')
        
        if not all([notification_type, title, message, target_audience]):
            messages.error(request, "Please fill in all required fields.")
            return redirect('schedule_management:admin_send_notification', drive_id=drive_id)
        
        try:
            notification = DriveNotification.objects.create(
                drive=drive,
                notification_type=notification_type,
                title=title,
                message=message,
                target_audience=target_audience
            )
            
            # Here you would implement the actual notification sending logic
            # For now, just mark as sent
            notification.is_sent = True
            notification.sent_at = timezone.now()
            notification.save()
            
            messages.success(request, "Notification sent successfully!")
            return redirect('schedule_management:admin_drive_analytics', drive_id=drive_id)
            
        except Exception as e:
            messages.error(request, f"Error sending notification: {str(e)}")
    
    context = {
        'drive': drive,
    }
    
    return render(request, 'schedule_management/admin_send_notification.html', context)


# Drive CRUD Operations
@login_required
def create_drive(request):
    """Create a new placement drive"""
    if not request.user.is_staff:
        messages.error(request, "You don't have permission to access this page.")
        return redirect('schedule_management:dashboard')
    
    if request.method == 'POST':
        title = request.POST.get('title')
        company = request.POST.get('company')
        date = request.POST.get('date')
        time = request.POST.get('time')
        mode = request.POST.get('mode')
        venue_or_link = request.POST.get('venue_or_link')
        min_cgpa = request.POST.get('min_cgpa')
        eligible_departments = request.POST.get('eligible_departments')
        skills = request.POST.get('skills')
        
        try:
            drive = PlacementDrive.objects.create(
                title=title,
                company=company,
                date=date,
                time=time,
                mode=mode,
                venue_or_link=venue_or_link,
                min_cgpa=float(min_cgpa),
                eligible_departments=eligible_departments,
                skills=skills,
                created_by=request.user
            )
            
            messages.success(request, f"Drive '{drive.title}' created successfully!")
            return redirect('executive:admin_manage_drives')
            
        except Exception as e:
            messages.error(request, f"Error creating drive: {str(e)}")
    
    context = {
        'mode_choices': [('online', 'Online'), ('offline', 'Offline')],
    }
    
    return render(request, 'schedule_management/create_drive.html', context)


@login_required
def view_drive(request, drive_id):
    """View drive details"""
    if not request.user.is_staff:
        messages.error(request, "You don't have permission to access this page.")
        return redirect('schedule_management:dashboard')
    
    drive = get_object_or_404(PlacementDrive, id=drive_id)
    
    # Get registrations if any
    registrations = getattr(drive, 'registrations', None)
    if registrations:
        total_registrations = registrations.count()
        shortlisted_count = registrations.filter(is_shortlisted=True).count()
    else:
        total_registrations = 0
        shortlisted_count = 0
    
    context = {
        'drive': drive,
        'total_registrations': total_registrations,
        'shortlisted_count': shortlisted_count,
    }
    
    return render(request, 'schedule_management/view_drive.html', context)


@login_required
def edit_drive(request, drive_id):
    """Edit a placement drive"""
    if not request.user.is_staff:
        messages.error(request, "You don't have permission to access this page.")
        return redirect('schedule_management:dashboard')
    
    drive = get_object_or_404(PlacementDrive, id=drive_id)
    
    if request.method == 'POST':
        drive.title = request.POST.get('title')
        drive.company = request.POST.get('company')
        drive.date = request.POST.get('date')
        drive.time = request.POST.get('time')
        drive.mode = request.POST.get('mode')
        drive.venue_or_link = request.POST.get('venue_or_link')
        drive.min_cgpa = float(request.POST.get('min_cgpa'))
        drive.eligible_departments = request.POST.get('eligible_departments')
        drive.skills = request.POST.get('skills')
        
        try:
            drive.save()
            messages.success(request, f"Drive '{drive.title}' updated successfully!")
            return redirect('executive:admin_manage_drives')
            
        except Exception as e:
            messages.error(request, f"Error updating drive: {str(e)}")
    
    context = {
        'drive': drive,
        'mode_choices': [('online', 'Online'), ('offline', 'Offline')],
    }
    
    return render(request, 'schedule_management/edit_drive.html', context)


@login_required
def delete_drive(request, drive_id):
    """Delete a placement drive"""
    if not request.user.is_staff:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.method == 'POST':
        try:
            drive = PlacementDrive.objects.get(id=drive_id)
            drive_title = drive.title
            drive.delete()
            
            return JsonResponse({
                'success': True, 
                'message': f"Drive '{drive_title}' deleted successfully!"
            })
        except PlacementDrive.DoesNotExist:
            return JsonResponse({'error': 'Drive not found'}, status=404)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    
    return JsonResponse({'error': 'Invalid request method'}, status=405)


@login_required
def drive_analytics(request, drive_id):
    """Drive analytics"""
    if not request.user.is_staff:
        messages.error(request, "You don't have permission to access this page.")
        return redirect('schedule_management:dashboard')
    
    drive = get_object_or_404(PlacementDrive, id=drive_id)
    
    # Get registrations if any
    registrations = getattr(drive, 'registrations', None)
    if registrations:
        total_registrations = registrations.count()
        shortlisted_count = registrations.filter(is_shortlisted=True).count()
        recent_registrations = registrations.order_by('-registered_at')[:10]
    else:
        total_registrations = 0
        shortlisted_count = 0
        recent_registrations = []
    
    # Calculate statistics
    shortlist_rate = (shortlisted_count / total_registrations * 100) if total_registrations > 0 else 0
    
    context = {
        'drive': drive,
        'total_registrations': total_registrations,
        'shortlisted_count': shortlisted_count,
        'shortlist_rate': round(shortlist_rate, 2),
        'recent_registrations': recent_registrations,
    }
    
    return render(request, 'schedule_management/drive_analytics.html', context)
