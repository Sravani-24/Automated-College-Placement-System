from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.db.models import Count, Avg, Max, Min, Q, F
from django.utils import timezone
from datetime import datetime, timedelta
import json
import csv
import io
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill

from students.models import Student
from companies.models import Company
from applications.models import Application
from drives.models import PlacementDrive
from .models import AnalyticsSnapshot, DepartmentAnalytics, CompanyAnalytics, SkillDemand, PlacementTrend, ReportTemplate, GeneratedReport
from accounts.decorators import require_groups


@require_groups("placement_admin", "management")
def analytics_dashboard(request):
    """Enhanced analytics dashboard with real-time data"""
    
    # Real-time statistics
    total_students = Student.objects.count()
    placed_students = Student.objects.filter(status='placed').count()
    unplaced_students = total_students - placed_students
    placement_percentage = (placed_students / total_students * 100) if total_students > 0 else 0
    
    total_companies = Company.objects.count()
    total_applications = Application.objects.count()
    total_jobs = Company.objects.count()
    
    # Salary statistics
    salary_stats = Company.objects.aggregate(
        avg=Avg('package'),
        max=Max('package'),
        min=Min('package')
    )
    
    # Department-wise performance
    dept_performance = Student.objects.values('dept').annotate(
        total=Count('id'),
        placed=Count('id', filter=Q(status='placed')),
        avg_cgpa=Avg('cgpa')
    ).order_by('dept')
    
    # Company-wise hiring
    company_hiring = Application.objects.filter(
        status__in=['offer', 'approved']
    ).values('company__name').annotate(
        hired=Count('id'),
        avg_package=Avg('company__package')
    ).order_by('-hired')[:10]
    
    # Recent applications (last 30 days)
    recent_applications = Application.objects.filter(
        applied_at__gte=timezone.now() - timedelta(days=30)
    ).count()
    
    # Monthly trends (last 12 months)
    monthly_trends = []
    for i in range(12):
        month_start = timezone.now().replace(day=1) - timedelta(days=30*i)
        month_end = month_start + timedelta(days=30)
        
        monthly_placements = Application.objects.filter(
            status__in=['offer', 'approved'],
            applied_at__gte=month_start,
            applied_at__lt=month_end
        ).count()
        
        monthly_trends.append({
            'month': month_start.strftime('%Y-%m'),
            'placements': monthly_placements
        })
    
    monthly_trends.reverse()
    
    # Skill analysis
    skill_demand = SkillDemand.objects.filter(is_trending=True).order_by('-demand_count')[:10]
    
    context = {
        'total_students': total_students,
        'placed_students': placed_students,
        'unplaced_students': unplaced_students,
        'placement_percentage': round(placement_percentage, 2),
        'total_companies': total_companies,
        'total_applications': total_applications,
        'total_jobs': total_jobs,
        'salary_stats': salary_stats,
        'dept_performance': dept_performance,
        'company_hiring': company_hiring,
        'recent_applications': recent_applications,
        'monthly_trends': monthly_trends,
        'skill_demand': skill_demand,
    }
    
    return render(request, 'analytics/dashboard.html', context)


@require_groups("placement_admin", "management")
def analytics_api(request):
    """API endpoint for real-time analytics data"""
    data_type = request.GET.get('type', 'overview')
    
    if data_type == 'overview':
        data = {
            'total_students': Student.objects.count(),
            'placed_students': Student.objects.filter(status='placed').count(),
            'total_companies': Company.objects.count(),
            'total_applications': Application.objects.count(),
        }
    elif data_type == 'department':
        data = list(Student.objects.values('dept').annotate(
            total=Count('id'),
            placed=Count('id', filter=Q(status='placed'))
        ).order_by('dept'))
    elif data_type == 'company':
        data = list(Application.objects.filter(
            status__in=['offer', 'approved']
        ).values('company__name').annotate(
            hired=Count('id')
        ).order_by('-hired')[:10])
    elif data_type == 'monthly_trends':
        data = []
        for i in range(12):
            month_start = timezone.now().replace(day=1) - timedelta(days=30*i)
            month_end = month_start + timedelta(days=30)
            
            monthly_placements = Application.objects.filter(
                status__in=['offer', 'approved'],
                applied_at__gte=month_start,
                applied_at__lt=month_end
            ).count()
            
            data.append({
                'month': month_start.strftime('%Y-%m'),
                'placements': monthly_placements
            })
        data.reverse()
    else:
        data = {}
    
    return JsonResponse(data, safe=False)


@require_groups("placement_admin", "management")
def export_report(request, format_type):
    """Export analytics data in various formats"""
    report_type = request.GET.get('type', 'placement_summary')
    
    if format_type == 'pdf':
        return export_pdf_report(request, report_type)
    elif format_type == 'excel':
        return export_excel_report(request, report_type)
    elif format_type == 'csv':
        return export_csv_report(request, report_type)
    else:
        return JsonResponse({'error': 'Invalid format'}, status=400)


def export_pdf_report(request, report_type):
    """Export report as PDF"""
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="placement_report_{report_type}.pdf"'
    
    doc = SimpleDocTemplate(response, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    # Title
    title = Paragraph("Placement Analytics Report", styles['Title'])
    story.append(title)
    story.append(Spacer(1, 12))
    
    # Add report content based on type
    if report_type == 'placement_summary':
        # Overall statistics
        total_students = Student.objects.count()
        placed_students = Student.objects.filter(status='placed').count()
        
        data = [
            ['Metric', 'Value'],
            ['Total Students', str(total_students)],
            ['Placed Students', str(placed_students)],
            ['Placement Percentage', f"{(placed_students/total_students*100):.2f}%" if total_students > 0 else "0%"],
        ]
        
        table = Table(data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 14),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(table)
    
    doc.build(story)
    return response


def export_excel_report(request, report_type):
    """Export report as Excel"""
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="placement_report_{report_type}.xlsx"'
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Placement Report"
    
    # Header styling
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    
    if report_type == 'placement_summary':
        # Overall statistics
        total_students = Student.objects.count()
        placed_students = Student.objects.filter(status='placed').count()
        
        ws['A1'] = 'Metric'
        ws['B1'] = 'Value'
        ws['A1'].font = header_font
        ws['B1'].font = header_font
        ws['A1'].fill = header_fill
        ws['B1'].fill = header_fill
        
        data = [
            ['Total Students', total_students],
            ['Placed Students', placed_students],
            ['Placement Percentage', f"{(placed_students/total_students*100):.2f}%" if total_students > 0 else "0%"],
        ]
        
        for row_num, (metric, value) in enumerate(data, 2):
            ws[f'A{row_num}'] = metric
            ws[f'B{row_num}'] = value
    
    wb.save(response)
    return response


def export_csv_report(request, report_type):
    """Export report as CSV"""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="placement_report_{report_type}.csv"'
    
    writer = csv.writer(response)
    
    if report_type == 'placement_summary':
        writer.writerow(['Metric', 'Value'])
        
        total_students = Student.objects.count()
        placed_students = Student.objects.filter(status='placed').count()
        
        writer.writerow(['Total Students', total_students])
        writer.writerow(['Placed Students', placed_students])
        writer.writerow(['Placement Percentage', f"{(placed_students/total_students*100):.2f}%" if total_students > 0 else "0%"])
    
    return response


@require_groups("placement_admin", "management")
def skill_analysis(request):
    """Skill demand analysis page"""
    skills = SkillDemand.objects.all().order_by('-demand_count')
    trending_skills = SkillDemand.objects.filter(is_trending=True).order_by('-demand_count')
    
    context = {
        'skills': skills,
        'trending_skills': trending_skills,
    }
    
    return render(request, 'analytics/skill_analysis.html', context)


@require_groups("placement_admin", "management")
def trend_analysis(request):
    """Trend analysis page"""
    trends = PlacementTrend.objects.all()[:24]  # Last 24 months
    
    context = {
        'trends': trends,
    }
    
    return render(request, 'analytics/trend_analysis.html', context)
