from django.urls import path
from . import views

app_name = 'linkedin_integration'

urlpatterns = [
    path('auth/', views.linkedin_auth, name='auth'),
    path('callback/', views.linkedin_callback, name='callback'),
    path('profile/', views.linkedin_profile, name='profile'),
    path('sync/', views.sync_linkedin_data, name='sync'),
    path('import/', views.import_to_student_profile, name='import'),
]






