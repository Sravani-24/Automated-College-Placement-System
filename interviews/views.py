from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.utils import timezone
from datetime import datetime, timedelta
import json

from .models import Interview, InterviewFeedback, InterviewSlot, InterviewReschedule, VideoInterview
from applications.models import Application
from communications.services import CommunicationManager
from accounts.decorators import require_groups


@login_required
def interview_dashboard(request):
    """Interview dashboard for different user types"""
    user = request.user
    
    if user.groups.filter(name='student').exists():
        return student_interview_dashboard(request)
    elif user.groups.filter(name='company').exists():
        return company_interview_dashboard(request)
    elif user.groups.filter(name='placement_admin').exists():
        return admin_interview_dashboard(request)
    else:
        return render(request, 'interviews/access_denied.html')


def student_interview_dashboard(request):
    """Student's interview dashboard"""
    student = request.user.student_profile
    applications = Application.objects.filter(student=student)
    
    # Get all interviews for student's applications
    interviews = Interview.objects.filter(application__in=applications)
    
    # Filter by status
    status_filter = request.GET.get('status', 'all')
    if status_filter == 'upcoming':
        interviews = interviews.filter(
            scheduled_at__gt=timezone.now(),
            status='scheduled'
        )
    elif status_filter == 'completed':
        interviews = interviews.filter(status='completed')
    elif status_filter == 'cancelled':
        interviews = interviews.filter(status='cancelled')
    
    # Pagination
    paginator = Paginator(interviews, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'interviews': page_obj,
        'status_filter': status_filter,
        'upcoming_count': interviews.filter(
            scheduled_at__gt=timezone.now(),
            status='scheduled'
        ).count(),
        'completed_count': interviews.filter(status='completed').count(),
    }
    
    return render(request, 'interviews/student_dashboard.html', context)


def company_interview_dashboard(request):
    """Company's interview dashboard"""
    # Get interviews for company's job applications
    company_applications = Application.objects.filter(
        company__posted_by=request.user
    )
    interviews = Interview.objects.filter(application__in=company_applications)
    
    # Filter by status
    status_filter = request.GET.get('status', 'all')
    if status_filter == 'upcoming':
        interviews = interviews.filter(
            scheduled_at__gt=timezone.now(),
            status='scheduled'
        )
    elif status_filter == 'completed':
        interviews = interviews.filter(status='completed')
    elif status_filter == 'pending_feedback':
        interviews = interviews.filter(
            status='completed',
            feedback__isnull=True
        )
    
    # Pagination
    paginator = Paginator(interviews, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'interviews': page_obj,
        'status_filter': status_filter,
        'upcoming_count': interviews.filter(
            scheduled_at__gt=timezone.now(),
            status='scheduled'
        ).count(),
        'pending_feedback_count': interviews.filter(
            status='completed',
            feedback__isnull=True
        ).count(),
    }
    
    return render(request, 'interviews/company_dashboard.html', context)


def admin_interview_dashboard(request):
    """Admin's interview dashboard"""
    interviews = Interview.objects.all()
    
    # Filter by status
    status_filter = request.GET.get('status', 'all')
    if status_filter == 'upcoming':
        interviews = interviews.filter(
            scheduled_at__gt=timezone.now(),
            status='scheduled'
        )
    elif status_filter == 'completed':
        interviews = interviews.filter(status='completed')
    elif status_filter == 'cancelled':
        interviews = interviews.filter(status='cancelled')
    elif status_filter == 'pending_feedback':
        interviews = interviews.filter(
            status='completed',
            feedback__isnull=True
        )
    
    # Pagination
    paginator = Paginator(interviews, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Statistics
    total_interviews = Interview.objects.count()
    upcoming_interviews = Interview.objects.filter(
        scheduled_at__gt=timezone.now(),
        status='scheduled'
    ).count()
    completed_interviews = Interview.objects.filter(status='completed').count()
    pending_feedback = Interview.objects.filter(
        status='completed',
        feedback__isnull=True
    ).count()
    
    context = {
        'interviews': page_obj,
        'status_filter': status_filter,
        'total_interviews': total_interviews,
        'upcoming_interviews': upcoming_interviews,
        'completed_interviews': completed_interviews,
        'pending_feedback': pending_feedback,
    }
    
    return render(request, 'interviews/admin_dashboard.html', context)


@login_required
def interview_detail(request, interview_id):
    """Interview detail view"""
    interview = get_object_or_404(Interview, id=interview_id)
    
    # Check permissions
    user = request.user
    if user.groups.filter(name='student').exists():
        if interview.application.student.user != user:
            messages.error(request, 'You do not have permission to view this interview')
            return redirect('interviews:dashboard')
    elif user.groups.filter(name='company').exists():
        if interview.application.company.posted_by != user:
            messages.error(request, 'You do not have permission to view this interview')
            return redirect('interviews:dashboard')
    
    context = {
        'interview': interview,
        'feedback': getattr(interview, 'feedback', None),
        'can_edit': user.groups.filter(name__in=['placement_admin', 'company']).exists(),
        'can_provide_feedback': user.groups.filter(name__in=['placement_admin', 'company']).exists() and interview.status == 'completed',
    }
    
    return render(request, 'interviews/detail.html', context)


@require_groups("placement_admin", "company")
def schedule_interview(request, application_id):
    """Schedule a new interview"""
    application = get_object_or_404(Application, id=application_id)
    
    if request.method == 'POST':
        interview_type = request.POST.get('interview_type')
        mode = request.POST.get('mode')
        scheduled_at = request.POST.get('scheduled_at')
        duration = request.POST.get('duration', 60)
        venue = request.POST.get('venue', '')
        meeting_link = request.POST.get('meeting_link', '')
        instructions = request.POST.get('instructions', '')
        requirements = request.POST.get('requirements', '')
        
        # Parse datetime
        scheduled_datetime = datetime.fromisoformat(scheduled_at.replace('Z', '+00:00'))
        
        interview = Interview.objects.create(
            application=application,
            interview_type=interview_type,
            mode=mode,
            scheduled_at=scheduled_datetime,
            duration_minutes=int(duration),
            venue=venue,
            meeting_link=meeting_link,
            instructions=instructions,
            requirements=requirements,
            primary_interviewer=request.user
        )
        
        # Add panel members if provided
        panel_member_ids = request.POST.getlist('panel_members')
        if panel_member_ids:
            interview.panel_members.set(panel_member_ids)
        
        # Create video interview settings if online
        if mode == 'online':
            VideoInterview.objects.create(
                interview=interview,
                platform=request.POST.get('video_platform', 'zoom'),
                recording_enabled=request.POST.get('recording_enabled') == 'on',
                password_protected=request.POST.get('password_protected') == 'on',
            )
        
        # Send notification to student
        CommunicationManager.notify_interview_scheduled(interview)
        
        messages.success(request, 'Interview scheduled successfully')
        return redirect('interviews:detail', interview_id=interview.id)
    
    context = {
        'application': application,
        'interview_types': Interview.INTERVIEW_TYPES,
        'interview_modes': Interview.INTERVIEW_MODES,
        'video_platforms': VideoInterview.platform.field.choices,
    }
    
    return render(request, 'interviews/schedule.html', context)


@require_groups("placement_admin", "company")
def edit_interview(request, interview_id):
    """Edit interview details"""
    interview = get_object_or_404(Interview, id=interview_id)
    
    if request.method == 'POST':
        interview.interview_type = request.POST.get('interview_type')
        interview.mode = request.POST.get('mode')
        interview.scheduled_at = datetime.fromisoformat(
            request.POST.get('scheduled_at').replace('Z', '+00:00')
        )
        interview.duration_minutes = int(request.POST.get('duration', 60))
        interview.venue = request.POST.get('venue', '')
        interview.meeting_link = request.POST.get('meeting_link', '')
        interview.instructions = request.POST.get('instructions', '')
        interview.requirements = request.POST.get('requirements', '')
        interview.save()
        
        # Update panel members
        panel_member_ids = request.POST.getlist('panel_members')
        interview.panel_members.set(panel_member_ids)
        
        messages.success(request, 'Interview updated successfully')
        return redirect('interviews:detail', interview_id=interview.id)
    
    context = {
        'interview': interview,
        'interview_types': Interview.INTERVIEW_TYPES,
        'interview_modes': Interview.INTERVIEW_MODES,
    }
    
    return render(request, 'interviews/edit.html', context)


@require_groups("placement_admin", "company")
def provide_feedback(request, interview_id):
    """Provide interview feedback"""
    interview = get_object_or_404(Interview, id=interview_id)
    
    if request.method == 'POST':
        # Create or update feedback
        feedback, created = InterviewFeedback.objects.get_or_create(
            interview=interview,
            interviewer=request.user,
            defaults={
                'technical_skills': int(request.POST.get('technical_skills')),
                'communication_skills': int(request.POST.get('communication_skills')),
                'problem_solving': int(request.POST.get('problem_solving')),
                'attitude': int(request.POST.get('attitude')),
                'overall_rating': int(request.POST.get('overall_rating')),
                'strengths': request.POST.get('strengths', ''),
                'weaknesses': request.POST.get('weaknesses', ''),
                'technical_notes': request.POST.get('technical_notes', ''),
                'behavioral_notes': request.POST.get('behavioral_notes', ''),
                'recommendations': request.POST.get('recommendations', ''),
                'recommendation': request.POST.get('recommendation'),
                'salary_expectation_met': request.POST.get('salary_expectation_met') == 'on',
                'cultural_fit': int(request.POST.get('cultural_fit')),
                'leadership_potential': int(request.POST.get('leadership_potential')),
            }
        )
        
        if not created:
            # Update existing feedback
            feedback.technical_skills = int(request.POST.get('technical_skills'))
            feedback.communication_skills = int(request.POST.get('communication_skills'))
            feedback.problem_solving = int(request.POST.get('problem_solving'))
            feedback.attitude = int(request.POST.get('attitude'))
            feedback.overall_rating = int(request.POST.get('overall_rating'))
            feedback.strengths = request.POST.get('strengths', '')
            feedback.weaknesses = request.POST.get('weaknesses', '')
            feedback.technical_notes = request.POST.get('technical_notes', '')
            feedback.behavioral_notes = request.POST.get('behavioral_notes', '')
            feedback.recommendations = request.POST.get('recommendations', '')
            feedback.recommendation = request.POST.get('recommendation')
            feedback.salary_expectation_met = request.POST.get('salary_expectation_met') == 'on'
            feedback.cultural_fit = int(request.POST.get('cultural_fit'))
            feedback.leadership_potential = int(request.POST.get('leadership_potential'))
            feedback.save()
        
        # Update application status based on recommendation
        if feedback.recommendation == 'hire':
            interview.application.status = 'offer'
        elif feedback.recommendation == 'reject':
            interview.application.status = 'rejected'
        elif feedback.recommendation == 'next_round':
            interview.application.status = 'interview_scheduled'
        
        interview.application.save()
        
        # Send notification to student
        CommunicationManager.notify_interview_feedback(interview, feedback)
        
        messages.success(request, 'Feedback submitted successfully')
        return redirect('interviews:detail', interview_id=interview.id)
    
    context = {
        'interview': interview,
        'feedback': getattr(interview, 'feedback', None),
        'rating_choices': InterviewFeedback.RATING_CHOICES,
        'recommendation_choices': InterviewFeedback.recommendation.field.choices,
    }
    
    return render(request, 'interviews/feedback.html', context)


@login_required
def request_reschedule(request, interview_id):
    """Request interview reschedule"""
    interview = get_object_or_404(Interview, id=interview_id)
    
    # Check if user can request reschedule
    user = request.user
    if user.groups.filter(name='student').exists():
        if interview.application.student.user != user:
            messages.error(request, 'You cannot reschedule this interview')
            return redirect('interviews:dashboard')
    elif user.groups.filter(name='company').exists():
        if interview.application.company.posted_by != user:
            messages.error(request, 'You cannot reschedule this interview')
            return redirect('interviews:dashboard')
    
    if request.method == 'POST':
        new_datetime = request.POST.get('new_datetime')
        reason = request.POST.get('reason')
        
        reschedule_request = InterviewReschedule.objects.create(
            interview=interview,
            requested_by=user,
            original_datetime=interview.scheduled_at,
            new_datetime=datetime.fromisoformat(new_datetime.replace('Z', '+00:00')),
            reason=reason
        )
        
        # Notify relevant parties
        CommunicationManager.notify_reschedule_request(reschedule_request)
        
        messages.success(request, 'Reschedule request submitted successfully')
        return redirect('interviews:detail', interview_id=interview.id)
    
    context = {
        'interview': interview,
    }
    
    return render(request, 'interviews/request_reschedule.html', context)


@require_groups("placement_admin", "company")
def manage_reschedule_requests(request):
    """Manage reschedule requests"""
    reschedule_requests = InterviewReschedule.objects.filter(status='pending')
    
    # Filter by interview company if user is company
    if request.user.groups.filter(name='company').exists():
        reschedule_requests = reschedule_requests.filter(
            interview__application__company__posted_by=request.user
        )
    
    # Pagination
    paginator = Paginator(reschedule_requests, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'reschedule_requests': page_obj,
    }
    
    return render(request, 'interviews/manage_reschedule.html', context)


@require_groups("placement_admin", "company")
def approve_reschedule(request, reschedule_id):
    """Approve reschedule request"""
    reschedule_request = get_object_or_404(InterviewReschedule, id=reschedule_id)
    
    if request.method == 'POST':
        reschedule_request.status = 'approved'
        reschedule_request.approved_by = request.user
        reschedule_request.approved_at = timezone.now()
        reschedule_request.save()
        
        # Update interview datetime
        reschedule_request.interview.scheduled_at = reschedule_request.new_datetime
        reschedule_request.interview.save()
        
        # Notify student
        CommunicationManager.notify_reschedule_approved(reschedule_request)
        
        messages.success(request, 'Reschedule request approved')
        return redirect('interviews:manage_reschedule')
    
    context = {
        'reschedule_request': reschedule_request,
    }
    
    return render(request, 'interviews/approve_reschedule.html', context)


@require_groups("placement_admin", "company")
def reject_reschedule(request, reschedule_id):
    """Reject reschedule request"""
    reschedule_request = get_object_or_404(InterviewReschedule, id=reschedule_id)
    
    if request.method == 'POST':
        rejection_reason = request.POST.get('rejection_reason')
        
        reschedule_request.status = 'rejected'
        reschedule_request.rejection_reason = rejection_reason
        reschedule_request.approved_by = request.user
        reschedule_request.approved_at = timezone.now()
        reschedule_request.save()
        
        # Notify student
        CommunicationManager.notify_reschedule_rejected(reschedule_request)
        
        messages.success(request, 'Reschedule request rejected')
        return redirect('interviews:manage_reschedule')
    
    context = {
        'reschedule_request': reschedule_request,
    }
    
    return render(request, 'interviews/reject_reschedule.html', context)


@login_required
def interview_calendar(request):
    """Interview calendar view"""
    user = request.user
    
    if user.groups.filter(name='student').exists():
        student = user.student_profile
        applications = Application.objects.filter(student=student)
        interviews = Interview.objects.filter(application__in=applications)
    elif user.groups.filter(name='company').exists():
        company_applications = Application.objects.filter(company__posted_by=user)
        interviews = Interview.objects.filter(application__in=company_applications)
    else:
        interviews = Interview.objects.all()
    
    # Get interviews for the current month
    start_date = timezone.now().replace(day=1)
    end_date = start_date + timedelta(days=31)
    
    month_interviews = interviews.filter(
        scheduled_at__gte=start_date,
        scheduled_at__lte=end_date
    ).order_by('scheduled_at')
    
    context = {
        'interviews': month_interviews,
        'start_date': start_date,
    }
    
    return render(request, 'interviews/calendar.html', context)
