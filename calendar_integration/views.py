from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib import messages
from django.conf import settings
from django.utils import timezone
import requests
import json
from .models import CalendarConnection, CalendarEvent, InterviewCalendarSync, CalendarSyncLog
from .services import GoogleCalendarService, OutlookCalendarService


@login_required
def calendar_settings(request):
    """Display calendar integration settings"""
    connections = CalendarConnection.objects.filter(user=request.user, is_active=True)
    
    context = {
        'connections': connections,
        'google_client_id': getattr(settings, 'GOOGLE_CALENDAR_CLIENT_ID', ''),
        'outlook_client_id': getattr(settings, 'OUTLOOK_CLIENT_ID', ''),
    }
    
    return render(request, 'calendar_integration/settings.html', context)


@login_required
def connect_google_calendar(request):
    """Connect Google Calendar"""
    client_id = getattr(settings, 'GOOGLE_CALENDAR_CLIENT_ID', '')
    redirect_uri = request.build_absolute_uri('/calendar/google/callback/')
    
    auth_url = (
        f"https://accounts.google.com/o/oauth2/v2/auth?"
        f"client_id={client_id}&"
        f"redirect_uri={redirect_uri}&"
        f"scope=https://www.googleapis.com/auth/calendar&"
        f"response_type=code&"
        f"access_type=offline&"
        f"prompt=consent"
    )
    
    return redirect(auth_url)


@login_required
def connect_outlook_calendar(request):
    """Connect Microsoft Outlook Calendar"""
    client_id = getattr(settings, 'OUTLOOK_CLIENT_ID', '')
    redirect_uri = request.build_absolute_uri('/calendar/outlook/callback/')
    
    auth_url = (
        f"https://login.microsoftonline.com/common/oauth2/v2.0/authorize?"
        f"client_id={client_id}&"
        f"redirect_uri={redirect_uri}&"
        f"scope=https://graph.microsoft.com/calendars.readwrite&"
        f"response_type=code&"
        f"response_mode=query"
    )
    
    return redirect(auth_url)


@login_required
def google_callback(request):
    """Handle Google Calendar OAuth callback"""
    code = request.GET.get('code')
    
    if not code:
        messages.error(request, 'Google Calendar authentication failed.')
        return redirect('calendar_integration:settings')
    
    # Exchange code for tokens
    service = GoogleCalendarService()
    tokens = service.get_access_token(code, request)
    
    if not tokens:
        messages.error(request, 'Failed to get Google Calendar access token.')
        return redirect('calendar_integration:settings')
    
    # Get calendar info
    calendar_info = service.get_calendar_info(tokens['access_token'])
    
    # Save connection
    connection, created = CalendarConnection.objects.get_or_create(
        user=request.user,
        calendar_type='google',
        defaults={
            'access_token': tokens['access_token'],
            'refresh_token': tokens.get('refresh_token', ''),
            'token_expires_at': timezone.now() + timezone.timedelta(seconds=tokens.get('expires_in', 3600)),
            'calendar_id': calendar_info.get('id', 'primary'),
            'calendar_name': calendar_info.get('summary', 'Google Calendar'),
        }
    )
    
    if not created:
        connection.access_token = tokens['access_token']
        connection.refresh_token = tokens.get('refresh_token', connection.refresh_token)
        connection.token_expires_at = timezone.now() + timezone.timedelta(seconds=tokens.get('expires_in', 3600))
        connection.calendar_id = calendar_info.get('id', 'primary')
        connection.calendar_name = calendar_info.get('summary', 'Google Calendar')
        connection.save()
    
    messages.success(request, 'Google Calendar connected successfully!')
    return redirect('calendar_integration:settings')


@login_required
def outlook_callback(request):
    """Handle Outlook Calendar OAuth callback"""
    code = request.GET.get('code')
    
    if not code:
        messages.error(request, 'Outlook Calendar authentication failed.')
        return redirect('calendar_integration:settings')
    
    # Exchange code for tokens
    service = OutlookCalendarService()
    tokens = service.get_access_token(code, request)
    
    if not tokens:
        messages.error(request, 'Failed to get Outlook Calendar access token.')
        return redirect('calendar_integration:settings')
    
    # Get calendar info
    calendar_info = service.get_calendar_info(tokens['access_token'])
    
    # Save connection
    connection, created = CalendarConnection.objects.get_or_create(
        user=request.user,
        calendar_type='outlook',
        defaults={
            'access_token': tokens['access_token'],
            'refresh_token': tokens.get('refresh_token', ''),
            'token_expires_at': timezone.now() + timezone.timedelta(seconds=tokens.get('expires_in', 3600)),
            'calendar_id': calendar_info.get('id', 'primary'),
            'calendar_name': calendar_info.get('name', 'Outlook Calendar'),
        }
    )
    
    if not created:
        connection.access_token = tokens['access_token']
        connection.refresh_token = tokens.get('refresh_token', connection.refresh_token)
        connection.token_expires_at = timezone.now() + timezone.timedelta(seconds=tokens.get('expires_in', 3600))
        connection.calendar_id = calendar_info.get('id', 'primary')
        connection.calendar_name = calendar_info.get('name', 'Outlook Calendar')
        connection.save()
    
    messages.success(request, 'Outlook Calendar connected successfully!')
    return redirect('calendar_integration:settings')


@login_required
def sync_interview(request, interview_id):
    """Sync interview with calendar"""
    from interviews.models import Interview
    
    interview = Interview.objects.get(id=interview_id)
    
    # Get user's active calendar connections
    connections = CalendarConnection.objects.filter(user=request.user, is_active=True)
    
    if not connections.exists():
        return JsonResponse({'error': 'No calendar connections found'}, status=400)
    
    # Sync with each connected calendar
    results = []
    for connection in connections:
        if connection.calendar_type == 'google':
            service = GoogleCalendarService()
        elif connection.calendar_type == 'outlook':
            service = OutlookCalendarService()
        else:
            continue
        
        try:
            # Create calendar event
            event_data = {
                'summary': f"Interview: {interview.student.name} - {interview.company.name}",
                'description': f"Interview with {interview.student.name} for {interview.company.name}",
                'start': {
                    'dateTime': interview.scheduled_at.isoformat(),
                    'timeZone': 'UTC',
                },
                'end': {
                    'dateTime': (interview.scheduled_at + timezone.timedelta(hours=1)).isoformat(),
                    'timeZone': 'UTC',
                },
                'attendees': [
                    {'email': interview.student.user.email},
                ]
            }
            
            external_event_id = service.create_event(connection, event_data)
            
            if external_event_id:
                # Save sync record
                sync_record, created = InterviewCalendarSync.objects.get_or_create(
                    interview=interview,
                    calendar_connection=connection,
                    defaults={'external_event_id': external_event_id, 'is_synced': True}
                )
                
                if not created:
                    sync_record.external_event_id = external_event_id
                    sync_record.is_synced = True
                    sync_record.save()
                
                results.append({
                    'calendar': connection.calendar_name,
                    'status': 'success',
                    'event_id': external_event_id
                })
                
                # Log success
                CalendarSyncLog.objects.create(
                    connection=connection,
                    sync_type='export',
                    status='success',
                    message=f"Interview synced successfully",
                    details={'interview_id': interview_id, 'event_id': external_event_id}
                )
            else:
                results.append({
                    'calendar': connection.calendar_name,
                    'status': 'error',
                    'message': 'Failed to create event'
                })
                
        except Exception as e:
            results.append({
                'calendar': connection.calendar_name,
                'status': 'error',
                'message': str(e)
            })
            
            # Log error
            CalendarSyncLog.objects.create(
                connection=connection,
                sync_type='export',
                status='error',
                message=f"Failed to sync interview: {str(e)}",
                details={'interview_id': interview_id, 'error': str(e)}
            )
    
    return JsonResponse({'results': results})


@login_required
def calendar_events(request):
    """Display calendar events"""
    connections = CalendarConnection.objects.filter(user=request.user, is_active=True)
    events = CalendarEvent.objects.filter(connection__in=connections).order_by('start_time')
    
    context = {
        'events': events,
        'connections': connections,
    }
    
    return render(request, 'calendar_integration/events.html', context)


@login_required
def sync_calendar(request, connection_id):
    """Sync calendar data"""
    connection = CalendarConnection.objects.get(id=connection_id, user=request.user)
    
    if connection.calendar_type == 'google':
        service = GoogleCalendarService()
    elif connection.calendar_type == 'outlook':
        service = OutlookCalendarService()
    else:
        return JsonResponse({'error': 'Unsupported calendar type'}, status=400)
    
    try:
        # Sync events
        events = service.get_events(connection)
        
        # Save events to database
        for event_data in events:
            CalendarEvent.objects.update_or_create(
                connection=connection,
                external_event_id=event_data['id'],
                defaults={
                    'title': event_data['title'],
                    'description': event_data.get('description', ''),
                    'start_time': event_data['start_time'],
                    'end_time': event_data['end_time'],
                    'location': event_data.get('location', ''),
                    'attendees': event_data.get('attendees', []),
                    'is_all_day': event_data.get('is_all_day', False),
                    'event_url': event_data.get('event_url', ''),
                }
            )
        
        # Update last synced
        connection.last_synced = timezone.now()
        connection.save()
        
        # Log success
        CalendarSyncLog.objects.create(
            connection=connection,
            sync_type='import',
            status='success',
            message=f"Synced {len(events)} events",
            details={'event_count': len(events)}
        )
        
        return JsonResponse({'success': True, 'message': f'Synced {len(events)} events'})
        
    except Exception as e:
        # Log error
        CalendarSyncLog.objects.create(
            connection=connection,
            sync_type='import',
            status='error',
            message=f"Sync failed: {str(e)}",
            details={'error': str(e)}
        )
        
        return JsonResponse({'error': str(e)}, status=500)






