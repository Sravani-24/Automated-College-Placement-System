from django.urls import path
from django.contrib.auth import views as auth_views
from django.views.generic.base import RedirectView
from .views import auth_options, RoleLoginView, smart_dashboard, smart_analytics

app_name = "accounts"

urlpatterns = [
    path("auth/", auth_options, name="auth_options"),
    path("login/", RedirectView.as_view(pattern_name="accounts:auth_options", permanent=False)),
    path("login/<str:role>/", RoleLoginView.as_view(), name="role_login"),
    path("dashboard/", smart_dashboard, name="smart_dashboard"),
    path("analytics/", smart_analytics, name="smart_analytics"),
    path("logout/", auth_views.LogoutView.as_view(next_page="/"), name="logout"),
]
