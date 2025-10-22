import csv
import json
import os
from datetime import datetime
from django.conf import settings
from django.http import HttpResponse
from django.utils import timezone
from django.db.models import Q
from openpyxl import Workbook
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors

from .models import ExportJob
from students.models import Student
from companies.models import Company
from applications.models import Application


class DataExportService:
    """Service for exporting data in various formats"""
    
    @staticmethod
    def get_students_data(filters=None):
        """Get students data with optional filters"""
        queryset = Student.objects.all()
        
        if filters:
            if filters.get('department'):
                queryset = queryset.filter(dept__in=filters['department'])
            
            if filters.get('status'):
                queryset = queryset.filter(status=filters['status'])
            
            if filters.get('min_cgpa'):
                queryset = queryset.filter(cgpa__gte=filters['min_cgpa'])
            
            if filters.get('max_cgpa'):
                queryset = queryset.filter(cgpa__lte=filters['max_cgpa'])
            
            if filters.get('year'):
                queryset = queryset.filter(roll_no__startswith=filters['year'])
        
        return queryset.select_related('user')
    
    @staticmethod
    def get_companies_data(filters=None):
        """Get companies data with optional filters"""
        queryset = Company.objects.all()
        
        if filters:
            if filters.get('industry'):
                queryset = queryset.filter(industry__in=filters['industry'])
            
            if filters.get('location'):
                queryset = queryset.filter(location__icontains=filters['location'])
            
            if filters.get('min_package'):
                queryset = queryset.filter(package__gte=filters['min_package'])
            
            if filters.get('max_package'):
                queryset = queryset.filter(package__lte=filters['max_package'])
        
        return queryset
    
    @staticmethod
    def get_applications_data(filters=None):
        """Get applications data with optional filters"""
        queryset = Application.objects.all()
        
        if filters:
            if filters.get('status'):
                queryset = queryset.filter(status__in=filters['status'])
            
            if filters.get('company'):
                queryset = queryset.filter(company__in=filters['company'])
            
            if filters.get('department'):
                queryset = queryset.filter(student__dept__in=filters['department'])
            
            if filters.get('date_from'):
                queryset = queryset.filter(created_at__gte=filters['date_from'])
            
            if filters.get('date_to'):
                queryset = queryset.filter(created_at__lte=filters['date_to'])
        
        return queryset.select_related('student', 'company')
    
    @staticmethod
    def export_to_csv(data, filename, headers):
        """Export data to CSV format"""
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        writer = csv.writer(response)
        writer.writerow(headers)
        
        for item in data:
            row = []
            for header in headers:
                if hasattr(item, header):
                    value = getattr(item, header)
                    if hasattr(value, 'name'):  # For related objects
                        row.append(str(value.name))
                    else:
                        row.append(str(value))
                else:
                    row.append('')
            writer.writerow(row)
        
        return response
    
    @staticmethod
    def export_to_excel(data, filename, headers, sheet_name='Data'):
        """Export data to Excel format"""
        wb = Workbook()
        ws = wb.active
        ws.title = sheet_name
        
        # Add headers
        for col, header in enumerate(headers, 1):
            ws.cell(row=1, column=col, value=header)
        
        # Add data
        for row, item in enumerate(data, 2):
            for col, header in enumerate(headers, 1):
                if hasattr(item, header):
                    value = getattr(item, header)
                    if hasattr(value, 'name'):  # For related objects
                        ws.cell(row=row, column=col, value=str(value.name))
                    else:
                        ws.cell(row=row, column=col, value=str(value))
        
        # Save to response
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        wb.save(response)
        return response
    
    @staticmethod
    def export_to_pdf(data, filename, headers, title):
        """Export data to PDF format"""
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        doc = SimpleDocTemplate(response, pagesize=letter)
        elements = []
        
        # Title
        styles = getSampleStyleSheet()
        title_style = styles['Title']
        title_para = Paragraph(title, title_style)
        elements.append(title_para)
        elements.append(Spacer(1, 12))
        
        # Prepare table data
        table_data = [headers]
        for item in data:
            row = []
            for header in headers:
                if hasattr(item, header):
                    value = getattr(item, header)
                    if hasattr(value, 'name'):  # For related objects
                        row.append(str(value.name))
                    else:
                        row.append(str(value))
                else:
                    row.append('')
            table_data.append(row)
        
        # Create table
        table = Table(table_data)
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
        
        elements.append(table)
        doc.build(elements)
        
        return response
    
    @staticmethod
    def export_to_json(data, filename):
        """Export data to JSON format"""
        json_data = []
        for item in data:
            item_dict = {}
            for field in item._meta.fields:
                value = getattr(item, field.name)
                if hasattr(value, 'name'):  # For related objects
                    item_dict[field.name] = str(value.name)
                elif hasattr(value, 'isoformat'):  # For datetime objects
                    item_dict[field.name] = value.isoformat()
                else:
                    item_dict[field.name] = str(value)
            json_data.append(item_dict)
        
        response = HttpResponse(
            json.dumps(json_data, indent=2),
            content_type='application/json'
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        return response
    
    @staticmethod
    def get_export_headers(export_type):
        """Get appropriate headers for different export types"""
        headers_map = {
            'students': [
                'name', 'roll_no', 'email', 'dept', 'cgpa', 'status', 'user__date_joined'
            ],
            'companies': [
                'name', 'email', 'phone', 'industry', 'location', 'website', 'description'
            ],
            'applications': [
                'student__name', 'student__roll_no', 'company__name', 'status', 
                'created_at', 'updated_at'
            ],
        }
        
        return headers_map.get(export_type, [])
    
    @staticmethod
    def get_available_departments():
        """Get list of available departments"""
        return list(Student.objects.values_list('dept', flat=True).distinct().order_by('dept'))
    
    @staticmethod
    def get_available_industries():
        """Get list of available industries"""
        return list(Company.objects.values_list('industry', flat=True).distinct().order_by('industry'))
    
    @staticmethod
    def create_export_job(name, export_type, format, filters, user):
        """Create a new export job"""
        job = ExportJob.objects.create(
            name=name,
            export_type=export_type,
            format=format,
            filters=filters,
            created_by=user
        )
        return job
    
    @staticmethod
    def process_export_job(job):
        """Process an export job"""
        try:
            job.status = 'processing'
            job.started_at = timezone.now()
            job.save()
            
            # Get data based on export type
            if job.export_type == 'students':
                data = DataExportService.get_students_data(job.filters)
                headers = DataExportService.get_export_headers('students')
                title = 'Students Data Export'
            elif job.export_type == 'companies':
                data = DataExportService.get_companies_data(job.filters)
                headers = DataExportService.get_export_headers('companies')
                title = 'Companies Data Export'
            elif job.export_type == 'applications':
                data = DataExportService.get_applications_data(job.filters)
                headers = DataExportService.get_export_headers('applications')
                title = 'Applications Data Export'
            else:
                raise ValueError(f"Unsupported export type: {job.export_type}")
            
            job.total_records = len(data)
            
            # Generate filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{job.export_type}_{timestamp}.{job.format}"
            
            # Export based on format
            if job.format == 'csv':
                response = DataExportService.export_to_csv(data, filename, headers)
            elif job.format == 'excel':
                response = DataExportService.export_to_excel(data, filename, headers, title)
            elif job.format == 'pdf':
                response = DataExportService.export_to_pdf(data, filename, headers, title)
            elif job.format == 'json':
                response = DataExportService.export_to_json(data, filename)
            else:
                raise ValueError(f"Unsupported format: {job.format}")
            
            job.exported_records = job.total_records
            job.status = 'completed'
            job.completed_at = timezone.now()
            job.save()
            
            return response
            
        except Exception as e:
            job.status = 'failed'
            job.error_message = str(e)
            job.completed_at = timezone.now()
            job.save()
            raise e

