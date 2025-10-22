from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils import timezone
from accounts.decorators import require_groups
from .models import PlacementDrive, OfferLetter
from students.models import Student
import csv


@require_groups("placement_admin")
def list_drives(request):
    drives = PlacementDrive.objects.all().order_by("-date", "-time")
    return render(request, "drives/list.html", {"drives": drives})


@require_groups("placement_admin")
def create_drive(request):
    if request.method == "POST":
        PlacementDrive.objects.create(
            title=request.POST.get("title"),
            company=request.POST.get("company"),
            date=request.POST.get("date"),
            time=request.POST.get("time"),
            mode=request.POST.get("mode"),
            venue_or_link=request.POST.get("venue_or_link"),
            min_cgpa=request.POST.get("min_cgpa") or 0,
            eligible_departments=request.POST.get("eligible_departments", ""),
            skills=request.POST.get("skills", ""),
            created_by=request.user,
        )
        messages.success(request, "Drive created")
        return redirect("drives:list")
    return render(request, "drives/create.html")


@require_groups("placement_admin")
def export_resumes(request):
    # Export a CSV with student name, roll, email, dept, cgpa, resume url
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="resumes.csv"'
    writer = csv.writer(response)
    writer.writerow(["Name", "Roll No", "Email", "Dept", "CGPA", "Resume URL"])
    for s in Student.objects.all().order_by("dept", "roll_no"):
        url = s.resume.url if s.resume else ""
        writer.writerow([s.name, s.roll_no, s.email, s.dept, s.cgpa, url])
    return response


@require_groups("placement_admin")
def list_offers(request):
    offers = OfferLetter.objects.all().order_by("-uploaded_at")
    return render(request, "drives/offers.html", {"offers": offers})


@require_groups("placement_admin")
def upload_offer(request):
    if request.method == "POST":
        OfferLetter.objects.create(
            student_name=request.POST.get("student_name"),
            student_roll=request.POST.get("student_roll"),
            company=request.POST.get("company"),
            package=request.POST.get("package"),
            file=request.FILES.get("file"),
            uploaded_by=request.user,
        )
        messages.success(request, "Offer uploaded")
        return redirect("drives:offers")
    return render(request, "drives/upload_offer.html")









