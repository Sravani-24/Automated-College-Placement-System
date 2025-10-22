import requests
import json
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils import timezone
from django.contrib.auth.models import User
from .models import Notification, SMSLog, WhatsAppLog, EmailTemplate, CommunicationPreference, MassEmailCampaign, EmailCampaignLog


class NotificationService:
    """Centralized notification service"""
    
    @staticmethod
    def create_notification(recipient, title, message, notification_type='general', 
                          priority='medium', action_url=None, related_object_id=None, 
                          related_object_type=None):
        """Create a new notification"""
        notification = Notification.objects.create(
            recipient=recipient,
            title=title,
            message=message,
            notification_type=notification_type,
            priority=priority,
            action_url=action_url,
            related_object_id=related_object_id,
            related_object_type=related_object_type
        )
        
        # Send real-time notification if user is online
        NotificationService.send_realtime_notification(notification)
        
        return notification
    
    @staticmethod
    def send_realtime_notification(notification):
        """Send real-time notification via WebSocket (placeholder)"""
        # This would integrate with WebSocket or Server-Sent Events
        # For now, we'll just log it
        print(f"Real-time notification sent: {notification.title}")
    
    @staticmethod
    def send_bulk_notifications(recipients, title, message, notification_type='general'):
        """Send notifications to multiple recipients"""
        notifications = []
        for recipient in recipients:
            notification = NotificationService.create_notification(
                recipient=recipient,
                title=title,
                message=message,
                notification_type=notification_type
            )
            notifications.append(notification)
        return notifications


class EmailService:
    """Enhanced email service with templates"""
    
    @staticmethod
    def send_templated_email(template_type, recipients, context=None):
        """Send email using predefined templates"""
        try:
            template = EmailTemplate.objects.get(
                template_type=template_type,
                is_active=True
            )
            
            if context is None:
                context = {}
            
            # Render email content
            subject = template.subject.format(**context)
            html_content = template.body_html.format(**context)
            text_content = template.body_text.format(**context)
            
            # Send email
            send_mail(
                subject=subject,
                message=text_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=recipients,
                html_message=html_content,
                fail_silently=False
            )
            
            return True
        except EmailTemplate.DoesNotExist:
            print(f"Email template not found: {template_type}")
            return False
        except Exception as e:
            print(f"Error sending email: {str(e)}")
            return False
    
    @staticmethod
    def send_custom_email(recipients, subject, message, html_message=None):
        """Send custom email"""
        try:
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=recipients,
                html_message=html_message,
                fail_silently=False
            )
            return True
        except Exception as e:
            print(f"Error sending custom email: {str(e)}")
            return False


class SMSService:
    """SMS service integration"""
    
    @staticmethod
    def send_sms(phone_number, message):
        """Send SMS using external service"""
        try:
            # Create SMS log entry
            sms_log = SMSLog.objects.create(
                recipient_phone=phone_number,
                message=message,
                status='pending'
            )
            
            # Here you would integrate with SMS service provider like Twilio, AWS SNS, etc.
            # For now, we'll simulate the SMS sending
            success = SMSService._simulate_sms_sending(phone_number, message)
            
            if success:
                sms_log.status = 'sent'
                sms_log.sent_at = timezone.now()
                sms_log.save()
            else:
                sms_log.status = 'failed'
                sms_log.error_message = 'SMS service unavailable'
                sms_log.save()
            
            return success
        except Exception as e:
            print(f"Error sending SMS: {str(e)}")
            return False
    
    @staticmethod
    def _simulate_sms_sending(phone_number, message):
        """Simulate SMS sending (replace with actual SMS service)"""
        # This is a placeholder - replace with actual SMS service integration
        print(f"SMS sent to {phone_number}: {message}")
        return True
    
    @staticmethod
    def send_bulk_sms(phone_numbers, message):
        """Send SMS to multiple recipients"""
        results = []
        for phone_number in phone_numbers:
            result = SMSService.send_sms(phone_number, message)
            results.append({'phone': phone_number, 'success': result})
        return results


class WhatsAppService:
    """WhatsApp service integration"""
    
    @staticmethod
    def send_whatsapp_message(phone_number, message):
        """Send WhatsApp message using external service"""
        try:
            # Create WhatsApp log entry
            whatsapp_log = WhatsAppLog.objects.create(
                recipient_phone=phone_number,
                message=message,
                status='pending'
            )
            
            # Here you would integrate with WhatsApp Business API
            # For now, we'll simulate the WhatsApp sending
            success = WhatsAppService._simulate_whatsapp_sending(phone_number, message)
            
            if success:
                whatsapp_log.status = 'sent'
                whatsapp_log.sent_at = timezone.now()
                whatsapp_log.save()
            else:
                whatsapp_log.status = 'failed'
                whatsapp_log.error_message = 'WhatsApp service unavailable'
                whatsapp_log.save()
            
            return success
        except Exception as e:
            print(f"Error sending WhatsApp message: {str(e)}")
            return False
    
    @staticmethod
    def _simulate_whatsapp_sending(phone_number, message):
        """Simulate WhatsApp sending (replace with actual WhatsApp API)"""
        # This is a placeholder - replace with actual WhatsApp Business API integration
        print(f"WhatsApp sent to {phone_number}: {message}")
        return True
    
    @staticmethod
    def send_bulk_whatsapp(phone_numbers, message):
        """Send WhatsApp messages to multiple recipients"""
        results = []
        for phone_number in phone_numbers:
            result = WhatsAppService.send_whatsapp_message(phone_number, message)
            results.append({'phone': phone_number, 'success': result})
        return results


class CommunicationManager:
    """Centralized communication manager"""
    
    @staticmethod
    def notify_job_posted(job, eligible_students):
        """Notify students about new job posting"""
        title = f"New Job Opportunity: {job.name} - {job.job_role}"
        message = f"A new job has been posted by {job.name} for the role of {job.job_role}. Package: ₹{job.package}L"
        
        # Get students who want job alerts
        students_with_alerts = User.objects.filter(
            student_profile__isnull=False,
            comm_preferences__job_alerts=True
        )
        
        # Filter eligible students
        eligible_users = students_with_alerts.filter(
            id__in=[s.user.id for s in eligible_students]
        )
        
        # Send notifications
        NotificationService.send_bulk_notifications(
            recipients=eligible_users,
            title=title,
            message=message,
            notification_type='job_posted'
        )
        
        # Send emails
        email_context = {
            'company_name': job.name,
            'job_role': job.job_role,
            'package': job.package,
            'drive_date': job.drive_date,
            'job_url': f"/companies/jobs/{job.id}/"
        }
        
        EmailService.send_templated_email(
            template_type='job_posted',
            recipients=[user.email for user in eligible_users],
            context=email_context
        )
    
    @staticmethod
    def notify_application_status(application, new_status):
        """Notify student about application status change"""
        student = application.student.user
        company = application.company
        
        status_messages = {
            'approved': f"Congratulations! Your application for {company.name} has been approved.",
            'rejected': f"Your application for {company.name} has been rejected.",
            'interview_scheduled': f"Interview scheduled for {company.name}. Check details in your dashboard.",
            'offer': f"Congratulations! You have received an offer from {company.name}!"
        }
        
        title = f"Application Update: {company.name}"
        message = status_messages.get(new_status, f"Your application status has been updated to {new_status}")
        
        # Create notification
        NotificationService.create_notification(
            recipient=student,
            title=title,
            message=message,
            notification_type='application_status',
            action_url=f"/students/applications/"
        )
        
        # Send email if user prefers email notifications
        if hasattr(student, 'comm_preferences') and student.comm_preferences.email_notifications:
            email_context = {
                'student_name': application.student.name,
                'company_name': company.name,
                'job_role': company.job_role,
                'status': new_status,
                'message': message
            }
            
            EmailService.send_templated_email(
                template_type='application_status',
                recipients=[student.email],
                context=email_context
            )
    
    @staticmethod
    def send_announcement(announcement):
        """Send announcement to target audience"""
        # Determine target users based on announcement settings
        if announcement.target_audience == 'all':
            target_users = User.objects.all()
        elif announcement.target_audience == 'students':
            target_users = User.objects.filter(groups__name='student')
        elif announcement.target_audience == 'companies':
            target_users = User.objects.filter(groups__name='company')
        elif announcement.target_audience == 'admins':
            target_users = User.objects.filter(groups__name='placement_admin')
        elif announcement.target_audience == 'specific_dept':
            target_users = User.objects.filter(
                student_profile__dept=announcement.target_department
            )
        else:
            target_users = User.objects.none()
        
        # Send notifications
        NotificationService.send_bulk_notifications(
            recipients=target_users,
            title=announcement.title,
            message=announcement.content,
            notification_type='announcement'
        )
        
        # Send emails to users who prefer email notifications
        email_users = target_users.filter(comm_preferences__email_notifications=True)
        EmailService.send_custom_email(
            recipients=[user.email for user in email_users],
            subject=announcement.title,
            message=announcement.content
        )


class MassEmailService:
    """Service for handling mass email campaigns"""
    
    @staticmethod
    def get_recipients_for_campaign(campaign):
        """Get recipient list based on campaign targeting options"""
        from students.models import Student
        from companies.models import Company
        
        recipients = []
        
        if campaign.target_option == 'all_students':
            students = Student.objects.all()
            recipients = [{'email': student.email, 'name': student.name} for student in students]
            
        elif campaign.target_option == 'all_companies':
            companies = Company.objects.all()
            recipients = [{'email': company.email, 'name': company.name} for company in companies]
            
        elif campaign.target_option == 'all_users':
            users = User.objects.all()
            recipients = [{'email': user.email, 'name': user.get_full_name() or user.username} for user in users]
            
        elif campaign.target_option == 'department_wise':
            students = Student.objects.filter(dept__in=campaign.target_departments)
            recipients = [{'email': student.email, 'name': student.name} for student in students]
            
        elif campaign.target_option == 'cgpa_based':
            queryset = Student.objects.all()
            if campaign.min_cgpa:
                queryset = queryset.filter(cgpa__gte=campaign.min_cgpa)
            if campaign.max_cgpa:
                queryset = queryset.filter(cgpa__lte=campaign.max_cgpa)
            recipients = [{'email': student.email, 'name': student.name} for student in queryset]
            
        elif campaign.target_option == 'status_based':
            students = Student.objects.filter(status=campaign.target_status)
            recipients = [{'email': student.email, 'name': student.name} for student in students]
            
        elif campaign.target_option == 'custom_list':
            recipients = [{'email': email, 'name': ''} for email in campaign.custom_recipients]
        
        return recipients
    
    @staticmethod
    def send_campaign(campaign):
        """Send mass email campaign"""
        try:
            recipients = MassEmailService.get_recipients_for_campaign(campaign)
            campaign.total_recipients = len(recipients)
            campaign.save()
            
            emails_sent = 0
            emails_failed = 0
            
            for recipient in recipients:
                # Create email log entry
                email_log = EmailCampaignLog.objects.create(
                    campaign=campaign,
                    recipient_email=recipient['email'],
                    recipient_name=recipient['name'],
                    status='pending'
                )
                
                try:
                    # Send email
                    success = EmailService.send_custom_email(
                        recipients=[recipient['email']],
                        subject=campaign.subject,
                        message=campaign.message,
                        html_message=campaign.html_message
                    )
                    
                    if success:
                        email_log.status = 'sent'
                        email_log.sent_at = timezone.now()
                        emails_sent += 1
                    else:
                        email_log.status = 'failed'
                        email_log.error_message = 'Email sending failed'
                        emails_failed += 1
                        
                except Exception as e:
                    email_log.status = 'failed'
                    email_log.error_message = str(e)
                    emails_failed += 1
                
                email_log.save()
            
            # Update campaign statistics
            campaign.emails_sent = emails_sent
            campaign.emails_failed = emails_failed
            campaign.is_sent = True
            campaign.sent_at = timezone.now()
            campaign.save()
            
            return True, f"Campaign sent successfully. {emails_sent} emails sent, {emails_failed} failed."
            
        except Exception as e:
            return False, f"Campaign failed: {str(e)}"
    
    @staticmethod
    def get_department_list():
        """Get list of all departments from students"""
        from students.models import Student
        departments = Student.objects.values_list('dept', flat=True).distinct().order_by('dept')
        return list(departments)
    
    @staticmethod
    def preview_campaign(campaign):
        """Preview campaign with recipient count and sample recipients"""
        recipients = MassEmailService.get_recipients_for_campaign(campaign)
        sample_recipients = recipients[:5]  # Show first 5 recipients as sample
        
        return {
            'total_recipients': len(recipients),
            'sample_recipients': sample_recipients,
            'campaign': campaign
        }
