from typing import Any
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.views import LoginView
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect

ROLE_TO_GROUP = {
    "student": "student",
    "admin": "placement_admin",
    "company": "company",
}

ROLE_TO_SUCCESS_URL = {
    "student": "/students/dashboard/",
    "admin": "/executive/admin-dashboard/",
    "company": "/companies/company-dashboard/",
}


def auth_options(request):
    return render(request, "accounts/auth_options.html")


class RoleLoginView(LoginView):
    template_name = "accounts/login.html"
    role_key: str | None = None

    def dispatch(self, request, *args: Any, **kwargs: Any):
        self.role_key = kwargs.get("role")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        role_label_map = {"student": "Student", "admin": "Placement Admin", "company": "Company"}
        context["role_key"] = self.role_key
        context["role_label"] = role_label_map.get(self.role_key or "", "Login")
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        if not self.role_key:
            return response
        required_group = ROLE_TO_GROUP.get(self.role_key)
        if required_group:
            user_groups = set(self.request.user.groups.values_list("name", flat=True))
            if self.request.user.is_superuser or required_group in user_groups:
                return response
        # Mismatch: log out and show message
        logout(self.request)
        messages.error(self.request, "You do not have access to the selected portal.")
        return redirect("accounts:auth_options")

    def get_success_url(self):
        if self.role_key and self.role_key in ROLE_TO_SUCCESS_URL:
            return ROLE_TO_SUCCESS_URL[self.role_key]
        return super().get_success_url()


@login_required
def smart_dashboard(request):
    groups = set(request.user.groups.values_list("name", flat=True))
    if request.user.is_superuser or "placement_admin" in groups:
        return redirect("executive:admin_dashboard")
    if "company" in groups:
        return redirect("companies:company_dashboard")
    if "student" in groups:
        return redirect("students:dashboard")
    messages.info(request, "Please choose your portal.")
    return redirect("accounts:auth_options")


@login_required
def smart_analytics(request):
    groups = set(request.user.groups.values_list("name", flat=True))
    if request.user.is_superuser or "management" in groups:
        return redirect("dashboards:management")
    messages.info(request, "Analytics is available to management only.")
    return redirect("/")
