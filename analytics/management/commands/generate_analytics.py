from django.core.management.base import BaseCommand
from django.db.models import Count, Avg, Max, Min
from django.utils import timezone
from datetime import datetime, timedelta

from students.models import Student
from companies.models import Company
from applications.models import Application
from analytics.models import AnalyticsSnapshot, DepartmentAnalytics, CompanyAnalytics, SkillDemand


class Command(BaseCommand):
    help = "Generate daily analytics snapshots"

    def handle(self, *args, **options):
        today = timezone.now().date()
        
        # Create or update today's snapshot
        snapshot, created = AnalyticsSnapshot.objects.get_or_create(
            date=today,
            defaults={
                'total_students': Student.objects.count(),
                'placed_students': Student.objects.filter(status='placed').count(),
                'total_companies': Company.objects.count(),
                'total_applications': Application.objects.count(),
                'total_jobs': Company.objects.count(),
            }
        )
        
        if not created:
            # Update existing snapshot
            snapshot.total_students = Student.objects.count()
            snapshot.placed_students = Student.objects.filter(status='placed').count()
            snapshot.unplaced_students = snapshot.total_students - snapshot.placed_students
            snapshot.total_companies = Company.objects.count()
            snapshot.total_applications = Application.objects.count()
            snapshot.total_jobs = Company.objects.count()
            
            # Calculate salary statistics
            salary_stats = Company.objects.aggregate(
                avg=Avg('package'),
                max=Max('package'),
                min=Min('package')
            )
            snapshot.avg_package = salary_stats['avg']
            snapshot.max_package = salary_stats['max']
            snapshot.min_package = salary_stats['min']
            
            snapshot.save()
        
        # Update department analytics
        departments = Student.objects.values('dept').distinct()
        for dept_data in departments:
            dept = dept_data['dept']
            dept_students = Student.objects.filter(dept=dept)
            dept_placed = dept_students.filter(status='placed')
            
            dept_analytics, _ = DepartmentAnalytics.objects.get_or_create(
                snapshot=snapshot,
                department=dept,
                defaults={
                    'total_students': dept_students.count(),
                    'placed_students': dept_placed.count(),
                    'placement_percentage': (dept_placed.count() / dept_students.count() * 100) if dept_students.count() > 0 else 0,
                    'avg_package': dept_placed.aggregate(avg=Avg('applications__company__package'))['avg'],
                    'total_applications': Application.objects.filter(student__dept=dept).count(),
                }
            )
            
            if not _:
                dept_analytics.total_students = dept_students.count()
                dept_analytics.placed_students = dept_placed.count()
                dept_analytics.placement_percentage = (dept_placed.count() / dept_students.count() * 100) if dept_students.count() > 0 else 0
                dept_analytics.avg_package = dept_placed.aggregate(avg=Avg('applications__company__package'))['avg']
                dept_analytics.total_applications = Application.objects.filter(student__dept=dept).count()
                dept_analytics.save()
        
        # Update company analytics
        companies = Company.objects.values('name').distinct()
        for comp_data in companies:
            comp_name = comp_data['name']
            comp_jobs = Company.objects.filter(name=comp_name)
            comp_applications = Application.objects.filter(company__name=comp_name)
            comp_hires = comp_applications.filter(status__in=['offer', 'approved'])
            
            comp_analytics, _ = CompanyAnalytics.objects.get_or_create(
                snapshot=snapshot,
                company_name=comp_name,
                defaults={
                    'total_jobs': comp_jobs.count(),
                    'total_applications': comp_applications.count(),
                    'total_hires': comp_hires.count(),
                    'avg_package': comp_jobs.aggregate(avg=Avg('package'))['avg'],
                }
            )
            
            if not _:
                comp_analytics.total_jobs = comp_jobs.count()
                comp_analytics.total_applications = comp_applications.count()
                comp_analytics.total_hires = comp_hires.count()
                comp_analytics.avg_package = comp_jobs.aggregate(avg=Avg('package'))['avg']
                comp_analytics.save()
        
        # Update skill demand
        self.update_skill_demand()
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully generated analytics snapshot for {today}')
        )

    def update_skill_demand(self):
        """Update skill demand based on job postings and applications"""
        # Extract skills from job descriptions and student profiles
        from django.db.models import Q
        
        # Get all unique skills mentioned in job descriptions
        companies = Company.objects.exclude(description__isnull=True).exclude(description='')
        skills_mentioned = set()
        
        for company in companies:
            # Simple skill extraction (you can enhance this with NLP)
            description = company.description.lower()
            common_skills = [
                'python', 'java', 'javascript', 'react', 'angular', 'vue', 'node.js',
                'django', 'flask', 'spring', 'express', 'mongodb', 'mysql', 'postgresql',
                'aws', 'azure', 'docker', 'kubernetes', 'git', 'linux', 'sql',
                'machine learning', 'ai', 'data science', 'analytics', 'tableau',
                'power bi', 'excel', 'word', 'powerpoint', 'communication',
                'leadership', 'teamwork', 'problem solving', 'project management'
            ]
            
            for skill in common_skills:
                if skill in description:
                    skills_mentioned.add(skill)
        
        # Update skill demand counts
        for skill in skills_mentioned:
            skill_obj, created = SkillDemand.objects.get_or_create(
                skill_name=skill,
                defaults={'demand_count': 1}
            )
            
            if not created:
                skill_obj.demand_count += 1
                skill_obj.save()
        
        # Mark trending skills (top 10 by demand)
        trending_skills = SkillDemand.objects.order_by('-demand_count')[:10]
        SkillDemand.objects.update(is_trending=False)
        trending_skills.update(is_trending=True)
