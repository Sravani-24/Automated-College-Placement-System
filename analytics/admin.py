from django.contrib import admin
from .models import (
    AnalyticsSnapshot, DepartmentAnalytics, CompanyAnalytics, 
    SkillDemand, PlacementTrend, ReportTemplate, GeneratedReport
)


@admin.register(AnalyticsSnapshot)
class AnalyticsSnapshotAdmin(admin.ModelAdmin):
    list_display = ['date', 'total_students', 'placed_students', 'placement_percentage', 'created_at']
    list_filter = ['date', 'created_at']
    search_fields = ['date']
    readonly_fields = ['created_at']
    
    def placement_percentage(self, obj):
        if obj.total_students > 0:
            return f"{(obj.placed_students / obj.total_students * 100):.2f}%"
        return "0%"
    placement_percentage.short_description = 'Placement %'


@admin.register(DepartmentAnalytics)
class DepartmentAnalyticsAdmin(admin.ModelAdmin):
    list_display = ['snapshot', 'department', 'total_students', 'placed_students', 'placement_percentage', 'avg_package']
    list_filter = ['snapshot__date', 'department']
    search_fields = ['department', 'snapshot__date']


@admin.register(CompanyAnalytics)
class CompanyAnalyticsAdmin(admin.ModelAdmin):
    list_display = ['snapshot', 'company_name', 'total_jobs', 'total_applications', 'total_hires', 'avg_package']
    list_filter = ['snapshot__date', 'company_name']
    search_fields = ['company_name', 'snapshot__date']


@admin.register(SkillDemand)
class SkillDemandAdmin(admin.ModelAdmin):
    list_display = ['skill_name', 'demand_count', 'is_trending', 'last_updated']
    list_filter = ['is_trending', 'last_updated']
    search_fields = ['skill_name']
    readonly_fields = ['last_updated']


@admin.register(PlacementTrend)
class PlacementTrendAdmin(admin.ModelAdmin):
    list_display = ['year', 'month', 'total_placements', 'avg_package', 'top_company', 'top_department']
    list_filter = ['year', 'month']
    search_fields = ['top_company', 'top_department']
    ordering = ['-year', '-month']


@admin.register(ReportTemplate)
class ReportTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'template_type', 'is_active', 'created_by', 'created_at']
    list_filter = ['template_type', 'is_active', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = ['created_at']


@admin.register(GeneratedReport)
class GeneratedReportAdmin(admin.ModelAdmin):
    list_display = ['template', 'generated_by', 'file_format', 'generated_at']
    list_filter = ['file_format', 'generated_at', 'template__template_type']
    search_fields = ['template__name', 'generated_by__username']
    readonly_fields = ['generated_at']
