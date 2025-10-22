"""
URL configuration for cps_project project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.http import HttpResponseRedirect
from accounts.views import auth_options, smart_dashboard

def home_redirect(request):
    if request.user.is_authenticated:
        return HttpResponseRedirect('/dashboard/')
    return HttpResponseRedirect('/auth/')

urlpatterns = [
    path('', home_redirect, name='home'),
    path('dashboard/', smart_dashboard, name='smart_dashboard'),
    path('admin/', admin.site.urls),
    path('auth/', auth_options, name='auth_options'),  # Direct auth URL
    path('accounts/', include('accounts.urls')),
    path('students/', include('students.urls')),
    path('companies/', include('companies.urls')),
    path('applications/', include('applications.urls')),
    path('analytics/', include('analytics.urls')),
    path('communications/', include('communications.urls')),
    path('dashboards/', include('dashboards.urls')),
    path('drives/', include('drives.urls')),
    path('chat/', include('chat.urls')),
    path('executive/', include('executive.urls')),
    path('video-conference/', include('video_conference.urls')),
    path('calendar/', include('calendar_integration.urls')),
    path('assessments/', include('assessments.urls')),
    path('schedule/', include('schedule_management.urls')),
    path('data-export/', include('data_export.urls')),
]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)