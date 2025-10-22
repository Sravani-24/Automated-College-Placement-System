from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.contrib import messages
import uuid
import secrets
from .models import VideoConference, ConferenceParticipant, ConferenceSettings
from interviews.models import Interview


@login_required
def create_conference(request, interview_id):
    """Create a video conference for an interview"""
    interview = get_object_or_404(Interview, id=interview_id)
    
    # Check if user has permission to create conference
    if not (request.user == interview.student.user or 
            request.user in interview.interviewers.all() or
            request.user.is_staff):
        messages.error(request, "You don't have permission to create this conference.")
        return redirect('interviews:interview_list')
    
    # Create or get existing conference
    conference, created = VideoConference.objects.get_or_create(
        interview=interview,
        defaults={
            'conference_id': str(uuid.uuid4()),
            'meeting_url': f"/video-conference/{interview_id}/",
            'meeting_password': secrets.token_urlsafe(8),
            'status': 'scheduled'
        }
    )
    
    if created:
        # Create default settings
        ConferenceSettings.objects.create(
            conference=conference,
            allow_screen_sharing=True,
            allow_recording=True,
            allow_chat=True,
            waiting_room_enabled=True
        )
        
        # Add participants
        ConferenceParticipant.objects.create(
            conference=conference,
            user=interview.student.user,
            is_host=False
        )
        
        for interviewer in interview.interviewers.all():
            ConferenceParticipant.objects.create(
                conference=conference,
                user=interviewer,
                is_host=True
            )
    
    return redirect('video_conference:join_conference', conference_id=conference.id)


@login_required
def join_conference(request, conference_id):
    """Join a video conference"""
    conference = get_object_or_404(VideoConference, id=conference_id)
    
    # Check if user is a participant
    participant = ConferenceParticipant.objects.filter(
        conference=conference,
        user=request.user
    ).first()
    
    if not participant:
        messages.error(request, "You are not authorized to join this conference.")
        return redirect('interviews:interview_list')
    
    # Update conference status if starting
    if conference.status == 'scheduled':
        conference.status = 'active'
        conference.started_at = timezone.now()
        conference.save()
    
    # Update participant status
    participant.is_present = True
    participant.save()
    
    context = {
        'conference': conference,
        'participant': participant,
        'settings': conference.settings,
    }
    
    return render(request, 'video_conference/conference_room.html', context)


@login_required
def conference_settings(request, conference_id):
    """Update conference settings"""
    conference = get_object_or_404(VideoConference, id=conference_id)
    
    # Check if user is a host
    participant = ConferenceParticipant.objects.filter(
        conference=conference,
        user=request.user,
        is_host=True
    ).first()
    
    if not participant:
        messages.error(request, "You don't have permission to modify settings.")
        return redirect('video_conference:join_conference', conference_id=conference_id)
    
    if request.method == 'POST':
        settings = conference.settings
        settings.allow_screen_sharing = request.POST.get('allow_screen_sharing') == 'on'
        settings.allow_recording = request.POST.get('allow_recording') == 'on'
        settings.allow_chat = request.POST.get('allow_chat') == 'on'
        settings.waiting_room_enabled = request.POST.get('waiting_room_enabled') == 'on'
        settings.auto_record = request.POST.get('auto_record') == 'on'
        settings.max_participants = int(request.POST.get('max_participants', 10))
        settings.save()
        
        messages.success(request, "Settings updated successfully.")
        return redirect('video_conference:join_conference', conference_id=conference_id)
    
    context = {
        'conference': conference,
        'settings': conference.settings,
    }
    
    return render(request, 'video_conference/conference_settings.html', context)


@login_required
@csrf_exempt
def end_conference(request, conference_id):
    """End a video conference"""
    conference = get_object_or_404(VideoConference, id=conference_id)
    
    # Check if user is a host
    participant = ConferenceParticipant.objects.filter(
        conference=conference,
        user=request.user,
        is_host=True
    ).first()
    
    if not participant:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    conference.status = 'ended'
    conference.ended_at = timezone.now()
    
    if conference.started_at:
        conference.duration = conference.ended_at - conference.started_at
    
    conference.save()
    
    return JsonResponse({'success': True})


@login_required
def conference_list(request):
    """List all conferences for the user"""
    user_conferences = VideoConference.objects.filter(
        participants__user=request.user
    ).order_by('-created_at')
    
    context = {
        'conferences': user_conferences,
    }
    
    return render(request, 'video_conference/conference_list.html', context)






