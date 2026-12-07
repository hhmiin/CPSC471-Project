from functools import wraps
from django.http import JsonResponse
from .models import Employee
from .services import get_employee_role

#authentication of employee
def employee_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        employee_id = request.session.get("employee_id")
        if (
            employee_id is None or
            not request.user.is_authenticated or
            not request.user.is_active
        ):
            return JsonResponse(
                {"error": "Authentication required"},
                status=401
            )
        try:
            employee = Employee.objects.get(
                employee_id=employee_id
            )
        except Employee.DoesNotExist:
            request.session.flush()
            return JsonResponse(
                {"error": "Employee does not exist"},
                status=401
            )
        #verify that the logged in user matches the employee
        if request.user.username.strip().lower() != employee.email.strip().lower():
            request.session.flush()
            return JsonResponse(
                {"error": "Employee account does not match"},
                status=401
            )
        role = get_employee_role(employee_id)
        if role is None:
            return JsonResponse(
                {"error": "Employee has no assigned role"},
                status=403
            )
        request.employee = employee
        request.employee_id = employee_id
        request.employee_role = role
        return view_func(request, *args, **kwargs)
    return wrapper

#ROLE BASED ACCESS CONTROL
def role_required(*allowed_roles):
    def decorator(view_func):
        @employee_required
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if request.employee_role not in allowed_roles:
                return JsonResponse(
                    {
                        "error": "Permission denied",
                        "required_roles": list(allowed_roles)
                    },
                    status=403
                )
            return view_func(
                request,
                *args,
                **kwargs
            )
        return wrapper
    return decorator

#FOH PERMISSIONS
def foh_required(view_func):
    return role_required("FOH")(view_func)

#BOH PERMISSIONS
def boh_required(view_func):
    return role_required("BOH")(view_func)

#MANAGEMENT PERMISSIONS
def management_required(view_func):
    return role_required("Management")(view_func)

#SHARED EMPLOYEE PERMISSIONS
def foh_or_management_required(view_func):
    return role_required(
        "FOH",
        "Management"
    )(view_func)

def boh_or_management_required(view_func):
    return role_required(
        "BOH",
        "Management"
    )(view_func)

def any_employee_required(view_func):
    return role_required(
        "FOH",
        "BOH",
        "Management"
    )(view_func)
