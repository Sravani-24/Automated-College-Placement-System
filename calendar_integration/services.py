import requests
import json
from django.conf import settings
from django.utils import timezone
from datetime import datetime, timedelta


class BaseCalendarService:
    """Base class for calendar services"""
    
    def get_access_token(self, code, request):
        """Exchange authorization code for access token"""
        raise NotImplementedError
    
    def get_calendar_info(self, access_token):
        """Get calendar information"""
        raise NotImplementedError
    
    def get_events(self, connection):
        """Get events from calendar"""
        raise NotImplementedError
    
    def create_event(self, connection, event_data):
        """Create event in calendar"""
        raise NotImplementedError


class GoogleCalendarService(BaseCalendarService):
    """Google Calendar integration service"""
    
    def get_access_token(self, code, request):
        """Exchange code for Google Calendar access token"""
        client_id = getattr(settings, 'GOOGLE_CALENDAR_CLIENT_ID', '')
        client_secret = getattr(settings, 'GOOGLE_CALENDAR_CLIENT_SECRET', '')
        redirect_uri = request.build_absolute_uri('/calendar/google/callback/')
        
        token_url = 'https://oauth2.googleapis.com/token'
        
        data = {
            'client_id': client_id,
            'client_secret': client_secret,
            'code': code,
            'grant_type': 'authorization_code',
            'redirect_uri': redirect_uri,
        }
        
        response = requests.post(token_url, data=data)
        
        if response.status_code == 200:
            return response.json()
        
        return None
    
    def get_calendar_info(self, access_token):
        """Get Google Calendar information"""
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Accept': 'application/json',
        }
        
        # Get primary calendar info
        url = 'https://www.googleapis.com/calendar/v3/calendars/primary'
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            return {
                'id': data.get('id', 'primary'),
                'summary': data.get('summary', 'Google Calendar'),
                'description': data.get('description', ''),
            }
        
        return {'id': 'primary', 'summary': 'Google Calendar'}
    
    def get_events(self, connection):
        """Get events from Google Calendar"""
        headers = {
            'Authorization': f'Bearer {connection.access_token}',
            'Accept': 'application/json',
        }
        
        # Get events for the next 30 days
        now = timezone.now()
        time_min = now.isoformat()
        time_max = (now + timedelta(days=30)).isoformat()
        
        url = f'https://www.googleapis.com/calendar/v3/calendars/{connection.calendar_id}/events'
        params = {
            'timeMin': time_min,
            'timeMax': time_max,
            'singleEvents': True,
            'orderBy': 'startTime',
        }
        
        response = requests.get(url, headers=headers, params=params)
        
        if response.status_code == 200:
            data = response.json()
            events = []
            
            for event in data.get('items', []):
                start = event.get('start', {})
                end = event.get('end', {})
                
                # Parse start time
                if 'dateTime' in start:
                    start_time = datetime.fromisoformat(start['dateTime'].replace('Z', '+00:00'))
                else:
                    start_time = datetime.fromisoformat(start['date'] + 'T00:00:00+00:00')
                
                # Parse end time
                if 'dateTime' in end:
                    end_time = datetime.fromisoformat(end['dateTime'].replace('Z', '+00:00'))
                else:
                    end_time = datetime.fromisoformat(end['date'] + 'T23:59:59+00:00')
                
                events.append({
                    'id': event['id'],
                    'title': event.get('summary', 'No Title'),
                    'description': event.get('description', ''),
                    'start_time': start_time,
                    'end_time': end_time,
                    'location': event.get('location', ''),
                    'attendees': [attendee.get('email', '') for attendee in event.get('attendees', [])],
                    'is_all_day': 'date' in start,
                    'event_url': event.get('htmlLink', ''),
                })
            
            return events
        
        return []
    
    def create_event(self, connection, event_data):
        """Create event in Google Calendar"""
        headers = {
            'Authorization': f'Bearer {connection.access_token}',
            'Content-Type': 'application/json',
        }
        
        url = f'https://www.googleapis.com/calendar/v3/calendars/{connection.calendar_id}/events'
        
        # Format event data for Google Calendar API
        google_event = {
            'summary': event_data['summary'],
            'description': event_data['description'],
            'start': event_data['start'],
            'end': event_data['end'],
            'attendees': [{'email': email} for email in event_data['attendees']],
        }
        
        response = requests.post(url, headers=headers, json=google_event)
        
        if response.status_code == 200:
            return response.json().get('id')
        
        return None


class OutlookCalendarService(BaseCalendarService):
    """Microsoft Outlook Calendar integration service"""
    
    def get_access_token(self, code, request):
        """Exchange code for Outlook Calendar access token"""
        client_id = getattr(settings, 'OUTLOOK_CLIENT_ID', '')
        client_secret = getattr(settings, 'OUTLOOK_CLIENT_SECRET', '')
        redirect_uri = request.build_absolute_uri('/calendar/outlook/callback/')
        
        token_url = 'https://login.microsoftonline.com/common/oauth2/v2.0/token'
        
        data = {
            'client_id': client_id,
            'client_secret': client_secret,
            'code': code,
            'grant_type': 'authorization_code',
            'redirect_uri': redirect_uri,
            'scope': 'https://graph.microsoft.com/calendars.readwrite',
        }
        
        response = requests.post(token_url, data=data)
        
        if response.status_code == 200:
            return response.json()
        
        return None
    
    def get_calendar_info(self, access_token):
        """Get Outlook Calendar information"""
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Accept': 'application/json',
        }
        
        # Get default calendar info
        url = 'https://graph.microsoft.com/v1.0/me/calendars'
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            calendars = data.get('value', [])
            
            # Find default calendar
            for calendar in calendars:
                if calendar.get('isDefaultCalendar', False):
                    return {
                        'id': calendar['id'],
                        'name': calendar['name'],
                        'description': calendar.get('description', ''),
                    }
            
            # If no default calendar found, use the first one
            if calendars:
                return {
                    'id': calendars[0]['id'],
                    'name': calendars[0]['name'],
                    'description': calendars[0].get('description', ''),
                }
        
        return {'id': 'primary', 'name': 'Outlook Calendar'}
    
    def get_events(self, connection):
        """Get events from Outlook Calendar"""
        headers = {
            'Authorization': f'Bearer {connection.access_token}',
            'Accept': 'application/json',
        }
        
        # Get events for the next 30 days
        now = timezone.now()
        start_time = now.isoformat()
        end_time = (now + timedelta(days=30)).isoformat()
        
        url = f'https://graph.microsoft.com/v1.0/me/calendars/{connection.calendar_id}/events'
        params = {
            'startDateTime': start_time,
            'endDateTime': end_time,
            '$orderby': 'start/dateTime',
        }
        
        response = requests.get(url, headers=headers, params=params)
        
        if response.status_code == 200:
            data = response.json()
            events = []
            
            for event in data.get('value', []):
                start = event.get('start', {})
                end = event.get('end', {})
                
                # Parse start time
                start_time = datetime.fromisoformat(start['dateTime'].replace('Z', '+00:00'))
                
                # Parse end time
                end_time = datetime.fromisoformat(end['dateTime'].replace('Z', '+00:00'))
                
                events.append({
                    'id': event['id'],
                    'title': event.get('subject', 'No Title'),
                    'description': event.get('body', {}).get('content', ''),
                    'start_time': start_time,
                    'end_time': end_time,
                    'location': event.get('location', {}).get('displayName', ''),
                    'attendees': [attendee.get('emailAddress', {}).get('address', '') for attendee in event.get('attendees', [])],
                    'is_all_day': start.get('dateTime') is None,
                    'event_url': event.get('webLink', ''),
                })
            
            return events
        
        return []
    
    def create_event(self, connection, event_data):
        """Create event in Outlook Calendar"""
        headers = {
            'Authorization': f'Bearer {connection.access_token}',
            'Content-Type': 'application/json',
        }
        
        url = f'https://graph.microsoft.com/v1.0/me/calendars/{connection.calendar_id}/events'
        
        # Format event data for Outlook Graph API
        outlook_event = {
            'subject': event_data['summary'],
            'body': {
                'contentType': 'text',
                'content': event_data['description'],
            },
            'start': event_data['start'],
            'end': event_data['end'],
            'attendees': [{'emailAddress': {'address': email}} for email in event_data['attendees']],
        }
        
        response = requests.post(url, headers=headers, json=outlook_event)
        
        if response.status_code == 201:
            return response.json().get('id')
        
        return None






