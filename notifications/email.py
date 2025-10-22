from django.core.mail import send_mail
from django.conf import settings


def _send(recipients, subject, message):
    if not recipients:
        return
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, recipients, fail_silently=True)


def notify_new_job(recipients, company_name, role, drive_date, **kwargs):
    student_name = kwargs.get("student_name", "")
    package_lpa = kwargs.get("package_lpa", "")
    location_or_mode = kwargs.get("location_or_mode", "")
    eligibility_short = kwargs.get("eligibility_short", "")
    selection_process_short = kwargs.get("selection_process_short", "")
    portal_url = kwargs.get("portal_url", "")
    college_name = kwargs.get("college_name", "")

    subject = f"New Placement Opportunity: {company_name} — {role}"
    body_lines = [
        f"Hello {student_name}," if student_name else "Hello,",
        "",
        "A new placement drive has been scheduled.",
        "",
        f"Company: {company_name}",
        f"Role: {role}",
        (f"Package: {package_lpa} LPA" if package_lpa else None),
        f"Drive Date: {drive_date}",
        (f"Location/Mode: {location_or_mode}" if location_or_mode else None),
        (f"Eligibility: {eligibility_short}" if eligibility_short else None),
        (f"Selection Process: {selection_process_short}" if selection_process_short else None),
        "",
        (f"Action: Review details and apply from your portal:\n{portal_url}" if portal_url else None),
        "",
        "If you have any questions, please reply to this email.",
        "",
        "Regards,",
        "College Placement Cell",
        college_name or "",
    ]
    message = "\n".join([l for l in body_lines if l is not None])
    _send(recipients, subject, message)


def notify_application_submitted(student_email, company_name, role, **kwargs):
    student_name = kwargs.get("student_name", "")
    submitted_at = kwargs.get("submitted_at", "")
    my_applications_url = kwargs.get("my_applications_url", "")

    subject = f"Application Received: {company_name} — {role}"
    body_lines = [
        f"Hello {student_name}," if student_name else "Hello,",
        "",
        "We’ve received your application for the following role:",
        "",
        f"Company: {company_name}",
        f"Role: {role}",
        (f"Submitted On: {submitted_at}" if submitted_at else None),
        "",
        "Next Steps:",
        "- If shortlisted, you’ll receive an interview schedule.",
        (f"- You can track your status in “My Applications”:\n{my_applications_url}" if my_applications_url else None),
        "",
        "Best of luck!",
        "",
        "Regards,",
        "College Placement Cell",
    ]
    message = "\n".join([l for l in body_lines if l is not None])
    _send([student_email], subject, message)


def notify_application_status(student_email, company_name, role, status, interview_dt=None, **kwargs):
    student_name = kwargs.get("student_name", "")
    my_applications_url = kwargs.get("my_applications_url", "")
    pretty = {
        "approved": "Shortlisted",
        "rejected": "Rejected",
        "interview_scheduled": "Interview Scheduled",
        "offer": "Offer Released",
    }.get(status, status.capitalize())

    subject = f"Application Update: {pretty} for {company_name} — {role}"
    body_lines = [
        f"Hello {student_name}," if student_name else "Hello,",
        "",
        f"Your application status is now: {pretty}.",
        (f"Interview Date & Time: {interview_dt}" if interview_dt else None),
        (f"You can review details in “My Applications”:\n{my_applications_url}" if my_applications_url else None),
        "",
        "Regards,",
        "College Placement Cell",
    ]
    message = "\n".join([l for l in body_lines if l is not None])
    _send([student_email], subject, message)


def notify_student_placed(placement_officer_emails, student_name, company_name, role, **kwargs):
    roll_no = kwargs.get("roll_no", "")
    dept = kwargs.get("dept", "")
    package_lpa = kwargs.get("package_lpa", "")
    approved_at = kwargs.get("approved_at", "")
    admin_company_apps_url = kwargs.get("admin_company_apps_url", "")
    college_name = kwargs.get("college_name", "")

    subject = f"Student Placed: {student_name} — {company_name} ({role})"
    body_lines = [
        "Dear Placement Team,",
        "",
        "A student’s application has been approved:",
        "",
        f"Student: {student_name} ({roll_no})" if roll_no else f"Student: {student_name}",
        (f"Department: {dept}" if dept else None),
        f"Company: {company_name}",
        f"Role: {role}",
        (f"Package: {package_lpa} LPA" if package_lpa else None),
        (f"Approved On: {approved_at}" if approved_at else None),
        "",
        (f"View details:\n{admin_company_apps_url}" if admin_company_apps_url else None),
        "",
        "Regards,",
        "Placement System Notifications",
        college_name or "",
    ]
    message = "\n".join([l for l in body_lines if l is not None])
    _send(placement_officer_emails, subject, message)

