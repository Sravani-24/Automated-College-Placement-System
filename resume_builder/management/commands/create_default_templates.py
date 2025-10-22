from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from resume_builder.models import ResumeTemplate


class Command(BaseCommand):
    help = 'Create default resume templates'

    def handle(self, *args, **options):
        # Get or create a superuser for template ownership
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@example.com',
                'is_staff': True,
                'is_superuser': True
            }
        )
        
        # Create default template (only one template as requested)
        templates_data = [
            {
                'name': 'Professional Standard',
                'description': 'Clean, professional format with all sections - based on industry standard',
                'category': 'professional',
                'html_template': '''
                <div class="resume-professional">
                    <!-- Header Section -->
                    <div class="header">
                        <h1 class="name">{{ resume.full_name|upper }}</h1>
                        <div class="contact-info">
                            <div class="contact-item">
                                <strong>Email:</strong> {{ resume.email }}
                            </div>
                            {% if resume.linkedin_url %}
                            <div class="contact-item">
                                <strong>LinkedIn:</strong> {{ resume.linkedin_url }}
                            </div>
                            {% endif %}
                            {% if resume.github_url %}
                            <div class="contact-item">
                                <strong>GitHub:</strong> {{ resume.github_url }}
                            </div>
                            {% endif %}
                            {% if resume.phone %}
                            <div class="contact-item">
                                <strong>Phone Number:</strong> {{ resume.phone }}
                            </div>
                            {% endif %}
                        </div>
                    </div>

                    <div class="content">
                        <!-- Education Section -->
                        {% if educations %}
                        <section class="education">
                            <h2>EDUCATION</h2>
                            {% for education in educations %}
                            <div class="education-item">
                                <div class="education-header">
                                    <h3>{{ education.institution|upper }}</h3>
                                    <span class="date">
                                        {% if education.is_current %}Expected {{ education.end_date|date:"Y" }}{% else %}{{ education.end_date|date:"Y" }}{% endif %}
                                    </span>
                                </div>
                                <p class="degree">{{ education.degree }} in {{ education.field_of_study }}</p>
                                {% if education.gpa %}
                                <p class="gpa">GPA: {{ education.gpa }}</p>
                                {% endif %}
                                {% if education.percentage %}
                                <p class="percentage">Percentage: {{ education.percentage }}%</p>
                                {% endif %}
                            </div>
                            {% endfor %}
                        </section>
                        {% endif %}

                        <!-- Technical Skills Section -->
                        {% if skills %}
                        <section class="technical-skills">
                            <h2>TECHNICAL SKILLS</h2>
                            {% regroup skills by category as skill_groups %}
                            {% for skill_group in skill_groups %}
                            <div class="skill-group">
                                <strong>{{ skill_group.grouper|title }}:</strong>
                                {% for skill in skill_group.list %}
                                    {{ skill.name }}{% if not forloop.last %}, {% endif %}
                                {% endfor %}
                            </div>
                            {% endfor %}
                        </section>
                        {% endif %}

                        <!-- Programming and Tools Section -->
                        <section class="programming-tools">
                            <h2>PROGRAMMING AND TOOLS</h2>
                            <div class="tools-list">
                                <div class="tool-group">
                                    <strong>Development Environments & IDEs:</strong> VS Code, Jupyter Notebook
                                </div>
                                <div class="tool-group">
                                    <strong>Other Tools:</strong> SQL, Excel, HTML, CSS
                                </div>
                            </div>
                        </section>

                        <!-- Certifications Section -->
                        {% if certifications %}
                        <section class="certifications">
                            <h2>CERTIFICATIONS</h2>
                            {% for cert in certifications %}
                            <div class="cert-item">
                                <div class="cert-header">
                                    <span class="cert-name">{{ cert.name }}</span>
                                    <span class="cert-date">({{ cert.issue_date|date:"m/Y" }})</span>
                                </div>
                                {% if cert.issuing_organization %}
                                <p class="cert-org">{{ cert.issuing_organization }}</p>
                                {% endif %}
                            </div>
                            {% endfor %}
                        </section>
                        {% endif %}

                        <!-- Work Experience Section -->
                        {% if work_experiences %}
                        <section class="experience">
                            <h2>INTERNSHIPS & PROJECTS</h2>
                            {% for experience in work_experiences %}
                            <div class="experience-item">
                                <div class="exp-header">
                                    <h3>{{ experience.company_name|upper }}{% if experience.company_location %}, {{ experience.company_location }}{% endif %}</h3>
                                    <span class="date">
                                        {{ experience.start_date|date:"m/Y" }} - 
                                        {% if experience.is_current %}Present{% else %}{{ experience.end_date|date:"m/Y" }}{% endif %}
                                    </span>
                                </div>
                                <p class="job-title">{{ experience.job_title }}</p>
                                <div class="job-description">
                                    <p>{{ experience.description }}</p>
                                    {% if experience.achievements %}
                                    <ul>
                                        {% for achievement in experience.achievements|linebreaksbr|split:"\n" %}
                                        {% if achievement.strip %}
                                        <li>{{ achievement.strip }}</li>
                                        {% endif %}
                                        {% endfor %}
                                    </ul>
                                    {% endif %}
                                </div>
                            </div>
                            {% endfor %}
                        </section>
                        {% endif %}

                        <!-- Projects Section -->
                        {% if projects %}
                        <section class="projects">
                            <h2>PROJECTS</h2>
                            {% for project in projects %}
                            <div class="project-item">
                                <div class="project-header">
                                    <h3>{{ project.title|upper }}</h3>
                                    <span class="date">
                                        {{ project.start_date|date:"m/Y" }} - 
                                        {% if project.is_ongoing %}Present{% else %}{{ project.end_date|date:"m/Y" }}{% endif %}
                                    </span>
                                </div>
                                {% if project.technologies_used %}
                                <p class="technologies"><strong>Technologies:</strong> {{ project.technologies_used|join:", " }}</p>
                                {% endif %}
                                <div class="project-description">
                                    <p>{{ project.description }}</p>
                                    {% if project.achievements %}
                                    <ul>
                                        {% for achievement in project.achievements|linebreaksbr|split:"\n" %}
                                        {% if achievement.strip %}
                                        <li>{{ achievement.strip }}</li>
                                        {% endif %}
                                        {% endfor %}
                                    </ul>
                                    {% endif %}
                                </div>
                            </div>
                            {% endfor %}
                        </section>
                        {% endif %}

                        <!-- Coursework Section -->
                        <section class="coursework">
                            <h2>COURSEWORK</h2>
                            <p>Data Structures and Algorithms, Object Oriented Programming, Database Management Systems, Software Engineering, Machine Learning</p>
                        </section>

                        <!-- Awards Section -->
                        {% if achievements %}
                        <section class="awards">
                            <h2>AWARDS</h2>
                            {% for achievement in achievements %}
                            <div class="award-item">
                                <p>{{ achievement.title }}</p>
                                {% if achievement.description %}
                                <p class="award-desc">{{ achievement.description }}</p>
                                {% endif %}
                            </div>
                            {% endfor %}
                        </section>
                        {% endif %}
                    </div>
                </div>
                ''',
                'css_template': '''
                .resume-professional {
                    font-family: 'Arial', sans-serif;
                    max-width: 800px;
                    margin: 0 auto;
                    padding: 20px;
                    line-height: 1.4;
                    color: #000000;
                }
                
                .header {
                    text-align: center;
                    margin-bottom: 25px;
                    border-bottom: 2px solid #000000;
                    padding-bottom: 15px;
                }
                
                .name {
                    font-size: 24px;
                    font-weight: bold;
                    margin: 0 0 10px 0;
                    letter-spacing: 1px;
                    color: #000000;
                }
                
                .contact-info {
                    display: flex;
                    flex-wrap: wrap;
                    justify-content: center;
                    gap: 15px;
                }
                
                .contact-item {
                    font-size: 12px;
                    color: #000000;
                }
                
                .content section {
                    margin-bottom: 20px;
                }
                
                .content h2 {
                    font-size: 14px;
                    font-weight: bold;
                    text-transform: uppercase;
                    margin: 20px 0 10px 0;
                    padding-bottom: 3px;
                    border-bottom: 1px solid #000000;
                    color: #000000;
                }
                
                .education-item, .experience-item, .project-item {
                    margin-bottom: 15px;
                }
                
                .education-header, .exp-header, .project-header {
                    display: flex;
                    justify-content: space-between;
                    align-items: flex-start;
                    margin-bottom: 5px;
                }
                
                .education-header h3, .exp-header h3, .project-header h3 {
                    font-size: 12px;
                    font-weight: bold;
                    margin: 0;
                    flex: 1;
                    color: #000000;
                }
                
                .date {
                    font-size: 11px;
                    font-weight: normal;
                    white-space: nowrap;
                    color: #000000;
                }
                
                .degree, .job-title {
                    font-size: 11px;
                    margin: 2px 0;
                    font-style: italic;
                    color: #000000;
                }
                
                .gpa, .percentage {
                    font-size: 11px;
                    margin: 2px 0;
                    color: #000000;
                }
                
                .job-description, .project-description {
                    font-size: 11px;
                    margin-top: 5px;
                    color: #000000;
                }
                
                .job-description ul, .project-description ul {
                    margin: 5px 0;
                    padding-left: 20px;
                }
                
                .job-description li, .project-description li {
                    font-size: 11px;
                    margin-bottom: 2px;
                    color: #000000;
                }
                
                .skill-group, .tool-group {
                    font-size: 11px;
                    margin-bottom: 5px;
                    color: #000000;
                }
                
                .skill-group strong, .tool-group strong {
                    font-weight: bold;
                    color: #000000;
                }
                
                .cert-item {
                    margin-bottom: 8px;
                }
                
                .cert-header {
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                }
                
                .cert-name {
                    font-size: 11px;
                    font-weight: bold;
                    color: #000000;
                }
                
                .cert-date {
                    font-size: 10px;
                    color: #000000;
                }
                
                .cert-org {
                    font-size: 10px;
                    margin: 2px 0;
                    font-style: italic;
                    color: #000000;
                }
                
                .technologies {
                    font-size: 11px;
                    margin: 5px 0;
                    color: #000000;
                }
                
                .technologies strong {
                    font-weight: bold;
                    color: #000000;
                }
                
                .award-item {
                    margin-bottom: 5px;
                }
                
                .award-item p {
                    font-size: 11px;
                    margin: 2px 0;
                    color: #000000;
                }
                
                .award-desc {
                    font-style: italic;
                }
                
                .coursework p {
                    font-size: 11px;
                    margin: 5px 0;
                    color: #000000;
                }
                
                /* Ensure all text is black */
                .resume-professional * {
                    color: #000000 !important;
                }
                
                /* Make all headings bold */
                .resume-professional h1,
                .resume-professional h2,
                .resume-professional h3,
                .resume-professional h4,
                .resume-professional h5,
                .resume-professional h6 {
                    font-weight: bold !important;
                    color: #000000 !important;
                }
                
                /* Make strong and bold elements bold */
                .resume-professional strong,
                .resume-professional b {
                    font-weight: bold !important;
                    color: #000000 !important;
                }
                
                @media print {
                    .resume-professional {
                        padding: 0;
                    }
                    .resume-professional * {
                        color: #000000 !important;
                    }
                }
                ''',
                'is_active': True,
                'is_featured': True,
            }
        ]
        
        created_count = 0
        for template_data in templates_data:
            template, created = ResumeTemplate.objects.get_or_create(
                name=template_data['name'],
                defaults={
                    'description': template_data['description'],
                    'category': template_data['category'],
                    'html_template': template_data['html_template'],
                    'css_template': template_data['css_template'],
                    'is_active': template_data['is_active'],
                    'is_featured': template_data['is_featured'],
                    'created_by': admin_user,
                }
            )
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Created template: {template.name}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Template already exists: {template.name}')
                )
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully created {created_count} new templates')
        )
