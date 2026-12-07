from decimal import Decimal, InvalidOperation
from django.contrib.auth.models import User
from django.db import connection, transaction
from django.db.models import F, Count
from django.utils import timezone
from .models import (
    Employee,
    FOH,
    BOH,
    Management,
    Customer,
    RestaurantTable,
    Seats,
    Order,
    OrderItem,
    MenuItem,
    Ingredient,
    InventoryEntry,
    Requires,
    Supplier,
    SupplierAddress,
    Supplies,
)

#DATABASE HELPER
def call_procedure(procedure_name, params=None):
    """
    Execute a MySQL stored procedure and return its results.
    """
    params = params or []
    with connection.cursor() as cursor:
        cursor.callproc(procedure_name, params)
        results = []
        while True:
            if cursor.description:
                columns = [
                    column[0]
                    for column in cursor.description
                ]
                results.extend([
                    dict(zip(columns, row))
                    for row in cursor.fetchall()
                ])
            if not cursor.nextset():
                break
        return results

    #INPUT VALIDATION HELPERS
def validate_decimal(value, field_name, max_digits, decimal_places, positive=False):
    try:
        value = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"{field_name} must be a valid number")
    if not value.is_finite():
        raise ValueError(f"{field_name} must be a finite number")
    if value < 0 or (positive and value == 0):
        raise ValueError(f"{field_name} must be {'positive' if positive else 'non-negative'}")
    maximum = Decimal(10) ** (max_digits - decimal_places) - Decimal(10) ** (-decimal_places)
    if value > maximum:
        raise ValueError(f"{field_name} exceeds the maximum allowed value")
    if value != value.quantize(Decimal(10) ** (-decimal_places)):
        raise ValueError(f"{field_name} cannot have more than {decimal_places} decimal places")
    return value

def validate_text(value, field_name, max_length):
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be text")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} is required")
    if len(value) > max_length:
        raise ValueError(f"{field_name} cannot exceed {max_length} characters")
    return value

def validate_order_quantity(value):
    quantity = validate_decimal(value, "Item quantity", 10, 0, positive=True)
    if quantity > 2147483647:
        raise ValueError("Item quantity exceeds the maximum allowed value")
    return int(quantity) 

#EMPLOYEE SERVICES
def get_employees():
    employees = list(
        Employee.objects.all()
        .order_by("employee_id")
        .values()
    )
    for employee in employees:
        employee["role"] = get_employee_role(
            employee["employee_id"]
        )
    return employees

def get_employee(employee_id):
    return Employee.objects.get(
        employee_id=employee_id
    )

def get_employee_role(employee_id):
    if FOH.objects.filter(
        employee_id=employee_id
    ).exists():
        return "FOH"
    if BOH.objects.filter(
        employee_id=employee_id
    ).exists():
        return "BOH"
    if Management.objects.filter(
        employee_id=employee_id
    ).exists():
        return "Management"
    return None

@transaction.atomic
def create_employee(first, last, email, phone, role):
    if role not in ["FOH", "BOH", "Management"]:
        raise ValueError("Invalid employee role")
    employee = Employee.objects.create(
        first=first,
        last=last,
        email=email,
        phone=phone
    )
    if role == "FOH":
        FOH.objects.create(employee=employee)
    elif role == "BOH":
        BOH.objects.create(employee=employee)
    else:
        Management.objects.create(employee=employee)
    return employee.employee_id

ROLE_MODELS = {
    "FOH": FOH,
    "BOH": BOH,
    "Management": Management
}
#lock employee records during deletion and role changes
def lock_employee_records():
    list(
        Employee.objects.select_for_update()
        .order_by("employee_id")
        .values_list("employee_id", flat=True)
    )
#ensure at least one manager remains in the system
def ensure_another_manager(employee_id):
    if not Management.objects.exclude(
        employee_id=employee_id
    ).exists():
        raise ValueError(
            "At least one manager must remain in the system"
        )
#get database records associated with an employee
def get_employee_associations(employee_id):
    associations = []
    #seating records
    seats = Seats.objects.filter(
        employee_id=employee_id
    ).values(
        "customer_id",
        "table_id"
    )
    for seat in seats:
        associations.append(
            f"Seating record: Customer #{seat['customer_id']}, "
            f"Table #{seat['table_id']}"
        )
    #orders taken by the employee
    orders = Order.objects.filter(
        employee_id=employee_id
    ).values_list("order_id", flat=True)
    for order_id in orders:
        associations.append(
            f"Order taken: Order #{order_id}"
        )
    #orders prepared by the employee
    prepared_orders = Order.objects.filter(
        boh_employee_id=employee_id
    ).values_list("order_id", flat=True)
    for order_id in prepared_orders:
        associations.append(
            f"Order prepared: Order #{order_id}"
        )
    #menu items maintained by the employee
    menu_items = MenuItem.objects.filter(
        employee_id=employee_id
    ).values(
        "menu_item_id",
        "name"
    )
    for item in menu_items:
        associations.append(
            f"Menu item #{item['menu_item_id']}: {item['name']}"
        )
    #inventory entries maintained by the employee
    inventory_entries = InventoryEntry.objects.filter(
        employee_id=employee_id
    ).values(
        "inventory_id",
        "ingredient__name"
    )
    for entry in inventory_entries:
        associations.append(
            f"Inventory entry #{entry['inventory_id']}: "
            f"{entry['ingredient__name']}"
        )
    return associations

def employee_has_role_records(employee_id, role):
    if role == "FOH":
        return Seats.objects.filter(employee_id=employee_id).exists()
    if role == "BOH":
        return Order.objects.filter(boh_employee_id=employee_id).exists()
    if role == "Management":
        return(
            MenuItem.objects.filter(
                employee_id=employee_id
            ).exists() or
            InventoryEntry.objects.filter(
                employee_id=employee_id
            ).exists()
        )
    return False

@transaction.atomic
def set_employee_role(
    employee_id,
    new_role,
    acting_employee_id=None
):
    if new_role not in ROLE_MODELS:
        raise ValueError("Invalid employee role")
    lock_employee_records()
    get_employee(employee_id)
    #verify management permissions
    if acting_employee_id is not None:
        if get_employee_role(acting_employee_id) != "Management":
            raise ValueError(
                "Only management can change employee roles"
            )
    current_role = get_employee_role(employee_id)
    if current_role == new_role:
        return
    #prevent managers from changing their own role
    if employee_id == acting_employee_id:
        raise ValueError(
            "You cannot change your own role"
        )
    #prevent removing the last manager
    if current_role == "Management":
        ensure_another_manager(employee_id)
    if current_role is not None:
        if employee_has_role_records(employee_id, current_role):
            raise ValueError(
                f"Cannot change role from {current_role} to "
                f"{new_role} because the employee has "
                f"existing records in the system"
            )
        ROLE_MODELS[current_role].objects.filter(
            employee_id=employee_id
        ).delete()
    ROLE_MODELS[new_role].objects.create(
        employee_id=employee_id
    )

@transaction.atomic
def update_employee(
    employee_id,
    first,
    last,
    email,
    phone,
    role=None,
    acting_employee_id=None
):
    lock_employee_records()
    if acting_employee_id is not None:
        if get_employee_role(acting_employee_id) != "Management":
            raise ValueError(
                "Only management can update employees"
            )
    employee = Employee.objects.select_for_update().get(
        employee_id=employee_id
    )
    first = first.strip()
    last = last.strip()
    email = email.strip().lower()
    if not first or not last or not email:
        raise ValueError(
            "First name, last name, and email are required"
        )
    if Employee.objects.filter(
        email__iexact=email
    ).exclude(employee_id=employee_id).exists():
        raise ValueError(
            "Email address is already in use by another employee"
        )
    old_email = employee.email.strip().lower()
    if old_email != email:
        if User.objects.filter(
            username__iexact=email
        ).exists():
            raise ValueError(
                "Email address is already associated with a login account"
            )
    employee.first = first
    employee.last = last
    employee.email = email
    employee.phone = phone
    employee.save()
    if old_email != email:
       User.objects.filter(
           username=old_email
        ).update(
            username=email,
            email=email
        )
    if role:
        set_employee_role(
            employee_id,
            role,
            acting_employee_id
        )

    return employee_id

@transaction.atomic
def register_employee(first, last, email, phone, password):
    first = first.strip()
    last = last.strip()
    email = email.strip().lower()
    if not first or not last or not email or not password:
        raise ValueError(
            "First name, last name, email, and password are required"
        )
    if len(password) < 8:
        raise ValueError(
            "Password must be at least 8 characters long"
        )
    if(
        Employee.objects.filter(email__iexact=email).exists() or
        User.objects.filter(username__iexact=email).exists()
    ):
        raise ValueError(
            "Email address is already in use by another employee"
        )
    employee = Employee.objects.create(
        first=first,
        last=last,
        email=email,
        phone=phone or None
    )
    User.objects.create_user(
        username=email,
        email=email,
        password=password
    )
    return employee.employee_id

#delete employees without associated records
@transaction.atomic
def delete_employee(employee_id, acting_employee_id):
    lock_employee_records()
    #verify management permissions
    if get_employee_role(acting_employee_id) != "Management":
        raise ValueError(
            "Only management can delete employees"
        )
    employee = get_employee(employee_id)
    #prevent managers from deleting themselves
    if employee_id == acting_employee_id:
        raise ValueError(
            "You cannot delete your own account"
        )
    current_role = get_employee_role(employee_id)
    #prevent deletion of the last manager
    if current_role == "Management":
        ensure_another_manager(employee_id)
    #retrieve all associated database records
    associations = get_employee_associations(employee_id)
    if associations:
        raise ValueError(
            "Cannot delete employee because they are "
            "associated with the following records: "
            + "; ".join(associations)
        )
    #retrieve associated Django login account
    login_accounts = User.objects.filter(
        username__iexact=employee.email.strip().lower()
    )
    #protect Django administrative accounts
    if login_accounts.filter(is_superuser=True).exists():
        raise ValueError(
            "Cannot delete a Django administrator account"
        )
    if login_accounts.filter(is_staff=True).exists():
        raise ValueError(
            "Cannot delete a Django staff account"
        )
    #remove the employee role
    if current_role is not None:
        ROLE_MODELS[current_role].objects.filter(
            employee_id=employee_id
        ).delete()
    #remove the employee
    employee.delete()
    #remove the associated login account
    login_accounts.delete()
    return employee_id

#CUSTOMER SERVICES
def get_customers():
    return list(Customer.objects.all().values())

def create_customer(first, last):
    customer = Customer.objects.create(
        first=first,
        last=last
    )
    return customer.customer_id

def update_customer(customer_id, first, last):
    return Customer.objects.filter(
        customer_id=customer_id
    ).update(
        first=first,
        last=last
    )

@transaction.atomic
def delete_customer(customer_id):
    customer = Customer.objects.select_for_update().get(
        customer_id=customer_id
    )

    associations = []

    #check whether the customer is currently seated
    seating = Seats.objects.filter(
        customer_id=customer_id
    ).values("table_id")

    for seat in seating:
        associations.append(
            f"Currently seated at Table #{seat['table_id']}"
        )

    #check all existing order records
    orders = Order.objects.filter(
        customer_id=customer_id
    ).values("order_id", "order_status")

    for order in orders:
        associations.append(
            f"Order #{order['order_id']} ({order['order_status']})"
        )

    #prevent deletion when associated records exist
    if associations:
        raise ValueError(  "Customer cannot be deleted because they are " "associated with the following records: "+ "; ".join(associations))
    customer.delete()
    return customer_id
# RESTAURANT TABLE SERVICES
def get_tables():
    tables = list(
        RestaurantTable.objects.all()
        .order_by("table_id")
        .values()
    )
    #calculate the number of customers seated at each table
    seat_counts = {
        row["table_id"]: row["occupied_seats"]
        for row in Seats.objects.values("table_id").annotate(occupied_seats=Count("customer_id")
        )}
    for table in tables:
        table["occupied_seats"] = seat_counts.get(table["table_id"], 0)
        table["available_seats"] = max(table["capacity"] - table["occupied_seats"], 0)
    return tables

def get_available_tables():
    return call_procedure(
        "GetAvailableTables"
    )

def assign_table(employee_id, customer_id, table_id):
    return call_procedure(
        "AssignTable",
        [
            employee_id,
            customer_id,
            table_id
        ]
    )

def unassign_table(table_id):
    return call_procedure(
        "UnassignTable",
        [table_id]
    )

def get_table_customers(table_id):
    return list(
        Seats.objects.filter(
            table_id=table_id
        ).values(
            "customer_id",
            "customer__first",
            "customer__last",
            "employee_id"
        )
    )

@transaction.atomic
def remove_table_customer(table_id, customer_id):
    #lock the table during seating modifications
    table = RestaurantTable.objects.select_for_update().get(table_id=table_id)
    #retrieve the customer's seating record
    seating = Seats.objects.select_for_update().get(table_id=table_id, customer_id=customer_id)
    #check whether the customer has active orders at this table
    active_orders = list(Order.objects.filter(table_id=table_id, customer_id=customer_id, order_status__in=["Pending", "In Progress", "Ready"]).values("order_id", "order_status"))
    if active_orders:
        associations = [ f"Order #{order['order_id']} ({order['order_status']})"
            for order in active_orders]
        raise ValueError("Customer cannot be removed from the table because " "they have the following active orders: " + "; ".join(associations))
    #remove only this customer's seating association
    seating.delete()
    #update table status based on remaining customers
    remaining_customers = Seats.objects.filter(table_id=table_id).count()
    table.status = ("Available"
        if remaining_customers == 0
        else "Occupied"
    )
    table.save(update_fields=["status"])
    return customer_id
# MENU SERVICES
def get_menu():
    return list(
        MenuItem.objects.all()
        .order_by("name")
        .values()
    )

def get_available_menu():
    return list(
        MenuItem.objects.filter(
            availability=True
        ).order_by("name").values()
    )

def get_menu_item(menu_item_id):
    return MenuItem.objects.get(
        menu_item_id=menu_item_id
    )

@transaction.atomic
def create_menu_item(
    name,
    description,
    price,
    employee_id,
    availability=True
):
    name = validate_text(name, "Menu item name", 100)
    price = validate_decimal(price, "Price", 10, 2)
    if description is not None and not isinstance(description, str):
        raise ValueError("Description must be text")
    if not isinstance(availability, bool):
        raise ValueError("Availability must be true or false")
    if not Management.objects.filter(
        employee_id=employee_id
    ).exists():
        raise ValueError(
            "Only management can maintain menu items"
        )
    item = MenuItem.objects.create(
        name=name,
        description=description,
        price=price,
        employee_id=employee_id,
        availability=availability
    )
    return item.menu_item_id

def update_menu_item(
    menu_item_id,
    name,
    description,
    price,
    availability,
    employee_id
):
    name = validate_text(name, "Menu item name", 100)
    price = validate_decimal(price, "Price", 10, 2)
    if description is not None and not isinstance(description, str):
        raise ValueError("Description must be text")
    if not isinstance(availability, bool):
        raise ValueError("Availability must be true or false")

    if not Management.objects.filter(
        employee_id=employee_id
    ).exists():
        raise ValueError(
            "Only management can maintain menu items"
        )
    return MenuItem.objects.filter(
        menu_item_id=menu_item_id
    ).update(
        name=name,
        description=description,
        price=price,
        availability=availability,
        employee_id=employee_id
    )

def remove_menu_item(menu_item_id, employee_id):
    """
    Deactivate instead of deleting a menu item.
    This preserves existing order history.
    """
    if not Management.objects.filter(
        employee_id=employee_id
    ).exists():
        raise ValueError(
            "Only management can remove menu items"
        )
    return MenuItem.objects.filter(
        menu_item_id=menu_item_id
    ).update(
        availability=False,
        employee_id=employee_id
    )

# RECIPE SERVICES
def get_recipe(menu_item_id):
    return list(
        Requires.objects.filter(
            menu_item_id=menu_item_id
        ).values(
            "ingredient_id",
            "ingredient__name",
            "ingredient__unit_of_measure",
            "quantity_required"
        )
    )

def add_recipe_ingredient(
    menu_item_id,
    ingredient_id,
    quantity_required
):
    quantity_required = validate_decimal(quantity_required, "Required quantity", 10, 3, positive=True)
    MenuItem.objects.get(menu_item_id=menu_item_id)
    Ingredient.objects.get(ingredient_id=ingredient_id)
    Requires.objects.update_or_create(
        menu_item_id=menu_item_id,
        ingredient_id=ingredient_id,
        defaults={
            "quantity_required": quantity_required
        }
    )

def remove_recipe_ingredient(
    menu_item_id,
    ingredient_id
):
    return Requires.objects.filter(
        menu_item_id=menu_item_id,
        ingredient_id=ingredient_id
    ).delete()

# ORDER SERVICES
def get_orders():
    return list(
        Order.objects.all()
        .order_by("-order_date_time")
        .values(
            "order_id",
            "order_date_time",
            "order_status",
            "table_id",
            "customer_id",
            "customer__first",
            "customer__last",
            "employee_id",
            "boh_employee_id"
        )
    )

def get_order_details(order_id):
    return call_procedure("GetOrderDetails",[order_id])
def get_order_information(order_id):
    order = Order.objects.get(order_id=order_id)
    items = list(OrderItem.objects.filter(order_id=order_id).order_by("line_number").values("line_number", "menu_item_id", "menu_item__name", "menu_item__price", "menu_item__availability", "quantity", "special_instructions"))
    for item in items:
        item["subtotal"] = (item["quantity"] * item["menu_item__price"])
    total = sum((item["subtotal"] for item in items), Decimal("0.00"))
    return {"order_id": order.order_id, "order_status": order.order_status, "order_date_time": order.order_date_time, "customer_id": order.customer_id, "customer_name": (f"{order.customer.first} {order.customer.last}"),
        "table_id": order.table_id, "employee_id": order.employee_id, "boh_employee_id": order.boh_employee_id, "items": items, "total": total}

def get_order_total(order_id):
    result = call_procedure("CalculateOrderTotal", [order_id])
    if result:
        return result[0]
    return {"Order_ID": order_id, "Order_Total": Decimal("0.00")}

@transaction.atomic
def create_order(customer_id, employee_id, table_id,items):
    if not items:
        raise ValueError("An order must contain at least one item")
    if not Employee.objects.filter(employee_id=employee_id).exists():
        raise ValueError("Employee does not exist")
    if not Customer.objects.filter(customer_id=customer_id).exists():
        raise ValueError("Customer does not exist")
    if table_id is not None:
        table = RestaurantTable.objects.select_for_update().get(table_id=table_id)
        if table.status != "Occupied":raise ValueError("Customer must be seated before ordering")
        if not Seats.objects.filter(table_id=table_id, customer_id=customer_id).exists():
            raise ValueError("Customer is not seated at this table")
    order = Order.objects.create(customer_id=customer_id, employee_id=employee_id, table_id=table_id, order_status="Pending", order_date_time=timezone.now())
    for line_number, item in enumerate(items, start=1):
        quantity = validate_order_quantity(item["quantity"])
        menu_item = MenuItem.objects.get(
            menu_item_id=item["menu_item_id"],
            availability=True
        )
        OrderItem.objects.create(
            order_id=order.order_id,
            line_number=line_number,
            menu_item=menu_item,
            quantity=quantity,
            special_instructions=item.get(
                "special_instructions", ""
            )
        )
    return order.order_id

@transaction.atomic
def update_order_items(order_id, items):
    if not items:
        raise ValueError(
            "An order must contain at least one item"
        )
    order = Order.objects.select_for_update().get(
        order_id=order_id
    )
    if order.order_status != "Pending":
        raise ValueError(
            "Only pending orders can be modified"
        )
    OrderItem.objects.filter(
        order_id=order_id
    ).delete()
    for line_number, item in enumerate(items, start=1):
        quantity = validate_order_quantity(item["quantity"])
        menu_item = MenuItem.objects.get(
            menu_item_id=item["menu_item_id"],
            availability=True
        )
        OrderItem.objects.create(
            order_id=order_id,
            line_number=line_number,
            menu_item=menu_item,
            quantity=quantity,
            special_instructions=item.get(
                "special_instructions", ""
            )
        )
    return order_id

def add_order_item(
    order_id,
    menu_item_id,
    quantity,
    special_instructions=""
):
    quantity = validate_order_quantity(quantity)
    return call_procedure(
        "AddOrderItem",
        [
            order_id,
            menu_item_id,
            quantity,
            special_instructions
        ]
    )

def get_incoming_orders():
    return call_procedure(
        "GetIncomingOrders"
    )

def start_order(order_id, boh_employee_id):
    return call_procedure(
        "DeductInventory",
        [order_id, boh_employee_id]
    )

@transaction.atomic
def update_order_status(order_id, new_status):
    order = Order.objects.select_for_update().get(
        order_id=order_id
    )
    allowed_transitions = {
        "Pending": ["Cancelled"],
        "In Progress": ["Ready"],
        "Ready": ["Completed", "In Progress"],
        "Completed": [],
        "Cancelled": [],
    }
    if new_status == order.order_status:
        return order.order_status
    if new_status not in allowed_transitions.get(
        order.order_status, []
    ):
        raise ValueError(
            f"Cannot change status from "
            f"{order.order_status} to {new_status}"
        )
    order.order_status = new_status
    order.save(
        update_fields=["order_status"]
    )
    return new_status

def cancel_order(order_id):
    return update_order_status(
        order_id,
        "Cancelled"
    )

# INGREDIENT SERVICES
def get_ingredients():
    return list(
        Ingredient.objects.all()
        .order_by("name")
        .values()
    )

@transaction.atomic
def create_ingredient(
    name,
    unit_of_measure,
    quantity_on_hand,
    reorder_threshold,
    employee_id
):
    name = validate_text(name, "Ingredient name", 100)
    unit_of_measure = validate_text(unit_of_measure, "Unit of measure", 30)
    quantity_on_hand = validate_decimal(quantity_on_hand, "Stock quantity", 12, 3)
    reorder_threshold = validate_decimal(reorder_threshold, "Reorder threshold", 12, 3)
    if not Management.objects.filter(
        employee_id=employee_id
    ).exists():
        raise ValueError(
            "Only management can create ingredients"
        )
    ingredient = Ingredient.objects.create(
        name=name,
        unit_of_measure=unit_of_measure
    )
    InventoryEntry.objects.create(
        ingredient=ingredient,
        quantity_on_hand=quantity_on_hand,
        reorder_threshold=reorder_threshold,
        employee_id=employee_id
    )
    return ingredient.ingredient_id

def get_ingredient(ingredient_id):
    return Ingredient.objects.get(
        ingredient_id=ingredient_id
    )

def update_ingredient(
    ingredient_id,
    name,
    unit_of_measure,
):
    name = validate_text(name, "Ingredient name", 100)
    unit_of_measure = validate_text(unit_of_measure, "Unit of measure", 30)
    return Ingredient.objects.filter(
        ingredient_id=ingredient_id
    ).update(
        name=name,
        unit_of_measure=unit_of_measure
    )

@transaction.atomic
def delete_ingredient(ingredient_id):
    if not Ingredient.objects.filter(
        ingredient_id=ingredient_id
    ).exists():
        return 0
    if Requires.objects.filter(
        ingredient_id=ingredient_id
    ).exists():
        raise ValueError(
            "Ingredient is used in a recipe and cannot be deleted"
        )
    InventoryEntry.objects.filter(
        ingredient_id=ingredient_id
    ).delete()
    Supplies.objects.filter(
        ingredient_id=ingredient_id
    ).delete()
    deleted, _ = Ingredient.objects.filter(
        ingredient_id=ingredient_id
    ).delete()
    return deleted
def get_ingredient_suppliers(ingredient_id):
    return list(
        Supplies.objects.filter(
            ingredient_id=ingredient_id
        ).values(
            "supplier_id",
            "supplier__name",
            "supplier__phone",
            "supplier__email"
        )
    )
# INVENTORY SERVICES
def get_inventory():
    return call_procedure(
        "GetInventory"
    )
def get_low_stock():
    return call_procedure(
        "GetLowStockIngredients"
    )
def restock_ingredient(ingredient_id, quantity):
    quantity = validate_decimal(quantity, "Restock quantity", 12, 3, positive=True)
    return call_procedure(
        "RestockIngredient",
        [
            ingredient_id,
            quantity
        ]
    )
@transaction.atomic
def update_inventory(
    inventory_id,
    quantity_on_hand,
    reorder_threshold,
    employee_id,
    original_quantity=None,
    original_threshold=None
):
    quantity_on_hand = validate_decimal(quantity_on_hand, "Stock quantity", 12, 3)
    reorder_threshold = validate_decimal(reorder_threshold, "Reorder threshold", 12, 3)
    if not Management.objects.filter(
        employee_id=employee_id
    ).exists():
        raise ValueError(
            "Only management can update inventory"
        )
    inventory = InventoryEntry.objects.select_for_update().get(
        inventory_id=inventory_id
    )
    #prevent overwriting inventory changed by another employee
    if original_quantity is not None:
        original_quantity = validate_decimal(original_quantity, "Original quantity", 12, 3)
        if inventory.quantity_on_hand != original_quantity:
            raise ValueError("Inventory quantity has changed. Refresh and try again.")
    if original_threshold is not None:
        original_threshold = validate_decimal(original_threshold, "Original threshold", 12, 3)
        if inventory.reorder_threshold != original_threshold:
            raise ValueError("Reorder threshold has changed. Refresh and try again.")
    inventory.quantity_on_hand = quantity_on_hand
    inventory.reorder_threshold = reorder_threshold
    inventory.employee_id = employee_id
    inventory.save()
    return inventory.inventory_id
def get_out_of_stock():
    return list(
        InventoryEntry.objects.filter(
            quantity_on_hand=0
        ).values(
            "inventory_id",
            "ingredient_id",
            "ingredient__name",
            "quantity_on_hand"
        )
    )
# SUPPLIER SERVICES
def get_suppliers():
    return list(
        Supplier.objects.all()
        .order_by("name")
        .values()
    )
@transaction.atomic
def create_supplier(
    name,
    phone,
    email,
    addresses
):
    if not addresses:
        raise ValueError(
            "Supplier must have at least one address"
        )
    supplier = Supplier.objects.create(
        name=name,
        phone=phone,
        email=email
    )
    for address in set(addresses):
        SupplierAddress.objects.create(
            supplier=supplier,
            address=address
        )
    return supplier.supplier_id
def update_supplier(
    supplier_id,
    name,
    phone,
    email
):
    return Supplier.objects.filter(
        supplier_id=supplier_id
    ).update(
        name=name,
        phone=phone,
        email=email
    )
def get_supplier_addresses(supplier_id):
    return list(
        SupplierAddress.objects.filter(
            supplier_id=supplier_id
        ).values()
    )
def add_supplier_ingredient(
    supplier_id,
    ingredient_id
):
    Supplier.objects.get(supplier_id=supplier_id)
    Ingredient.objects.get(ingredient_id=ingredient_id)
    Supplies.objects.get_or_create(
        supplier_id=supplier_id,
        ingredient_id=ingredient_id
    )
def get_supplier_ingredients(supplier_id):
    return call_procedure(
        "GetSupplierIngredients",
        [supplier_id]
    )
def get_supplier(supplier_id):
    supplier =  Supplier.objects.get(
        supplier_id=supplier_id
    )
    return{
        "supplier_id": supplier.supplier_id,
        "name": supplier.name,
        "phone": supplier.phone,
        "email": supplier.email,
        "addresses": [
            a["address"]
            for a in SupplierAddress.objects.filter(
                supplier_id=supplier_id
            ).values("address")
        ],
        "ingredients": list(
            Supplies.objects.filter(
                supplier_id=supplier_id
            ).values(
                "ingredient_id",
                "ingredient__name"
            )
        ),
    }
@transaction.atomic
def delete_supplier(supplier_id):
    SupplierAddress.objects.filter(
        supplier_id=supplier_id
    ).delete()
    Supplies.objects.filter(
        supplier_id=supplier_id
    ).delete()
    deleted, _ = Supplier.objects.filter(
        supplier_id=supplier_id
    ).delete()
    return deleted
def add_supplier_address(supplier_id, address):
    Supplier.objects.get(supplier_id=supplier_id)
    address = address.strip()
    if not address:
        raise ValueError("Address cannot be empty")
    _, created = SupplierAddress.objects.get_or_create(
        supplier_id=supplier_id,
        address=address
    )
    if not created:
        raise ValueError("Address already exists for this supplier")

@transaction.atomic 
def remove_supplier_address(supplier_id, address):
    addresses = SupplierAddress.objects.select_for_update().filter(
        supplier_id=supplier_id,
    )
    if not addresses.filter(address=address).exists():
        return 0
    if addresses.count() <= 1:
        raise ValueError("Supplier must have at least one address")
    deleted, _ = addresses.filter(
        address=address
    ).delete()
    return deleted
def remove_supplier_ingredient(supplier_id, ingredient_id):
    deleted, _ = Supplies.objects.filter(
        supplier_id=supplier_id,
        ingredient_id=ingredient_id
    ).delete()
    return deleted 
# DASHBOARD AND REPORTING SERVICES
def get_dashboard_statistics():
    result = call_procedure(
        "GetDashboardStatistics"
    )
    return result[0] if result else {}
def get_daily_sales(date=None):
    if date is None:
        date = timezone.localdate()
    result = call_procedure(
        "GetDailySales",
        [date]
    )
    return result[0] if result else {}
def get_dashboard():
    return {
        "statistics": get_dashboard_statistics(),
        "incoming_orders": get_incoming_orders(),
        "low_stock": get_low_stock(),
        "available_tables": get_available_tables(),
    }
