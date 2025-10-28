from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.mail import send_mail
from django.conf import settings

from .models import Application


def _send_application_email(application: Application, subject: str, message: str) -> None:
	# Skip if no email
	student_email = (application.student.email or "").strip()
	if not student_email:
		return
	try:
		send_mail(
			subject=subject,
			message=message,
			from_email=getattr(settings, "DEFAULT_FROM_EMAIL", None),
			recipient_list=[student_email],
			fail_silently=True,
		)
	except Exception:
		# Intentionally silent to avoid breaking transaction flows
		pass


@receiver(post_save, sender=Application)
def application_post_save(sender, instance: Application, created: bool, **kwargs):
	student_name = instance.student.name
	company_name = instance.company.name
	status = instance.status.replace("_", " ").title()

	if created:
		subject = f"Application Submitted - {company_name}"
		message = (
			f"Hello {student_name},\n\n"
			f"Your application to {company_name} has been received. Status: Applied.\n"
			f"We will keep you updated.\n\n"
			f"Thanks,\nPlacement Team"
		)
		_send_application_email(instance, subject, message)
		return

	# On updates, notify when key status changes
	subject = f"Application Update - {company_name}: {status}"
	message = (
		f"Hello {student_name},\n\n"
		f"Your application to {company_name} is now '{status}'.\n"
		f"If an interview is scheduled, details will follow.\n\n"
		f"Thanks,\nPlacement Team"
	)
	_send_application_email(instance, subject, message)
