from django.urls import path
from .views import list_drives, create_drive, export_resumes, list_offers, upload_offer

app_name = "drives"

urlpatterns = [
    path("", list_drives, name="list"),
    path("new/", create_drive, name="create"),
    path("export-resumes/", export_resumes, name="export_resumes"),
    path("offers/", list_offers, name="offers"),
    path("offers/upload/", upload_offer, name="upload_offer"),
]









