from django.contrib import admin
from .models import (
    Employee,
    FOH,
    BOH,
    Management,
    Customer,
    RestaurantTable,
    Ingredient,
    MenuItem,
    InventoryEntry,
    Supplier,
    Order,
)

#admin panel config
admin.site.site_header = "Restaurant Operations Management"
admin.site.site_title = "Restaurant Administration"
admin.site.index_title = "Restaurant Database Management"

#EMPLOYEES
@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = (
        "employee_id",
        "first",
        "last",
        "email",
        "phone",
    )
    search_fields = (
        "first",
        "last",
        "email",
    )
    ordering = ("employee_id",)

#EMPLOYEE ROLES
@admin.register(FOH)
class FOHAdmin(admin.ModelAdmin):
    list_display = ("employee",)
@admin.register(BOH)
class BOHAdmin(admin.ModelAdmin):
    list_display = ("employee",)

@admin.register(Management)
class ManagementAdmin(admin.ModelAdmin):
    list_display = ("employee",)

#CUSTOMERS
@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = (
        "customer_id",
        "first",
        "last",
    )
    search_fields = (
        "first",
        "last",
    )
    ordering = ("customer_id",)

#RESTAURANT TABLES
@admin.register(RestaurantTable)
class RestaurantTableAdmin(admin.ModelAdmin):
    list_display = (
        "table_id",
        "capacity",
        "status",
    )
    list_filter = ("status",)
    ordering = ("table_id",)

#INGREDIENTS
@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = (
        "ingredient_id",
        "name",
        "unit_of_measure",
    )
    search_fields = ("name",)
    ordering = ("name",)

#MENU ITEMS
@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = (
        "menu_item_id",
        "name",
        "price",
        "availability",
        "employee",
    )
    list_filter = ("availability",)
    search_fields = (
        "name",
        "description",
    )
    ordering = ("name",)

#inventory entries
@admin.register(InventoryEntry)
class InventoryEntryAdmin(admin.ModelAdmin):
    list_display = (
        "inventory_id",
        "ingredient",
        "quantity_on_hand",
        "reorder_threshold",
        "display_stock_status",
        "last_updated",
        "employee",
    )
    search_fields = ("ingredient__name",)
    readonly_fields = ("last_updated",)
    @admin.display(description="Stock Status")
    def display_stock_status(self, obj):
        if obj.quantity_on_hand <= 0:
            return "Out of Stock"
        if obj.quantity_on_hand <= obj.reorder_threshold:
            return "Low Stock"
        return "In Stock"

#supplier info
@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = (
        "supplier_id",
        "name",
        "phone",
        "email",
    )
    search_fields = (
        "name",
        "email",
    )
    ordering = ("name",)

#ORDERS
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_id",
        "order_date_time",
        "order_status",
        "table",
        "customer",
        "employee",
        "boh_employee",
    )
    list_filter = (
        "order_status",
        "order_date_time",
    )
    search_fields = (
        "order_id",
        "customer__first",
        "customer__last",
    )
    ordering = ("-order_date_time",)

#restaurant admin panel configuration
def disable_modifications(model_admin, request, obj=None):
    return False
for model in (
    Employee,
    FOH,
    BOH,
    Management,
    Customer,
    RestaurantTable,
    Ingredient,
    MenuItem,
    InventoryEntry,
    Supplier,
    Order,
):
    model_admin = admin.site._registry[model]
    model_admin.has_add_permission = (
        lambda request: False
    )
    model_admin.has_change_permission = (
        lambda request, obj=None: False
    )
    model_admin.has_delete_permission = (
        lambda request, obj=None: False
    )
