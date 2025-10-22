from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.files.storage import default_storage
from django.http import JsonResponse
from accounts.decorators import require_groups
from .models import Student
from companies.models import Company
from applications.models import Application
from drives.models import PlacementDrive
from notifications.email import notify_application_submitted
from resume_builder.models import StudentResume, ResumeTemplate, Education, WorkExperience, Project, Skill, Certification, Achievement


@require_groups("student")
def create_profile(request):
    if Student.objects.filter(user=request.user).exists():
        return redirect("students:profile")
    if request.method == "POST":
        name = request.POST.get("name")
        roll_no = request.POST.get("roll_no")
        email = request.POST.get("email") or request.user.email
        dept = request.POST.get("dept")
        cgpa = request.POST.get("cgpa")
        if not all([name, roll_no, email, dept, cgpa]):
            messages.error(request, "All fields are required")
            return render(request, "students/create_profile.html")
        Student.objects.create(
            user=request.user,
            name=name,
            roll_no=roll_no,
            email=email,
            dept=dept,
            cgpa=cgpa,
        )
        messages.success(request, "Profile created")
        return redirect("students:dashboard")
    return render(request, "students/create_profile.html")


@require_groups("student")
def dashboard(request):
    try:
        student = Student.objects.get(user=request.user)
    except Student.DoesNotExist:
        messages.info(request, "Please create your student profile first.")
        return redirect("students:create_profile")
    companies = Company.objects.all().order_by("drive_date")
    applied_company_ids = list(
        Application.objects.filter(student=student).values_list("company_id", flat=True)
    )
    return render(
        request,
        "students/dashboard.html",
        {"student": student, "companies": companies, "applied_company_ids": applied_company_ids},
    )


@require_groups("student")
def job_detail(request, company_id: int):
    try:
        student = Student.objects.get(user=request.user)
    except Student.DoesNotExist:
        messages.info(request, "Please create your student profile first.")
        return redirect("students:create_profile")
    company = get_object_or_404(Company, id=company_id)
    already_applied = Application.objects.filter(student=student, company=company).exists()
    return render(request, "students/job_detail.html", {"company": company, "already_applied": already_applied})


@require_groups("student")
def profile(request):
    try:
        student = Student.objects.get(user=request.user)
    except Student.DoesNotExist:
        messages.info(request, "Please create your student profile first.")
        return redirect("students:create_profile")
    if request.method == "POST":
        student.name = request.POST.get("name", student.name)
        student.dept = request.POST.get("dept", student.dept)
        student.cgpa = request.POST.get("cgpa", student.cgpa)
        student.save()
        messages.success(request, "Profile updated")
        return redirect("students:profile")
    return render(request, "students/profile.html", {"student": student})


@require_groups("student")
def upload_resume(request):
    try:
        student = Student.objects.get(user=request.user)
    except Student.DoesNotExist:
        messages.info(request, "Please create your student profile first.")
        return redirect("students:create_profile")
    if request.method == "POST" and request.FILES.get("resume"):
        student.resume = request.FILES["resume"]
        student.save()
        messages.success(request, "Resume uploaded")
        return redirect("students:profile")
    return render(request, "students/upload_resume.html", {"student": student})


@require_groups("student")
def apply_job(request, company_id: int):
    try:
        student = Student.objects.get(user=request.user)
    except Student.DoesNotExist:
        messages.info(request, "Please create your student profile first.")
        return redirect("students:create_profile")
    company = get_object_or_404(Company, id=company_id)

    # Basic eligibility check using associated drives with same company name (simplified)
    drive = PlacementDrive.objects.filter(company__iexact=company.name).order_by('-date').first()
    if drive:
        if float(student.cgpa) < float(drive.min_cgpa):
            messages.error(request, f"Not eligible: requires CGPA >= {drive.min_cgpa}")
            return redirect("students:dashboard")
        depts = drive.departments_list()
        if depts and student.dept not in depts:
            messages.error(request, "Not eligible: department not allowed")
            return redirect("students:dashboard")

    if request.method == "POST":
        required = [
            ("applicant_name", request.POST.get("applicant_name")),
            ("applicant_email", request.POST.get("applicant_email")),
            ("phone_number", request.POST.get("phone_number")),
            ("branch", request.POST.get("branch")),
            ("graduation_year", request.POST.get("graduation_year")),
            ("gender", request.POST.get("gender")),
            ("skills", request.POST.get("skills")),
        ]
        missing = [k for k, v in required if not v]
        if missing or not request.FILES.get("resume_file"):
            messages.error(request, "Please fill all mandatory fields and upload resume.")
            return render(request, "students/apply_form.html", {"company": company})

        cover_letter = request.POST.get("cover_letter", "")
        app, created = Application.objects.get_or_create(student=student, company=company)
        app.applicant_name = request.POST.get("applicant_name")
        app.applicant_email = request.POST.get("applicant_email")
        app.phone_number = request.POST.get("phone_number")
        app.branch = request.POST.get("branch")
        app.graduation_year = int(request.POST.get("graduation_year")) if request.POST.get("graduation_year") else None
        app.gender = request.POST.get("gender")
        app.skills = request.POST.get("skills")
        if request.FILES.get("resume_file"):
            app.resume_file = request.FILES["resume_file"]
        app.cover_letter = cover_letter or app.cover_letter
        app.save()
        recipient = app.applicant_email or student.email
        notify_application_submitted(recipient, company.name, company.job_role, student_name=app.applicant_name)
        messages.success(request, f"Application submitted to {company.name}")
        return redirect("students:applications")

    return render(request, "students/apply_form.html", {"company": company})


@require_groups("student")
def applications_status(request):
    try:
        student = Student.objects.get(user=request.user)
    except Student.DoesNotExist:
        messages.info(request, "Please create your student profile first.")
        return redirect("students:create_profile")
    status = request.GET.get("status")
    apps = Application.objects.filter(student=student).select_related("company").order_by("-applied_at")
    if status in {"applied", "approved", "rejected", "interview_scheduled", "offer"}:
        apps = apps.filter(status=status)
    return render(request, "students/applications.html", {"applications": apps, "current_status": status or ""})


@require_groups("placement_admin")
def manage_students(request):
    query = request.GET.get("q")
    students = Student.objects.all().order_by("roll_no")
    if query:
        students = students.filter(roll_no__icontains=query) | students.filter(name__icontains=query) | students.filter(email__icontains=query)
    return render(request, "students/manage_list.html", {"students": students, "q": query or ""})


@require_groups("placement_admin")
def edit_student(request, student_id: int):
    student = get_object_or_404(Student, id=student_id)
    if request.method == "POST":
        student.name = request.POST.get("name", student.name)
        student.roll_no = request.POST.get("roll_no", student.roll_no)
        student.email = request.POST.get("email", student.email)
        student.dept = request.POST.get("dept", student.dept)
        student.cgpa = request.POST.get("cgpa", student.cgpa)
        status_val = request.POST.get("status", student.status)
        if status_val in dict(Student.STATUS_CHOICES):
            student.status = status_val
        student.save()
        messages.success(request, "Student updated")
        return redirect("students:manage")
    return render(request, "students/manage_edit.html", {"student": student})


# Resume Builder Views
@require_groups("student")
def resume_builder(request):
    """Resume builder dashboard"""
    try:
        student = Student.objects.get(user=request.user)
    except Student.DoesNotExist:
        messages.info(request, "Please create your student profile first.")
        return redirect("students:create_profile")
    
    # Get or create student resume
    resume, created = StudentResume.objects.get_or_create(
        student=request.user,
        defaults={
            'full_name': student.name,
            'email': student.email or request.user.email,
        }
    )
    
    # If no template is selected, assign the first available template
    if not resume.template:
        first_template = ResumeTemplate.objects.filter(is_active=True).first()
        if first_template:
            resume.template = first_template
            resume.save()
    
    # Get available templates
    templates = ResumeTemplate.objects.filter(is_active=True)
    
    context = {
        'student': student,
        'resume': resume,
        'templates': templates,
    }
    return render(request, "students/resume_builder.html", context)


@require_groups("student")
def resume_edit(request):
    """Edit resume details"""
    try:
        student = Student.objects.get(user=request.user)
    except Student.DoesNotExist:
        messages.info(request, "Please create your student profile first.")
        return redirect("students:create_profile")
    
    resume, created = StudentResume.objects.get_or_create(
        student=request.user,
        defaults={
            'full_name': student.name,
            'email': student.email or request.user.email,
        }
    )
    
    if request.method == "POST":
        # Update basic information
        resume.full_name = request.POST.get("full_name", resume.full_name)
        resume.email = request.POST.get("email", resume.email)
        resume.phone = request.POST.get("phone", resume.phone)
        resume.address = request.POST.get("address", resume.address)
        resume.city = request.POST.get("city", resume.city)
        resume.state = request.POST.get("state", resume.state)
        resume.country = request.POST.get("country", resume.country)
        resume.pincode = request.POST.get("pincode", resume.pincode)
        resume.linkedin_url = request.POST.get("linkedin_url", resume.linkedin_url)
        resume.github_url = request.POST.get("github_url", resume.github_url)
        resume.portfolio_url = request.POST.get("portfolio_url", resume.portfolio_url)
        resume.website_url = request.POST.get("website_url", resume.website_url)
        resume.interests = request.POST.get("interests", resume.interests)
        resume.summary = request.POST.get("summary", resume.summary)
        resume.coursework = request.POST.get("coursework", resume.coursework)
        resume.additional_info = request.POST.get("additional_info", resume.additional_info)
        
        # Update template if selected
        template_id = request.POST.get("template")
        if template_id:
            try:
                template = ResumeTemplate.objects.get(id=template_id)
                resume.template = template
            except ResumeTemplate.DoesNotExist:
                pass
        
        resume.save()
        messages.success(request, "Resume updated successfully!")
        return redirect("students:resume_builder")
    
    templates = ResumeTemplate.objects.filter(is_active=True)
    context = {
        'student': student,
        'resume': resume,
        'templates': templates,
    }
    return render(request, "students/resume_edit.html", context)


@require_groups("student")
def resume_preview(request):
    """Preview resume"""
    try:
        resume = StudentResume.objects.get(student=request.user)
    except StudentResume.DoesNotExist:
        messages.info(request, "Please create your resume first.")
        return redirect("students:resume_builder")
    
    context = {
        'resume': resume,
        'educations': resume.educations.all(),
        'work_experiences': resume.work_experiences.all(),
        'projects': resume.projects.all(),
        'skills': resume.skills.all(),
        'certifications': resume.certifications.all(),
        'achievements': resume.achievements.all(),
    }
    return render(request, "students/resume_preview.html", context)


@require_groups("student")
def add_education(request):
    """Add education to resume"""
    try:
        resume = StudentResume.objects.get(student=request.user)
    except StudentResume.DoesNotExist:
        return JsonResponse({'error': 'Resume not found'}, status=404)
    
    if request.method == "POST":
        education = Education.objects.create(
            resume=resume,
            degree=request.POST.get("degree"),
            degree_type=request.POST.get("degree_type"),
            field_of_study=request.POST.get("field_of_study"),
            institution=request.POST.get("institution"),
            location=request.POST.get("location"),
            start_date=request.POST.get("start_date"),
            end_date=request.POST.get("end_date") or None,
            is_current=request.POST.get("is_current") == "on",
            gpa=request.POST.get("gpa") or None,
            percentage=request.POST.get("percentage") or None,
            description=request.POST.get("description"),
            achievements=request.POST.get("achievements"),
            relevant_coursework=request.POST.get("relevant_coursework"),
        )
        return JsonResponse({'success': True, 'education_id': education.id})
    
    return render(request, "students/add_education.html")


@require_groups("student")
def add_experience(request):
    """Add work experience to resume"""
    try:
        resume = StudentResume.objects.get(student=request.user)
    except StudentResume.DoesNotExist:
        return JsonResponse({'error': 'Resume not found'}, status=404)
    
    if request.method == "POST":
        experience = WorkExperience.objects.create(
            resume=resume,
            job_title=request.POST.get("job_title"),
            company_name=request.POST.get("company_name"),
            company_location=request.POST.get("company_location"),
            employment_type=request.POST.get("employment_type"),
            start_date=request.POST.get("start_date"),
            end_date=request.POST.get("end_date") or None,
            is_current=request.POST.get("is_current") == "on",
            description=request.POST.get("description"),
            achievements=request.POST.get("achievements"),
            skills_used=request.POST.get("skills_used", "").split(",") if request.POST.get("skills_used") else [],
        )
        return JsonResponse({'success': True, 'experience_id': experience.id})
    
    return render(request, "students/add_experience.html")


@require_groups("student")
def add_project(request):
    """Add project to resume"""
    try:
        resume = StudentResume.objects.get(student=request.user)
    except StudentResume.DoesNotExist:
        return JsonResponse({'error': 'Resume not found'}, status=404)
    
    if request.method == "POST":
        project = Project.objects.create(
            resume=resume,
            title=request.POST.get("title"),
            project_type=request.POST.get("project_type"),
            description=request.POST.get("description"),
            project_url=request.POST.get("project_url"),
            github_url=request.POST.get("github_url"),
            demo_url=request.POST.get("demo_url"),
            technologies_used=request.POST.get("technologies_used", "").split(",") if request.POST.get("technologies_used") else [],
            team_size=int(request.POST.get("team_size", 1)),
            role=request.POST.get("role"),
            start_date=request.POST.get("start_date"),
            end_date=request.POST.get("end_date") or None,
            is_ongoing=request.POST.get("is_ongoing") == "on",
            achievements=request.POST.get("achievements"),
            challenges=request.POST.get("challenges"),
            learnings=request.POST.get("learnings"),
        )
        return JsonResponse({'success': True, 'project_id': project.id})
    
    return render(request, "students/add_project.html")


@require_groups("student")
def add_skill(request):
    """Add skill to resume"""
    try:
        resume = StudentResume.objects.get(student=request.user)
    except StudentResume.DoesNotExist:
        return JsonResponse({'error': 'Resume not found'}, status=404)
    
    if request.method == "POST":
        skill = Skill.objects.create(
            resume=resume,
            name=request.POST.get("name"),
            category=request.POST.get("category"),
            proficiency_level=request.POST.get("proficiency_level"),
            years_of_experience=int(request.POST.get("years_of_experience", 0)) or None,
            description=request.POST.get("description"),
            certifications=request.POST.get("certifications"),
        )
        return JsonResponse({'success': True, 'skill_id': skill.id})
    
    return render(request, "students/add_skill.html")
