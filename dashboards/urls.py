from django.urls import path
from .views import management_dashboard

app_name = "dashboards"

urlpatterns = [
    path("management/", management_dashboard, name="management"),
]









