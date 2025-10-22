def management_flags(request):
    is_management = False
    is_student = False
    if request.user.is_authenticated:
        try:
            if request.user.is_superuser or request.user.groups.filter(name="management").exists():
                is_management = True
            if request.user.groups.filter(name="student").exists():
                is_student = True
        except Exception:
            is_management = is_management or False
            is_student = is_student or False
    return {"is_management": is_management, "is_student": is_student}

