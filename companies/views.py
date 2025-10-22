from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .models import Company
from accounts.decorators import require_groups
from applications.models import Application
from notifications.email import notify_new_job
from students.models import Student
from drives.models import PlacementDrive


@require_groups("placement_admin")
def list_jobs(request):
    jobs = Company.objects.all().order_by("-drive_date")
    return render(request, "companies/jobs.html", {"jobs": jobs})


@require_groups("placement_admin")
def create_job(request):
    if request.method == "POST":
        name = request.POST.get("name")
        job_role = request.POST.get("job_role")
        package = request.POST.get("package")
        eligibility = request.POST.get("eligibility")
        drive_date = request.POST.get("drive_date")
        description = request.POST.get("description", "")
        location = request.POST.get("location", "")
        selection_process = request.POST.get("selection_process", "")
        job = Company.objects.create(
            name=name,
            job_role=job_role,
            package=package,
            eligibility=eligibility,
            drive_date=drive_date,
            posted_by=request.user,
            description=description,
            location=location,
            selection_process=selection_process,
        )
        # Notify potentially eligible students using latest drive filter if available
        drive = PlacementDrive.objects.filter(company__iexact=name).order_by('-date').first()
        qs = Student.objects.all()
        if drive:
            qs = qs.filter(cgpa__gte=drive.min_cgpa)
            depts = drive.departments_list()
            if depts:
                qs = qs.filter(dept__in=depts)
        recipients = list(qs.values_list('email', flat=True))
        notify_new_job(recipients, name, job_role, drive_date)
        messages.success(request, "Job created and notifications sent")
        return redirect("companies:jobs")
    return render(request, "companies/create_job.html")


@require_groups("placement_admin")
def edit_job(request, pk: int):
    job = get_object_or_404(Company, pk=pk)
    
    # Check if company is completed
    if job.is_completed:
        messages.error(request, "Cannot edit completed companies.")
        return redirect("companies:jobs")
    
    if request.method == "POST":
        job.name = request.POST.get("name", job.name)
        job.job_role = request.POST.get("job_role", job.job_role)
        job.package = request.POST.get("package", job.package)
        job.eligibility = request.POST.get("eligibility", job.eligibility)
        job.drive_date = request.POST.get("drive_date", job.drive_date)
        job.description = request.POST.get("description", job.description)
        job.location = request.POST.get("location", job.location)
        job.selection_process = request.POST.get("selection_process", job.selection_process)
        job.save()
        messages.success(request, "Job updated")
        return redirect("companies:jobs")
    return render(request, "companies/edit_job.html", {"job": job})


@require_groups("company")
def company_dashboard(request):
    jobs_count = Company.objects.filter(posted_by=request.user).count()
    apps_count = Application.objects.filter(company__posted_by=request.user).count()
    return render(request, "companies/company_dashboard.html", {"jobs_count": jobs_count, "apps_count": apps_count})


@require_groups("company")
def my_jobs(request):
    jobs = Company.objects.filter(posted_by=request.user).order_by("-drive_date")
    return render(request, "companies/my_jobs.html", {"jobs": jobs})


@require_groups("company")
def create_my_job(request):
    if request.method == "POST":
        name = request.POST.get("name")
        job_role = request.POST.get("job_role")
        package = request.POST.get("package")
        eligibility = request.POST.get("eligibility")
        drive_date = request.POST.get("drive_date")
        description = request.POST.get("description", "")
        location = request.POST.get("location", "")
        selection_process = request.POST.get("selection_process", "")
        job = Company.objects.create(
            name=name,
            job_role=job_role,
            package=package,
            eligibility=eligibility,
            drive_date=drive_date,
            posted_by=request.user,
            description=description,
            location=location,
            selection_process=selection_process,
        )
        drive = PlacementDrive.objects.filter(company__iexact=name).order_by('-date').first()
        qs = Student.objects.all()
        if drive:
            qs = qs.filter(cgpa__gte=drive.min_cgpa)
            depts = drive.departments_list()
            if depts:
                qs = qs.filter(dept__in=depts)
        recipients = list(qs.values_list('email', flat=True))
        notify_new_job(recipients, name, job_role, drive_date)
        messages.success(request, "Job posted and notifications sent")
        return redirect("companies:my_jobs")
    return render(request, "companies/create_job.html")


@require_groups("company")
def edit_my_job(request, pk: int):
    job = get_object_or_404(Company, pk=pk)
    if job.posted_by_id != request.user.id:
        messages.error(request, "You can edit only your own jobs.")
        return redirect("companies:my_jobs")
    
    # Check if company is completed
    if job.is_completed:
        messages.error(request, "Cannot edit completed companies.")
        return redirect("companies:my_jobs")
    
    if request.method == "POST":
        job.name = request.POST.get("name", job.name)
        job.job_role = request.POST.get("job_role", job.job_role)
        job.package = request.POST.get("package", job.package)
        job.eligibility = request.POST.get("eligibility", job.eligibility)
        job.drive_date = request.POST.get("drive_date", job.drive_date)
        job.description = request.POST.get("description", job.description)
        job.location = request.POST.get("location", job.location)
        job.selection_process = request.POST.get("selection_process", job.selection_process)
        job.save()
        messages.success(request, "Job updated")
        return redirect("companies:my_jobs")
    return render(request, "companies/edit_job.html", {"job": job})
