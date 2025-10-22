from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group
from django.utils import timezone
from students.models import Student
from companies.models import Company
from applications.models import Application


class Command(BaseCommand):
    help = "Seed sample data for the placement system"

    def handle(self, *args, **options):
        # Groups
        for g in ["student", "placement_admin", "company"]:
            Group.objects.get_or_create(name=g)
        self.stdout.write(self.style.SUCCESS("Ensured groups exist"))

        # Users
        admin_user, _ = User.objects.get_or_create(username="admin1", defaults={"email": "admin1@example.com"})
        if not admin_user.password:
            admin_user.set_password("admin1234")
            admin_user.save()
        admin_user.groups.add(Group.objects.get(name="placement_admin"))

        company_user, _ = User.objects.get_or_create(username="comp1", defaults={"email": "hr@alpha.com"})
        if not company_user.password:
            company_user.set_password("comp1234")
            company_user.save()
        company_user.groups.add(Group.objects.get(name="company"))

        # Students
        student_users = []
        for i in range(1, 6):
            u, _ = User.objects.get_or_create(username=f"stu{i}", defaults={"email": f"stu{i}@college.edu"})
            if not u.password:
                u.set_password("stu1234")
                u.save()
            u.groups.add(Group.objects.get(name="student"))
            student_users.append(u)

        departments = ["CSE", "ECE", "EEE", "ME", "CE"]
        for idx, u in enumerate(student_users, start=1):
            Student.objects.get_or_create(
                user=u,
                defaults={
                    "name": f"Student {idx}",
                    "roll_no": f"21BCE{100+idx}",
                    "email": u.email,
                    "dept": departments[(idx - 1) % len(departments)],
                    "cgpa": 7.0 + (idx * 0.3),
                    "status": "unplaced",
                },
            )
        self.stdout.write(self.style.SUCCESS("Created sample students"))

        # Companies/Jobs
        jobs = [
            {
                "name": "Alpha Tech",
                "job_role": "Software Engineer",
                "package": 10.0,
                "eligibility": "CGPA >= 7.0; CSE/ECE/EIE",
                "drive_date": timezone.now().date(),
                "posted_by": company_user,
            },
            {
                "name": "Beta Corp",
                "job_role": "Data Analyst",
                "package": 8.5,
                "eligibility": "CGPA >= 6.5; All branches",
                "drive_date": timezone.now().date(),
                "posted_by": company_user,
            },
            {
                "name": "Gamma Systems",
                "job_role": "QA Engineer",
                "package": 6.0,
                "eligibility": "CGPA >= 6.0; All branches",
                "drive_date": timezone.now().date(),
                "posted_by": admin_user,
            },
        ]
        created_jobs = []
        for j in jobs:
            obj, _ = Company.objects.get_or_create(
                name=j["name"], job_role=j["job_role"],
                defaults={
                    "package": j["package"],
                    "eligibility": j["eligibility"],
                    "drive_date": j["drive_date"],
                    "posted_by": j["posted_by"],
                }
            )
            created_jobs.append(obj)
        self.stdout.write(self.style.SUCCESS("Created sample jobs"))

        # Applications
        all_students = list(Student.objects.all()[:5])
        for s in all_students:
            for job in created_jobs[:2]:
                Application.objects.get_or_create(student=s, company=job)
        self.stdout.write(self.style.SUCCESS("Created sample applications"))

        self.stdout.write(self.style.SUCCESS("Sample data seeding complete.\nUsers: admin1/admin1234, comp1/comp1234, stu1..stu5/stu1234"))









