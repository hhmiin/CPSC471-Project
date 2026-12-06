import json
from functools import wraps
from decimal import InvalidOperation
from django.http import JsonResponse
from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied
from django.db import DatabaseError, IntegrityError
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import ensure_csrf_cookie
from . import services
from .models import Employee, MenuItem, Order
from .decorators import (
    employee_required,
    foh_required,
    boh_required,
    management_required,
    boh_or_management_required,
    any_employee_required,
)

#HELPER FUNCTIONS
def get_request_data(request):
    try:
        data = json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ValueError("Invalid JSON request")
    if not isinstance(data, dict):
        raise ValueError("Request must contain a JSON object")
    return data

def success_response(data=None, message=None, status=200):
    response = {
        "success": True
    }
    if data is not None:
        response["data"] = data
    if message is not None:
        response["message"] = message
    return JsonResponse(response, status=status)

def error_response(message, status=400):
    return JsonResponse(
        {
            "success": False,
            "error": message
        },
        status=status
    )

def api_errors(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        try:
            return view_func(request, *args, **kwargs)
        except KeyError as error:
            return error_response(
                f"Missing required field: {error.args[0]}"
            )
        except (ValueError, TypeError, InvalidOperation) as error:
            return error_response(str(error))
        except PermissionDenied:
            return error_response("Permission denied", 403)
        except ObjectDoesNotExist:
            return error_response("Record not found", 404)
        except IntegrityError:
            return error_response(
                "Operation violates a database constraint",
                409
            )
        except DatabaseError as error:
            if error.args and error.args[0] == 1644:
                return error_response(
                    str(error.args[1]), 400
                )
            return error_response(
                "Database operation failed",
                500
            )
    return wrapper

def require_role(request, *roles):
    if request.employee_role not in roles:
        raise PermissionDenied

def require_updated(count):
    if count == 0:
        raise ObjectDoesNotExist

# AUTHENTICATION
@ensure_csrf_cookie
@require_http_methods(["GET"])
def csrf_view(request):
    return success_response(
        message="CSRF cookie initialized"
    )

@api_errors
@require_http_methods(["POST"])
def login_view(request):
    data = get_request_data(request)
    email = data["email"].strip().lower()
    password = data["password"]
    user = authenticate(
        request,
        username=email,
        password=password
    )
    if user is None:
        return error_response(
            "Invalid email or password",
            401
        )
    employee = Employee.objects.filter(
        email__iexact=email
    ).first()
    if employee is None:
        return error_response(
            "No employee account found",
            403
        )
    role = services.get_employee_role(
        employee.employee_id
    )
    if role is None:
        return error_response(
            "Employee has no assigned role",
            403
        )
    login(request, user)
    request.session["employee_id"] = employee.employee_id
    return success_response(
        data={
            "employee_id": employee.employee_id,
            "first": employee.first,
            "last": employee.last,
            "email": employee.email,
            "role": role
        },
        message="Login successful"
    )

@api_errors
@require_http_methods(["POST"])
def signup_view(request):
    data = get_request_data(request)
    employee_id = services.register_employee(
        first=data["first"],
        last=data["last"],
        email=data["email"],
        password=data["password"],
        phone=data.get("phone")
    )
    return success_response(
        data={"employee_id": employee_id},
        message=(
            "Account created. A manager must assign your role before you can log in."
        ),
        status=201
    )

@require_http_methods(["POST"])
def logout_view(request):
    logout(request)
    return success_response(
        message="Logout successful"
    )

@api_errors
@require_http_methods(["GET"])
@employee_required
def current_employee(request):
    return success_response({
        "employee_id": request.employee_id,
        "first": request.employee.first,
        "last": request.employee.last,
        "email": request.employee.email,
        "role": request.employee_role
    })

# EMPLOYEE ENDPOINTS
@api_errors
@require_http_methods(["GET", "POST"])
@management_required
def employees_view(request):
    if request.method == "GET":
        return success_response(
            services.get_employees()
        )
    data = get_request_data(request)
    employee_id = services.create_employee(
        first=data["first"],
        last=data["last"],
        email=data["email"],
        phone=data.get("phone"),
        role=data["role"]
    )
    return success_response(
        data={"employee_id": employee_id},
        message="Employee created successfully",
        status=201
    )

@api_errors
@require_http_methods(["GET", "PUT", "DELETE"])
@management_required
def employee_detail(request, employee_id):

    #delete an employee
    if request.method == "DELETE":
        services.delete_employee(
            employee_id=employee_id,
            acting_employee_id=request.employee_id
        )
        return success_response(
            message="Employee deleted successfully"
        )
    employee = services.get_employee(employee_id)
    #retrieve employee information
    if request.method == "GET":
        return success_response({
            "employee_id": employee.employee_id,
            "first": employee.first,
            "last": employee.last,
            "email": employee.email,
            "phone": employee.phone,
            "role": services.get_employee_role(employee_id)
        })
    #update employee information and role
    data = get_request_data(request)
    services.update_employee(
        employee_id=employee_id,
        first=data.get("first", employee.first),
        last=data.get("last", employee.last),
        email=data.get("email", employee.email),
        phone=data.get("phone", employee.phone),
        role=data.get("role"),
        acting_employee_id=request.employee_id
    )
    return success_response(
        message="Employee updated successfully"
    )

#CUSTOMER ENDPOINTS
@api_errors
@require_http_methods(["GET", "POST"])
@foh_required
def customers_view(request):
    if request.method == "GET":
        return success_response(
            services.get_customers()
        )
    data = get_request_data(request)
    customer_id = services.create_customer(
        first=data["first"],
        last=data["last"]
    )
    return success_response(
        data={"customer_id": customer_id},
        message="Customer created successfully",
        status=201
    )

@api_errors
@require_http_methods(["PUT"])
@foh_required
def customer_detail(request, customer_id):
    data = get_request_data(request)
    updated = services.update_customer(
        customer_id=customer_id,
        first=data["first"],
        last=data["last"]
    )
    require_updated(updated)
    return success_response(
        message="Customer updated successfully"
    )

#RESTAURANT TABLE ENDPOINTS
@api_errors
@require_http_methods(["GET"])
@any_employee_required
def tables_view(request):
    return success_response(
        services.get_tables()
    )

@api_errors
@require_http_methods(["GET"])
@any_employee_required
def available_tables_view(request):
    return success_response(
        services.get_available_tables()
    )

@api_errors
@require_http_methods(["POST"])
@foh_required
def assign_table_view(request, table_id):
    data = get_request_data(request)
    services.assign_table(
        employee_id=request.employee_id,
        customer_id=data["customer_id"],
        table_id=table_id
    )
    return success_response(
        message="Table assigned successfully"
    )

@api_errors
@require_http_methods(["POST"])
@foh_required
def unassign_table_view(request, table_id):
    services.unassign_table(table_id)
    return success_response(
        message="Table released successfully"
    )

@api_errors
@require_http_methods(["GET"])
@foh_required
def table_customers_view(request, table_id):
    return success_response(
        services.get_table_customers(table_id)
    )

#MENU ENDPOINTS
@api_errors
@require_http_methods(["GET", "POST"])
@any_employee_required
def menu_view(request):
    if request.method == "GET":
        return success_response(
            services.get_menu()
        )
    require_role(request, "Management")
    data = get_request_data(request)
    menu_item_id = services.create_menu_item(
        name=data["name"],
        description=data.get("description", ""),
        price=data["price"],
        employee_id=request.employee_id,
        availability=data.get("availability", True)
    )
    return success_response(
        data={"menu_item_id": menu_item_id},
        message="Menu item created successfully",
        status=201
    )

@api_errors
@require_http_methods(["GET"])
@any_employee_required
def available_menu_view(request):
    return success_response(
        services.get_available_menu()
    )

@api_errors
@require_http_methods(["GET", "PUT", "DELETE"])
@any_employee_required
def menu_item_detail(request, menu_item_id):
    item = services.get_menu_item(menu_item_id)
    if request.method == "GET":
        return success_response({
            "menu_item_id": item.menu_item_id,
            "name": item.name,
            "description": item.description,
            "price": item.price,
            "availability": item.availability
        })
    require_role(request, "Management")
    if request.method == "PUT":
        data = get_request_data(request)
        services.update_menu_item(
            menu_item_id=menu_item_id,
            name=data.get("name", item.name),
            description=data.get(
                "description",
                item.description
            ),
            price=data.get("price", item.price),
            availability=data.get(
                "availability",
                item.availability
            ),
            employee_id=request.employee_id
        )
        return success_response(
            message="Menu item updated successfully"
        )
    services.remove_menu_item(
        menu_item_id=menu_item_id,
        employee_id=request.employee_id
    )
    return success_response(
        message="Menu item deactivated successfully"
    )

#RECIPE ENDPOINTS
@api_errors
@require_http_methods(["GET", "POST"])
@any_employee_required
def recipe_view(request, menu_item_id):
    if request.method == "GET":
        return success_response(
            services.get_recipe(menu_item_id)
        )
    require_role(request, "Management")
    data = get_request_data(request)
    services.add_recipe_ingredient(
        menu_item_id=menu_item_id,
        ingredient_id=data["ingredient_id"],
        quantity_required=data["quantity_required"]
    )
    return success_response(
        message="Recipe ingredient saved successfully",
        status=201
    )

@api_errors
@require_http_methods(["DELETE"])
@management_required
def recipe_ingredient_detail(
    request,
    menu_item_id,
    ingredient_id
):
    services.remove_recipe_ingredient(
        menu_item_id=menu_item_id,
        ingredient_id=ingredient_id
    )
    return success_response(
        message="Recipe ingredient removed"
    )

#ORDER ENDPOINTS
@api_errors
@require_http_methods(["GET", "POST"])
@any_employee_required
def orders_view(request):
    if request.method == "GET":
        orders = services.get_orders()
        search = request.GET.get("search")
        if search:
            orders = [
                order for order in orders
                if search in str(order["order_id"])
            ]
        return success_response(orders)
    require_role(request, "FOH")
    data = get_request_data(request)
    order_id = services.create_order(
        customer_id=data["customer_id"],
        employee_id=request.employee_id,
        table_id=data.get("table_id"),
        items=data["items"]
    )
    return success_response(
        data={"order_id": order_id},
        message="Order created successfully",
        status=201
    )

@api_errors
@require_http_methods(["GET", "PUT", "DELETE"])
@any_employee_required
def order_detail(request, order_id):
    Order.objects.get(order_id=order_id)
    if request.method == "GET":
        return success_response({
            "items": services.get_order_details(order_id),
            "total": services.get_order_total(order_id)
        })
    require_role(request, "FOH")
    if request.method == "PUT":
        data = get_request_data(request)
        services.update_order_items(
            order_id=order_id,
            items=data["items"]
        )
        return success_response(
            message="Order updated successfully"
        )
    services.cancel_order(order_id)
    return success_response(
        message="Order cancelled successfully"
    )

@api_errors
@require_http_methods(["POST"])
@foh_required
def add_order_item_view(request, order_id):
    data = get_request_data(request)
    services.add_order_item(
        order_id=order_id,
        menu_item_id=data["menu_item_id"],
        quantity=data["quantity"],
        special_instructions=data.get(
            "special_instructions", ""
        )
    )
    return success_response(
        message="Order item added successfully",
        status=201
    )

@api_errors
@require_http_methods(["GET"])
@any_employee_required
def order_total_view(request, order_id):
    Order.objects.get(order_id=order_id)
    return success_response(
        services.get_order_total(order_id)
    )

#KITCHEN ENDPOINTS
@api_errors
@require_http_methods(["GET"])
@boh_or_management_required
def incoming_orders_view(request):
    return success_response(
        services.get_incoming_orders()
    )

@api_errors
@require_http_methods(["POST"])
@boh_required
def start_order_view(request, order_id):
    services.start_order(
        order_id,
        request.employee_id
    )
    return success_response(
        message="Order started and inventory deducted"
    )

@api_errors
@require_http_methods(["PATCH"])
@any_employee_required
def order_status_view(request, order_id):
    data = get_request_data(request)
    new_status = data["status"]
    if new_status == "Cancelled":
        require_role(request, "FOH")
    elif new_status == "Completed":
        require_role(request, "FOH")
    else:
        require_role(request, "BOH")
    order = Order.objects.get(order_id=order_id)
    if (
        new_status == "In Progress"
        and order.order_status == "Pending"
    ):
        services.start_order(order_id, request.employee_id)
    else:
        services.update_order_status(
            order_id=order_id,
            new_status=new_status
        )
    return success_response(
        data={
            "order_id": order_id,
            "status": new_status
        },
        message="Order status updated successfully"
    )

#INGREDIENT ENDPOINTS
@api_errors
@require_http_methods(["GET", "POST"])
@boh_or_management_required
def ingredients_view(request):
    if request.method == "GET":
        return success_response(
            services.get_ingredients()
        )

    require_role(request, "Management")
    data = get_request_data(request)
    ingredient_id = services.create_ingredient(
        name=data["name"],
        unit_of_measure=data["unit_of_measure"],
        quantity_on_hand=data.get("quantity_on_hand", 0),
        reorder_threshold=data.get("reorder_threshold", 0),
        employee_id=request.employee_id
    )
    return success_response(
        data={"ingredient_id": ingredient_id},
        message="Ingredient created successfully",
        status=201
    )

@api_errors
@require_http_methods(["GET", "PUT", "DELETE"])
@boh_or_management_required
def ingredient_detail(request, ingredient_id):
    if request.method == "GET":
        ingredient = services.get_ingredient(ingredient_id)
        return success_response({
            "ingredient_id": ingredient.ingredient_id,
            "name": ingredient.name,
            "unit_of_measure": ingredient.unit_of_measure,
        })
    require_role(request, "Management")
    if request.method == "PUT":
        ingredient = services.get_ingredient(ingredient_id)
        data = get_request_data(request)
        services.update_ingredient(
            ingredient_id=ingredient_id,
            name=data.get("name", ingredient.name),
            unit_of_measure=data.get(
                "unit_of_measure",
                ingredient.unit_of_measure
            )
        )
        return success_response(
            message="Ingredient updated successfully"
        )
    require_updated(
        services.delete_ingredient(ingredient_id)
    )
    return success_response(
        message="Ingredient deleted successfully"
    )

@api_errors
@require_http_methods(["GET"])
@management_required
def ingredient_suppliers_view(request, ingredient_id):
    services.get_ingredient(ingredient_id)
    return success_response(
        services.get_ingredient_suppliers(ingredient_id)
    )

#INVENTORY ENDPOINTS
@api_errors
@require_http_methods(["GET"])
@boh_or_management_required
def inventory_view(request):
    return success_response(
        services.get_inventory()
    )

@api_errors
@require_http_methods(["PUT"])
@management_required
def inventory_detail(request, inventory_id):
    data = get_request_data(request)
    services.update_inventory(
        inventory_id=inventory_id,
        quantity_on_hand=data["quantity_on_hand"],
        reorder_threshold=data["reorder_threshold"],
        employee_id=request.employee_id
    )
    return success_response(
        message="Inventory updated successfully"
    )

@api_errors
@require_http_methods(["POST"])
@management_required
def restock_view(request, ingredient_id):
    data = get_request_data(request)
    services.restock_ingredient(
        ingredient_id=ingredient_id,
        quantity=data["quantity"]
    )
    return success_response(
        message="Ingredient restocked successfully"
    )

@api_errors
@require_http_methods(["GET"])
@boh_or_management_required
def low_stock_view(request):
    return success_response(
        services.get_low_stock()
    )

@api_errors
@require_http_methods(["GET"])
@boh_or_management_required
def out_of_stock_view(request):
    return success_response(
        services.get_out_of_stock()
    )

#SUPPLIER ENDPOINTS
@api_errors
@require_http_methods(["GET", "POST"])
@management_required
def suppliers_view(request):
    if request.method == "GET":
        return success_response(
            services.get_suppliers()
        )
    data = get_request_data(request)
    supplier_id = services.create_supplier(
        name=data["name"],
        phone=data.get("phone"),
        email=data.get("email"),
        addresses=data["addresses"]
    )
    return success_response(
        data={"supplier_id": supplier_id},
        message="Supplier created successfully",
        status=201
    )

@api_errors
@require_http_methods(["GET", "PUT", "DELETE"])
@management_required
def supplier_detail(request, supplier_id):
    if request.method == "GET":
        return success_response(
            services.get_supplier(supplier_id)
        )
    if request.method == "DELETE":
        require_updated(
            services.delete_supplier(supplier_id)
        )
        return success_response(
            message="Supplier deleted successfully"
        )
    data = get_request_data(request)
    updated = services.update_supplier(
        supplier_id=supplier_id,
        name=data["name"],
        phone=data.get("phone"),
        email=data.get("email")
    )
    require_updated(updated)
    return success_response(
        message="Supplier updated successfully"
    )

@api_errors
@require_http_methods(["GET", "POST", "DELETE"])
@management_required
def supplier_addresses_view(request, supplier_id):
    if request.method == "GET":
        return success_response(
            services.get_supplier_addresses(supplier_id)
        )
    data = get_request_data(request)
    if request.method == "POST":
        services.add_supplier_address(
            supplier_id=supplier_id,
            address=data["address"]
        )
        return success_response(
            message="Supplier address added successfully",
            status=201
        )
    require_updated(
        services.remove_supplier_address(
            supplier_id=supplier_id,
            address=data["address"]
        )
    )
    return success_response(
        services.get_supplier_addresses(supplier_id)
    )

@api_errors
@require_http_methods(["GET", "POST"])
@management_required
def supplier_ingredients_view(request, supplier_id):
    if request.method == "GET":
        return success_response(
            services.get_supplier_ingredients(supplier_id)
        )
    data = get_request_data(request)
    services.add_supplier_ingredient(
        supplier_id=supplier_id,
        ingredient_id=data["ingredient_id"]
    )
    return success_response(
        message="Supplier ingredient linked successfully",
        status=201
    )

@api_errors
@require_http_methods(["DELETE"])
@management_required
def supplier_ingredient_detail(
    request, 
    supplier_id, 
    ingredient_id
):
    require_updated(
        services.remove_supplier_ingredient(
            supplier_id=supplier_id,
            ingredient_id=ingredient_id
        )
    )
    return success_response(
        message="Supplier ingredient unlinked successfully"
    )

#DASHBOARD AND REPORTING ENDPOINTS
@api_errors
@require_http_methods(["GET"])
@management_required
def dashboard_view(request):
    return success_response(
        services.get_dashboard()
    )

@api_errors
@require_http_methods(["GET"])
@management_required
def daily_sales_view(request):
    from datetime import date
    sales_date = request.GET.get("date")
    if sales_date:
        sales_date = date.fromisoformat(sales_date)
    return success_response(
        services.get_daily_sales(sales_date)
    )

#APPLICATION HEALTH CHECK
@api_errors
@require_http_methods(["GET"])
def health_check(request):
    from django.db import connection
    connection.ensure_connection()
    return success_response(
        data={
            "backend": "Running",
            "database": "Connected"
        }
    )
