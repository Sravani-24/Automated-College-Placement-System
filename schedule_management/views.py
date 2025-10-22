from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q, Count, Avg, Sum
from django.core.paginator import Paginator
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from datetime import datetime, timedelta
import json

from .models import (
    PlacementDrive, DriveRegistration, InterviewRound, RoundParticipation,
    InterviewFeedback, JobHistory, SelectedCandidate, DriveNotification
)
from students.models import Student
from companies.models import Company
from applications.models import Application


@login_required
def schedule_dashboard(request):
    """Main dashboard for schedule management"""
    today = timezone.now().date()
    
    # Upcoming drives
    upcoming_drives = PlacementDrive.objects.filter(
        date__gte=today
    ).order_by('date', 'time')[:5]
    
    # Recent drives
    recent_drives = PlacementDrive.objects.filter(
        date__lt=today
    ).order_by('-date', '-time')[:5]
    
    # Statistics
    total_drives = PlacementDrive.objects.count()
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
    
    context = {
        'upcoming_drives': upcoming_drives,
        'recent_drives': recent_drives,
        'total_drives': total_drives,
        'active_drives': active_drives,
        'completed_drives': completed_drives,
        'total_selections': total_selections,
        'monthly_drives': monthly_drives,
    }
    
    return render(request, 'schedule_management/dashboard.html', context)


@login_required
def manage_drives(request):
    """Manage placement drives"""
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
    
    return render(request, 'schedule_management/manage_drives.html', context)


@login_required
def create_drive(request):
    """Create a new placement drive"""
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
        
        if not all([title, company, date, time, mode, venue_or_link]):
            messages.error(request, "Please fill in all required fields.")
            return redirect('schedule_management:create_drive')
        
        try:
            drive = PlacementDrive.objects.create(
                title=title,
                company=company,
                date=date,
                time=time,
                mode=mode,
                venue_or_link=venue_or_link,
                min_cgpa=float(min_cgpa) if min_cgpa else 0.0,
                eligible_departments=eligible_departments or '',
                skills=skills or '',
                created_by=request.user
            )
            
            messages.success(request, f"Placement drive '{title}' created successfully!")
            return redirect('schedule_management:drive_detail', drive_id=drive.id)
            
        except Exception as e:
            messages.error(request, f"Error creating drive: {str(e)}")
    
    context = {
        'mode_choices': [('online', 'Online'), ('offline', 'Offline')],
    }
    
    return render(request, 'schedule_management/create_drive.html', context)


@login_required
def drive_detail(request, drive_id):
    """View drive details and manage rounds"""
    drive = get_object_or_404(PlacementDrive, id=drive_id)
    
    # Get registrations if any
    registrations = getattr(drive, 'registrations', None)
    if registrations:
        total_registrations = registrations.count()
        shortlisted_count = registrations.filter(is_shortlisted=True).count()
    else:
        total_registrations = 0
        shortlisted_count = 0
    
    # Get interview rounds if any
    rounds = getattr(drive, 'interview_rounds', None)
    if rounds:
        rounds = rounds.order_by('order')
    else:
        rounds = []
    
    context = {
        'drive': drive,
        'registrations': registrations or [],
        'rounds': rounds,
        'total_registrations': total_registrations,
        'shortlisted_count': shortlisted_count,
    }
    
    return render(request, 'schedule_management/drive_detail.html', context)


@login_required
def create_round(request, drive_id):
    """Create an interview round"""
    drive = get_object_or_404(PlacementDrive, id=drive_id)
    
    if request.method == 'POST':
        round_name = request.POST.get('round_name')
        round_type = request.POST.get('round_type')
        scheduled_date = request.POST.get('scheduled_date')
        duration = request.POST.get('duration')
        venue = request.POST.get('venue')
        max_candidates = request.POST.get('max_candidates')
        instructions = request.POST.get('instructions', '')
        is_mandatory = request.POST.get('is_mandatory') == 'on'
        
        if not all([round_name, round_type, scheduled_date, duration, venue]):
            messages.error(request, "Please fill in all required fields.")
            return redirect('schedule_management:create_round', drive_id=drive_id)
        
        try:
            scheduled_datetime = datetime.fromisoformat(scheduled_date.replace('Z', '+00:00'))
            
            round_obj = InterviewRound.objects.create(
                drive=drive,
                round_name=round_name,
                round_type=round_type,
                scheduled_date=scheduled_datetime,
                duration_minutes=int(duration),
                venue=venue,
                max_candidates=int(max_candidates) if max_candidates else None,
                instructions=instructions,
                is_mandatory=is_mandatory
            )
            
            messages.success(request, f"Interview round '{round_name}' created successfully!")
            return redirect('schedule_management:drive_detail', drive_id=drive_id)
            
        except Exception as e:
            messages.error(request, f"Error creating round: {str(e)}")
    
    context = {
        'drive': drive,
    }
    
    return render(request, 'schedule_management/create_round.html', context)


@login_required
def round_detail(request, round_id):
    """View round details and manage participants"""
    round_obj = get_object_or_404(InterviewRound, id=round_id)
    
    # Get participants
    participants = RoundParticipation.objects.filter(round=round_obj).select_related('student')
    
    # Get feedback
    feedbacks = InterviewFeedback.objects.filter(round=round_obj).select_related('student', 'interviewer')
    
    context = {
        'round': round_obj,
        'participants': participants,
        'feedbacks': feedbacks,
    }
    
    return render(request, 'schedule_management/round_detail.html', context)


@login_required
def submit_feedback(request, round_id, student_id):
    """Submit interview feedback"""
    round_obj = get_object_or_404(InterviewRound, id=round_id)
    student = get_object_or_404(Student, id=student_id)
    
    if request.method == 'POST':
        # Technical Skills
        technical_knowledge = request.POST.get('technical_knowledge')
        problem_solving = request.POST.get('problem_solving')
        coding_skills = request.POST.get('coding_skills')
        
        # Soft Skills
        communication = request.POST.get('communication')
        confidence = request.POST.get('confidence')
        attitude = request.POST.get('attitude')
        teamwork = request.POST.get('teamwork')
        
        # Overall Assessment
        overall_rating = request.POST.get('overall_rating')
        decision = request.POST.get('decision')
        feedback_text = request.POST.get('feedback_text')
        strengths = request.POST.get('strengths', '')
        areas_for_improvement = request.POST.get('areas_for_improvement', '')
        
        # Additional Information
        interview_duration = request.POST.get('interview_duration')
        additional_notes = request.POST.get('additional_notes', '')
        
        if not all([overall_rating, decision, feedback_text]):
            messages.error(request, "Please fill in all required fields.")
            return redirect('schedule_management:submit_feedback', round_id=round_id, student_id=student_id)
        
        try:
            feedback, created = InterviewFeedback.objects.get_or_create(
                round=round_obj,
                student=student,
                interviewer=request.user,
                defaults={
                    'technical_knowledge': int(technical_knowledge) if technical_knowledge else None,
                    'problem_solving': int(problem_solving) if problem_solving else None,
                    'coding_skills': int(coding_skills) if coding_skills else None,
                    'communication': int(communication) if communication else None,
                    'confidence': int(confidence) if confidence else None,
                    'attitude': int(attitude) if attitude else None,
                    'teamwork': int(teamwork) if teamwork else None,
                    'overall_rating': int(overall_rating),
                    'decision': decision,
                    'feedback_text': feedback_text,
                    'strengths': strengths,
                    'areas_for_improvement': areas_for_improvement,
                    'interview_duration': int(interview_duration) if interview_duration else None,
                    'additional_notes': additional_notes,
                }
            )
            
            if not created:
                # Update existing feedback
                feedback.technical_knowledge = int(technical_knowledge) if technical_knowledge else None
                feedback.problem_solving = int(problem_solving) if problem_solving else None
                feedback.coding_skills = int(coding_skills) if coding_skills else None
                feedback.communication = int(communication) if communication else None
                feedback.confidence = int(confidence) if confidence else None
                feedback.attitude = int(attitude) if attitude else None
                feedback.teamwork = int(teamwork) if teamwork else None
                feedback.overall_rating = int(overall_rating)
                feedback.decision = decision
                feedback.feedback_text = feedback_text
                feedback.strengths = strengths
                feedback.areas_for_improvement = areas_for_improvement
                feedback.interview_duration = int(interview_duration) if interview_duration else None
                feedback.additional_notes = additional_notes
                feedback.save()
            
            messages.success(request, f"Feedback submitted successfully for {student.name}!")
            return redirect('schedule_management:round_detail', round_id=round_id)
            
        except Exception as e:
            messages.error(request, f"Error submitting feedback: {str(e)}")
    
    context = {
        'round': round_obj,
        'student': student,
    }
    
    return render(request, 'schedule_management/submit_feedback.html', context)


@login_required
def job_history(request):
    """View job history and selected candidates"""
    # Get job history
    job_histories = JobHistory.objects.all().order_by('-drive_started_at')
    
    # Filtering
    company_filter = request.GET.get('company', '').strip()
    year_filter = request.GET.get('year', '').strip()
    search_query = request.GET.get('search', '').strip()
    
    if company_filter and company_filter != 'None':
        job_histories = job_histories.filter(company__name__icontains=company_filter)
    
    if year_filter and year_filter != 'None':
        job_histories = job_histories.filter(drive_started_at__year=year_filter)
    
    if search_query and search_query != 'None' and search_query != '':
        job_histories = job_histories.filter(
            Q(drive__title__icontains=search_query) | 
            Q(company__name__icontains=search_query)
        )
    
    # Get filter options
    companies = Company.objects.filter(status='active').order_by('name')
    years = JobHistory.objects.values_list('drive_started_at__year', flat=True).distinct().order_by('-drive_started_at__year')
    
    # Pagination
    paginator = Paginator(job_histories, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'job_histories': page_obj,
        'companies': companies,
        'years': years,
        'current_filters': {
            'company': company_filter,
            'year': year_filter,
            'search': search_query,
        }
    }
    
    return render(request, 'schedule_management/job_history.html', context)


@login_required
def selected_candidates(request, job_history_id):
    """View selected candidates for a specific job history"""
    job_history = get_object_or_404(JobHistory, id=job_history_id)
    selected_candidates = SelectedCandidate.objects.filter(job_history=job_history).select_related('student')
    
    context = {
        'job_history': job_history,
        'selected_candidates': selected_candidates,
    }
    
    return render(request, 'schedule_management/selected_candidates.html', context)


@login_required
def mark_selected(request, round_id, student_id):
    """Mark a student as selected"""
    round_obj = get_object_or_404(InterviewRound, id=round_id)
    student = get_object_or_404(Student, id=student_id)
    
    if request.method == 'POST':
        package_offered = request.POST.get('package_offered')
        job_role = request.POST.get('job_role')
        joining_date = request.POST.get('joining_date')
        selection_round = request.POST.get('selection_round', '')
        special_notes = request.POST.get('special_notes', '')
        
        if not all([package_offered, job_role]):
            messages.error(request, "Please fill in all required fields.")
            return redirect('schedule_management:mark_selected', round_id=round_id, student_id=student_id)
        
        try:
            # Get or create job history
            job_history, created = JobHistory.objects.get_or_create(
                drive=round_obj.drive,
                company=round_obj.drive.company,
                defaults={
                    'total_applications': 0,
                    'shortlisted_candidates': 0,
                    'interviewed_candidates': 0,
                    'selected_candidates': 0,
                    'offers_made': 0,
                    'offers_accepted': 0,
                    'drive_started_at': round_obj.drive.scheduled_date,
                }
            )
            
            # Get or create application
            application, created = Application.objects.get_or_create(
                student=student,
                company=round_obj.drive.company,
                defaults={
                    'status': 'offer',
                }
            )
            
            # Create selected candidate record
            selected_candidate, created = SelectedCandidate.objects.get_or_create(
                job_history=job_history,
                student=student,
                application=application,
                defaults={
                    'package_offered': float(package_offered),
                    'job_role': job_role,
                    'joining_date': datetime.strptime(joining_date, '%Y-%m-%d').date() if joining_date else None,
                    'selection_round': selection_round,
                    'special_notes': special_notes,
                }
            )
            
            if not created:
                selected_candidate.package_offered = float(package_offered)
                selected_candidate.job_role = job_role
                selected_candidate.joining_date = datetime.strptime(joining_date, '%Y-%m-%d').date() if joining_date else None
                selected_candidate.selection_round = selection_round
                selected_candidate.special_notes = special_notes
                selected_candidate.save()
            
            # Update job history
            job_history.selected_candidates += 1
            job_history.offers_made += 1
            job_history.save()
            
            # Update student status
            student.status = 'placed'
            student.save()
            
            messages.success(request, f"{student.name} marked as selected!")
            return redirect('schedule_management:round_detail', round_id=round_id)
            
        except Exception as e:
            messages.error(request, f"Error marking student as selected: {str(e)}")
    
    context = {
        'round': round_obj,
        'student': student,
    }
    
    return render(request, 'schedule_management/mark_selected.html', context)
