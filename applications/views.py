from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Count, Q
from django.utils.dateparse import parse_datetime
from django.utils import timezone
from .models import Application
from accounts.decorators import require_groups
from companies.models import Company
from notifications.email import notify_application_status, notify_student_placed
from django.contrib.auth.models import Group


VALID_STATUSES = {"applied", "approved", "rejected", "interview_scheduled", "offer"}


@require_groups("placement_admin")
def list_applications(request):
    q = request.GET.get("q", "").strip()
    companies = Company.objects.annotate(app_count=Count("applications")).filter(app_count__gt=0)
    if q:
        companies = companies.filter(Q(name__icontains=q) | Q(job_role__icontains=q))
    companies = companies.order_by("name")
    return render(request, "applications/admin_companies.html", {"companies": companies, "q": q})


@require_groups("placement_admin")
def admin_company_applications(request, company_id: int):
    company = get_object_or_404(Company, id=company_id)
    apps = (
        Application.objects.select_related("student", "company")
        .filter(company=company)
        .order_by("-applied_at")
    )
    return render(request, "applications/admin_company_apps.html", {"company": company, "applications": apps})


@require_groups("placement_admin")
def approve_application(request, pk: int):
    app = get_object_or_404(Application, pk=pk)
    if app.status != "applied":
        messages.info(request, "Action already taken for this application.")
        return redirect("applications:company_apps", company_id=app.company_id)
    app.status = "approved"
    app.save()
    notify_application_status(app.student.email, app.company.name, app.company.job_role, "approved")
    # Notify placement admins when a student is placed/approved
    admin_emails = list(Group.objects.filter(name="placement_admin").values_list("user__email", flat=True))
    notify_student_placed(admin_emails, app.student.name, app.company.name, app.company.job_role)
    messages.success(request, "Application approved")
    return redirect("applications:company_apps", company_id=app.company_id)


@require_groups("placement_admin")
def reject_application(request, pk: int):
    app = get_object_or_404(Application, pk=pk)
    if app.status != "applied":
        messages.info(request, "Action already taken for this application.")
        return redirect("applications:company_apps", company_id=app.company_id)
    app.status = "rejected"
    app.save()
    notify_application_status(app.student.email, app.company.name, app.company.job_role, "rejected")
    messages.success(request, "Application rejected")
    return redirect("applications:company_apps", company_id=app.company_id)


@require_groups("placement_admin")
def schedule_interview(request, pk: int):
    app = get_object_or_404(Application, pk=pk)
    if app.status != "applied":
        messages.info(request, "Action already taken for this application.")
        return redirect("applications:company_apps", company_id=app.company_id)
    app.status = "interview_scheduled"
    app.save()
    notify_application_status(app.student.email, app.company.name, app.company.job_role, "interview_scheduled")
    messages.success(request, "Interview scheduled")
    return redirect("applications:company_apps", company_id=app.company_id)


@require_groups("company")
def my_job_applications(request):
    status = request.GET.get("status")
    qs = Application.objects.select_related("student", "company").filter(company__posted_by=request.user).order_by("-applied_at")
    if status in VALID_STATUSES:
        qs = qs.filter(status=status)
    return render(request, "applications/my_job_applications.html", {"applications": qs, "current_status": status or ""})


@require_groups("company")
def company_approve(request, pk: int):
    app = get_object_or_404(Application, pk=pk)
    if app.company.posted_by_id != request.user.id:
        messages.error(request, "You can act only on your own job applications.")
        return redirect("applications:my_job_applications")
    if app.status != "applied":
        messages.info(request, "Action already taken for this application.")
        return redirect("applications:my_job_applications")
    app.status = "approved"
    app.save()
    notify_application_status(app.student.email, app.company.name, app.company.job_role, "approved")
    admin_emails = list(Group.objects.filter(name="placement_admin").values_list("user__email", flat=True))
    notify_student_placed(admin_emails, app.student.name, app.company.name, app.company.job_role)
    messages.success(request, "Application approved")
    return redirect("applications:my_job_applications")


@require_groups("company")
def company_reject(request, pk: int):
    app = get_object_or_404(Application, pk=pk)
    if app.company.posted_by_id != request.user.id:
        messages.error(request, "You can act only on your own job applications.")
        return redirect("applications:my_job_applications")
    if app.status != "applied":
        messages.info(request, "Action already taken for this application.")
        return redirect("applications:my_job_applications")
    app.status = "rejected"
    app.save()
    notify_application_status(app.student.email, app.company.name, app.company.job_role, "rejected")
    messages.success(request, "Application rejected")
    return redirect("applications:my_job_applications")


@require_groups("company")
def company_schedule(request, pk: int):
    app = get_object_or_404(Application, pk=pk)
    if app.company.posted_by_id != request.user.id:
        messages.error(request, "You can act only on your own job applications.")
        return redirect("applications:my_job_applications")

    if request.method == "POST":
        dt_str = request.POST.get("interview_datetime")
        try:
            dt = parse_datetime(dt_str) or timezone.make_aware(timezone.datetime.fromisoformat(dt_str))
        except Exception:  # noqa: BLE001
            dt = None
        if not dt:
            messages.error(request, "Please provide a valid date and time.")
            return render(request, "applications/schedule_form.html", {"application": app})
        app.status = "interview_scheduled"
        app.interview_datetime = dt
        app.save()
        notify_application_status(app.student.email, app.company.name, app.company.job_role, "interview_scheduled", interview_dt=dt)
        messages.success(request, "Interview scheduled")
        return redirect("applications:my_job_applications")

    return render(request, "applications/schedule_form.html", {"application": app})
