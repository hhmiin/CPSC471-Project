from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from restaurant.models import Employee
from restaurant.services import get_employee_role

class Command(BaseCommand):
    help = (
        "Create or reset a login account for every employee. "
        "The username is the employee's email."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            default="password123",
            help="Password to give every account (default: password123)"
        )

    def handle(self, *args, **options):
        password = options["password"]
        employees = Employee.objects.order_by("employee_id")
        if not employees.exists():
            self.stdout.write(
                "No employees found. Load seed_data.sql first."
            )
            return
        for employee in employees:
            email = employee.email.strip().lower()
            user, created = User.objects.get_or_create(
                username=email,
            )
            user.email = email
            user.set_password(password)
            user.save()
            role = get_employee_role(employee.employee_id)
            action = "Created" if created else "Reset"
            self.stdout.write(
                f"{action}: {email} ({role or 'no role'})"
            )
        self.stdout.write(
            self.style.SUCCESS(
                f"Done. Every account's password is: {password}"
        )
    )