from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.db.models import Count, Q, Avg, Max, Min
from students.models import Student
from applications.models import Application
from companies.models import Company
from accounts.decorators import require_groups


@require_groups("management")
def management_dashboard(request):
    # Overall stats
    total_students = Student.objects.count()
    placed = Student.objects.filter(status="placed").count()
    unplaced = total_students - placed

    total_companies = Company.objects.count()

    # Salary stats
    salary_stats = Company.objects.aggregate(avg=Avg("package"), max=Max("package"), min=Min("package"))

    # Dept performance
    dept_perf = (
        Student.objects.values("dept")
        .annotate(
            total=Count("id"),
            placed=Count("id", filter=Q(status="placed")),
        )
        .order_by("dept")
    )

    # Offers per dept (offers are applications with status offer/approved?)
    offers_per_dept = (
        Application.objects.values("student__dept")
        .annotate(offers=Count("id", filter=Q(status__in=["offer", "approved"])))
        .order_by("student__dept")
    )

    # Company-wise hires (approved/offer)
    company_hires = (
        Application.objects.values("company__name")
        .annotate(hired=Count("id", filter=Q(status__in=["offer", "approved"])))
        .order_by("-hired", "company__name")[:15]
    )

    # Job role counts
    role_counts = Company.objects.values("job_role").annotate(num=Count("applications", filter=Q(applications__status__in=["offer", "approved"])) ).order_by("-num")[:10]

    # Salary distribution buckets
    buckets = [
        {"label": "3-5", "min": 3, "max": 5},
        {"label": "5-10", "min": 5, "max": 10},
        {"label": "10-15", "min": 10, "max": 15},
        {"label": ">15", "min": 15, "max": 10**9},
    ]
    dist = []
    for b in buckets:
        count = Company.objects.filter(package__gte=b["min"], package__lt=b["max"]).count()
        dist.append({"range": b["label"], "count": count})

    context = {
        "total_students": total_students,
        "placed": placed,
        "unplaced": unplaced,
        "total_companies": total_companies,
        "salary_stats": salary_stats,
        "dept_perf": list(dept_perf),
        "offers_per_dept": list(offers_per_dept),
        "company_hires": list(company_hires),
        "role_counts": list(role_counts),
        "salary_distribution": dist,
    }
    return render(request, "dashboards/management_dashboard.html", context)
