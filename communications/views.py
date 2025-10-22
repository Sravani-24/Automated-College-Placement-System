from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.utils import timezone
from datetime import datetime, timedelta

from .models import Notification, Announcement, CommunicationPreference, EmailTemplate, MassEmailCampaign, EmailCampaignLog
from .services import CommunicationManager, NotificationService, EmailService, MassEmailService
from accounts.decorators import require_groups


@login_required
def notifications(request):
    """User's notification center"""
    notifications = Notification.objects.filter(recipient=request.user)
    
    # Filter by read status
    status_filter = request.GET.get('status', 'all')
    if status_filter == 'unread':
        notifications = notifications.filter(is_read=False)
    elif status_filter == 'read':
        notifications = notifications.filter(is_read=True)
    
    # Filter by type
    type_filter = request.GET.get('type', 'all')
    if type_filter != 'all':
        notifications = notifications.filter(notification_type=type_filter)
    
    # Pagination
    paginator = Paginator(notifications, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Mark notifications as read when viewed
    unread_notifications = notifications.filter(is_read=False)
    unread_notifications.update(is_read=True, read_at=timezone.now())
    
    context = {
        'notifications': page_obj,
        'status_filter': status_filter,
        'type_filter': type_filter,
        'unread_count': Notification.objects.filter(recipient=request.user, is_read=False).count(),
    }
    
    return render(request, 'communications/notifications.html', context)


@login_required
def mark_notification_read(request, notification_id):
    """Mark a specific notification as read"""
    notification = get_object_or_404(Notification, id=notification_id, recipient=request.user)
    notification.mark_as_read()
    
    if request.headers.get('Accept') == 'application/json':
        return JsonResponse({'success': True})
    
    return redirect('communications:notifications')


@login_required
def mark_all_read(request):
    """Mark all notifications as read"""
    Notification.objects.filter(recipient=request.user, is_read=False).update(
        is_read=True, 
        read_at=timezone.now()
    )
    
    if request.headers.get('Accept') == 'application/json':
        return JsonResponse({'success': True})
    
    messages.success(request, 'All notifications marked as read')
    return redirect('communications:notifications')


@login_required
def delete_notification(request, notification_id):
    """Delete a notification"""
    notification = get_object_or_404(Notification, id=notification_id, recipient=request.user)
    notification.delete()
    
    if request.headers.get('Accept') == 'application/json':
        return JsonResponse({'success': True})
    
    messages.success(request, 'Notification deleted')
    return redirect('communications:notifications')


@login_required
def communication_preferences(request):
    """User's communication preferences"""
    preferences, created = CommunicationPreference.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        preferences.email_notifications = request.POST.get('email_notifications') == 'on'
        preferences.sms_notifications = request.POST.get('sms_notifications') == 'on'
        preferences.whatsapp_notifications = request.POST.get('whatsapp_notifications') == 'on'
        preferences.in_app_notifications = request.POST.get('in_app_notifications') == 'on'
        preferences.job_alerts = request.POST.get('job_alerts') == 'on'
        preferences.application_updates = request.POST.get('application_updates') == 'on'
        preferences.interview_reminders = request.POST.get('interview_reminders') == 'on'
        preferences.offer_notifications = request.POST.get('offer_notifications') == 'on'
        preferences.general_announcements = request.POST.get('general_announcements') == 'on'
        preferences.phone_number = request.POST.get('phone_number', '')
        preferences.whatsapp_number = request.POST.get('whatsapp_number', '')
        preferences.save()
        
        messages.success(request, 'Communication preferences updated successfully')
        return redirect('communications:preferences')
    
    context = {
        'preferences': preferences,
    }
    
    return render(request, 'communications/preferences.html', context)


def announcements(request):
    """Public announcements page"""
    announcements = Announcement.objects.filter(is_active=True)
    
    # Filter by type
    type_filter = request.GET.get('type', 'all')
    if type_filter != 'all':
        announcements = announcements.filter(announcement_type=type_filter)
    
    # Filter by target audience
    if request.user.is_authenticated:
        if request.user.groups.filter(name='student').exists():
            announcements = announcements.filter(
                Q(target_audience='all') | 
                Q(target_audience='students') |
                Q(target_audience='specific_dept', target_department=request.user.student_profile.dept)
            )
        elif request.user.groups.filter(name='company').exists():
            announcements = announcements.filter(
                Q(target_audience='all') | Q(target_audience='companies')
            )
        elif request.user.groups.filter(name='placement_admin').exists():
            announcements = announcements.filter(
                Q(target_audience='all') | Q(target_audience='admins')
            )
    else:
        announcements = announcements.filter(target_audience='all')
    
    # Filter out expired announcements
    announcements = announcements.filter(
        Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())
    )
    
    # Pagination
    paginator = Paginator(announcements, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'announcements': page_obj,
        'type_filter': type_filter,
    }
    
    return render(request, 'communications/announcements.html', context)


@require_groups("placement_admin", "management")
def create_announcement(request):
    """Create new announcement"""
    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        announcement_type = request.POST.get('announcement_type')
        target_audience = request.POST.get('target_audience')
        target_department = request.POST.get('target_department', '')
        is_pinned = request.POST.get('is_pinned') == 'on'
        expires_at = request.POST.get('expires_at')
        
        announcement = Announcement.objects.create(
            title=title,
            content=content,
            announcement_type=announcement_type,
            target_audience=target_audience,
            target_department=target_department if target_audience == 'specific_dept' else None,
            is_pinned=is_pinned,
            created_by=request.user,
            expires_at=datetime.fromisoformat(expires_at) if expires_at else None
        )
        
        # Send announcement to target audience
        CommunicationManager.send_announcement(announcement)
        
        messages.success(request, 'Announcement created and sent successfully')
        return redirect('communications:announcements')
    
    context = {
        'announcement_types': Announcement.ANNOUNCEMENT_TYPES,
        'target_audiences': Announcement.TARGET_AUDIENCES,
    }
    
    return render(request, 'communications/create_announcement.html', context)


@require_groups("placement_admin", "management")
def manage_announcements(request):
    """Manage announcements (admin view)"""
    announcements = Announcement.objects.all()
    
    # Filter by status
    status_filter = request.GET.get('status', 'all')
    if status_filter == 'active':
        announcements = announcements.filter(is_active=True)
    elif status_filter == 'inactive':
        announcements = announcements.filter(is_active=False)
    elif status_filter == 'expired':
        announcements = announcements.filter(expires_at__lt=timezone.now())
    
    # Pagination
    paginator = Paginator(announcements, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'announcements': page_obj,
        'status_filter': status_filter,
    }
    
    return render(request, 'communications/manage_announcements.html', context)


@require_groups("placement_admin", "management")
def toggle_announcement(request, announcement_id):
    """Toggle announcement active status"""
    announcement = get_object_or_404(Announcement, id=announcement_id)
    announcement.is_active = not announcement.is_active
    announcement.save()
    
    messages.success(request, f'Announcement {"activated" if announcement.is_active else "deactivated"}')
    return redirect('communications:manage_announcements')


@require_groups("placement_admin", "management")
def delete_announcement(request, announcement_id):
    """Delete announcement"""
    announcement = get_object_or_404(Announcement, id=announcement_id)
    announcement.delete()
    
    messages.success(request, 'Announcement deleted')
    return redirect('communications:manage_announcements')


@login_required
def notification_count_api(request):
    """API endpoint for unread notification count"""
    count = Notification.objects.filter(recipient=request.user, is_read=False).count()
    return JsonResponse({'count': count})


@login_required
def recent_notifications_api(request):
    """API endpoint for recent notifications"""
    notifications = Notification.objects.filter(recipient=request.user)[:5]
    data = []
    for notification in notifications:
        data.append({
            'id': notification.id,
            'title': notification.title,
            'message': notification.message,
            'type': notification.notification_type,
            'priority': notification.priority,
            'is_read': notification.is_read,
            'created_at': notification.created_at.isoformat(),
            'action_url': notification.action_url,
        })
    
    return JsonResponse({'notifications': data})


# Mass Email Campaign Views

@require_groups("placement_admin", "management")
def mass_email_campaigns(request):
    """List all mass email campaigns"""
    campaigns = MassEmailCampaign.objects.all()
    
    # Filter by status
    status_filter = request.GET.get('status', 'all')
    if status_filter == 'sent':
        campaigns = campaigns.filter(is_sent=True)
    elif status_filter == 'pending':
        campaigns = campaigns.filter(is_sent=False)
    elif status_filter == 'scheduled':
        campaigns = campaigns.filter(is_scheduled=True, is_sent=False)
    
    # Pagination
    paginator = Paginator(campaigns, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'campaigns': page_obj,
        'status_filter': status_filter,
    }
    
    return render(request, 'communications/mass_email_campaigns.html', context)


@require_groups("placement_admin", "management")
def create_mass_email_campaign(request):
    """Create new mass email campaign"""
    if request.method == 'POST':
        name = request.POST.get('name')
        campaign_type = request.POST.get('campaign_type')
        subject = request.POST.get('subject')
        message = request.POST.get('message')
        html_message = request.POST.get('html_message', '')
        target_option = request.POST.get('target_option')
        
        # Get targeting parameters
        target_departments = request.POST.getlist('target_departments')
        min_cgpa = request.POST.get('min_cgpa')
        max_cgpa = request.POST.get('max_cgpa')
        target_status = request.POST.get('target_status')
        custom_recipients = request.POST.get('custom_recipients', '').split('\n')
        custom_recipients = [email.strip() for email in custom_recipients if email.strip()]
        
        # Create campaign
        campaign = MassEmailCampaign.objects.create(
            name=name,
            campaign_type=campaign_type,
            subject=subject,
            message=message,
            html_message=html_message,
            target_option=target_option,
            target_departments=target_departments,
            min_cgpa=float(min_cgpa) if min_cgpa else None,
            max_cgpa=float(max_cgpa) if max_cgpa else None,
            target_status=target_status,
            custom_recipients=custom_recipients,
            created_by=request.user
        )
        
        messages.success(request, 'Mass email campaign created successfully')
        return redirect('communications:preview_campaign', campaign_id=campaign.id)
    
    # Get available departments
    departments = MassEmailService.get_department_list()
    
    context = {
        'campaign_types': MassEmailCampaign.CAMPAIGN_TYPES,
        'target_options': MassEmailCampaign.TARGET_OPTIONS,
        'departments': departments,
        'status_choices': [('placed', 'Placed'), ('unplaced', 'Unplaced')],
    }
    
    return render(request, 'communications/create_mass_email_campaign.html', context)


@require_groups("placement_admin", "management")
def preview_campaign(request, campaign_id):
    """Preview campaign before sending"""
    campaign = get_object_or_404(MassEmailCampaign, id=campaign_id)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'send':
            success, message = MassEmailService.send_campaign(campaign)
            if success:
                messages.success(request, message)
            else:
                messages.error(request, message)
            return redirect('communications:campaign_detail', campaign_id=campaign.id)
        elif action == 'schedule':
            scheduled_at = request.POST.get('scheduled_at')
            campaign.is_scheduled = True
            campaign.scheduled_at = datetime.fromisoformat(scheduled_at)
            campaign.save()
            messages.success(request, 'Campaign scheduled successfully')
            return redirect('communications:mass_email_campaigns')
    
    # Get campaign preview data
    preview_data = MassEmailService.preview_campaign(campaign)
    
    context = {
        'campaign': campaign,
        'preview_data': preview_data,
    }
    
    return render(request, 'communications/preview_campaign.html', context)


@require_groups("placement_admin", "management")
def campaign_detail(request, campaign_id):
    """View campaign details and logs"""
    campaign = get_object_or_404(MassEmailCampaign, id=campaign_id)
    
    # Get email logs
    email_logs = campaign.email_logs.all()
    
    # Filter by status
    status_filter = request.GET.get('status', 'all')
    if status_filter != 'all':
        email_logs = email_logs.filter(status=status_filter)
    
    # Pagination
    paginator = Paginator(email_logs, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'campaign': campaign,
        'email_logs': page_obj,
        'status_filter': status_filter,
    }
    
    return render(request, 'communications/campaign_detail.html', context)


@require_groups("placement_admin", "management")
def delete_campaign(request, campaign_id):
    """Delete mass email campaign"""
    campaign = get_object_or_404(MassEmailCampaign, id=campaign_id)
    
    if campaign.is_sent:
        messages.error(request, 'Cannot delete a campaign that has already been sent')
    else:
        campaign.delete()
        messages.success(request, 'Campaign deleted successfully')
    
    return redirect('communications:mass_email_campaigns')
