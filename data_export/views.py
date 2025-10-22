from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.utils import timezone
from datetime import datetime, timedelta

from .models import ExportJob
from .services import DataExportService
from accounts.decorators import require_groups


@require_groups("placement_admin", "management")
def export_dashboard(request):
    """Data export dashboard"""
    export_jobs = ExportJob.objects.all()
    
    # Filter by status
    status_filter = request.GET.get('status', 'all')
    if status_filter != 'all':
        export_jobs = export_jobs.filter(status=status_filter)
    
    # Filter by export type
    type_filter = request.GET.get('type', 'all')
    if type_filter != 'all':
        export_jobs = export_jobs.filter(export_type=type_filter)
    
    # Pagination
    paginator = Paginator(export_jobs, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'export_jobs': page_obj,
        'status_filter': status_filter,
        'type_filter': type_filter,
        'export_types': ExportJob.EXPORT_TYPES,
        'status_choices': ExportJob.STATUS_CHOICES,
    }
    
    return render(request, 'data_export/dashboard.html', context)


@require_groups("placement_admin", "management")
def create_export(request):
    """Create new data export"""
    if request.method == 'POST':
        name = request.POST.get('name')
        export_type = request.POST.get('export_type')
        format = request.POST.get('format')
        
        # Get filters
        filters = {}
        
        if export_type == 'students':
            if request.POST.getlist('department'):
                filters['department'] = request.POST.getlist('department')
            if request.POST.get('status'):
                filters['status'] = request.POST.get('status')
            if request.POST.get('min_cgpa'):
                filters['min_cgpa'] = float(request.POST.get('min_cgpa'))
            if request.POST.get('max_cgpa'):
                filters['max_cgpa'] = float(request.POST.get('max_cgpa'))
            if request.POST.get('year'):
                filters['year'] = request.POST.get('year')
        
        elif export_type == 'companies':
            if request.POST.getlist('industry'):
                filters['industry'] = request.POST.getlist('industry')
            if request.POST.get('location'):
                filters['location'] = request.POST.get('location')
            if request.POST.get('min_package'):
                filters['min_package'] = float(request.POST.get('min_package'))
            if request.POST.get('max_package'):
                filters['max_package'] = float(request.POST.get('max_package'))
        
        elif export_type == 'applications':
            if request.POST.getlist('status'):
                filters['status'] = request.POST.getlist('status')
            if request.POST.getlist('company'):
                filters['company'] = request.POST.getlist('company')
            if request.POST.getlist('department'):
                filters['department'] = request.POST.getlist('department')
            if request.POST.get('date_from'):
                filters['date_from'] = datetime.fromisoformat(request.POST.get('date_from'))
            if request.POST.get('date_to'):
                filters['date_to'] = datetime.fromisoformat(request.POST.get('date_to'))
        
        # Create export job
        job = DataExportService.create_export_job(
            name=name,
            export_type=export_type,
            format=format,
            filters=filters,
            user=request.user
        )
        
        messages.success(request, 'Export job created successfully')
        return redirect('data_export:export_detail', job_id=job.id)
    
    # Get available options for filters
    departments = DataExportService.get_available_departments()
    industries = DataExportService.get_available_industries()
    
    context = {
        'export_types': ExportJob.EXPORT_TYPES,
        'format_choices': ExportJob.FORMAT_CHOICES,
        'departments': departments,
        'industries': industries,
        'status_choices': [('placed', 'Placed'), ('unplaced', 'Unplaced')],
        'application_status_choices': [
            ('pending', 'Pending'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
            ('interview_scheduled', 'Interview Scheduled'),
            ('offer', 'Offer'),
        ],
    }
    
    return render(request, 'data_export/create_export.html', context)


@require_groups("placement_admin", "management")
def export_detail(request, job_id):
    """View export job details"""
    job = get_object_or_404(ExportJob, id=job_id)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'download' and job.status == 'completed':
            # Process and download the export
            try:
                response = DataExportService.process_export_job(job)
                return response
            except Exception as e:
                messages.error(request, f'Download failed: {str(e)}')
        elif action == 'retry' and job.status == 'failed':
            # Retry the export
            try:
                response = DataExportService.process_export_job(job)
                messages.success(request, 'Export completed successfully')
                return response
            except Exception as e:
                messages.error(request, f'Export failed: {str(e)}')
    
    context = {
        'job': job,
    }
    
    return render(request, 'data_export/export_detail.html', context)


@require_groups("placement_admin", "management")
def process_export(request, job_id):
    """Process export job (AJAX endpoint)"""
    job = get_object_or_404(ExportJob, id=job_id)
    
    if job.status != 'pending':
        return JsonResponse({'error': 'Job is not in pending status'}, status=400)
    
    try:
        response = DataExportService.process_export_job(job)
        return JsonResponse({
            'success': True,
            'message': 'Export completed successfully',
            'status': job.status,
            'total_records': job.total_records,
            'exported_records': job.exported_records
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e),
            'status': job.status
        }, status=500)


@require_groups("placement_admin", "management")
def delete_export(request, job_id):
    """Delete export job"""
    job = get_object_or_404(ExportJob, id=job_id)
    
    if job.status == 'processing':
        messages.error(request, 'Cannot delete a job that is currently processing')
    else:
        job.delete()
        messages.success(request, 'Export job deleted successfully')
    
    return redirect('data_export:dashboard')


@require_groups("placement_admin", "management")
def export_preview(request):
    """Preview export data (AJAX endpoint)"""
    export_type = request.GET.get('export_type')
    filters = {}
    
    # Parse filters from request
    if export_type == 'students':
        if request.GET.getlist('department'):
            filters['department'] = request.GET.getlist('department')
        if request.GET.get('status'):
            filters['status'] = request.GET.get('status')
        if request.GET.get('min_cgpa'):
            filters['min_cgpa'] = float(request.GET.get('min_cgpa'))
        if request.GET.get('max_cgpa'):
            filters['max_cgpa'] = float(request.GET.get('max_cgpa'))
        if request.GET.get('year'):
            filters['year'] = request.GET.get('year')
        
        data = DataExportService.get_students_data(filters)
        headers = DataExportService.get_export_headers('students')
        
    elif export_type == 'companies':
        if request.GET.getlist('industry'):
            filters['industry'] = request.GET.getlist('industry')
        if request.GET.get('location'):
            filters['location'] = request.GET.get('location')
        if request.GET.get('min_package'):
            filters['min_package'] = float(request.GET.get('min_package'))
        if request.GET.get('max_package'):
            filters['max_package'] = float(request.GET.get('max_package'))
        
        data = DataExportService.get_companies_data(filters)
        headers = DataExportService.get_export_headers('companies')
        
    elif export_type == 'applications':
        if request.GET.getlist('status'):
            filters['status'] = request.GET.getlist('status')
        if request.GET.getlist('company'):
            filters['company'] = request.GET.getlist('company')
        if request.GET.getlist('department'):
            filters['department'] = request.GET.getlist('department')
        if request.GET.get('date_from'):
            filters['date_from'] = datetime.fromisoformat(request.GET.get('date_from'))
        if request.GET.get('date_to'):
            filters['date_to'] = datetime.fromisoformat(request.GET.get('date_to'))
        
        data = DataExportService.get_applications_data(filters)
        headers = DataExportService.get_export_headers('applications')
    
    else:
        return JsonResponse({'error': 'Invalid export type'}, status=400)
    
    # Get sample data (first 10 records)
    sample_data = list(data[:10])
    
    # Convert to serializable format
    serialized_data = []
    for item in sample_data:
        item_dict = {}
        for header in headers:
            if hasattr(item, header):
                value = getattr(item, header)
                if hasattr(value, 'name'):  # For related objects
                    item_dict[header] = str(value.name)
                elif hasattr(value, 'isoformat'):  # For datetime objects
                    item_dict[header] = value.isoformat()
                else:
                    item_dict[header] = str(value)
            else:
                item_dict[header] = ''
        serialized_data.append(item_dict)
    
    return JsonResponse({
        'total_records': data.count(),
        'sample_data': serialized_data,
        'headers': headers
    })

