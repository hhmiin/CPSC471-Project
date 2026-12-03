from django.db import models
from django.utils import timezone

# 1)EMPLOYEE
class Employee(models.Model):
    employee_id = models.AutoField(
        primary_key=True,
        db_column="Employee_ID"
    )
    first = models.CharField(
        max_length=50,
        db_column="First"
    )
    last = models.CharField(
        max_length=50,
        db_column="Last"
    )
    email = models.EmailField(
        max_length=100,
        unique=True,
        db_column="Email"
    )
    phone = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        db_column="Phone"
    )
    class Meta:
        managed = False
        db_table = "employee"
    def __str__(self):
        return f"{self.first} {self.last}"

# 2)FOH: FRONT OF HOUSE
class FOH(models.Model):
    employee = models.OneToOneField(
        Employee,
        primary_key=True,
        on_delete=models.CASCADE,
        db_column="Employee_ID"
    )
    class Meta:
        managed = False
        db_table = "foh"
    def __str__(self):
        return str(self.employee)

#3)BOH: BACK OF HOUSE
class BOH(models.Model):
    employee = models.OneToOneField(
        Employee,
        primary_key=True,
        on_delete=models.CASCADE,
        db_column="Employee_ID"
    )
    class Meta:
        managed = False
        db_table = "boh"
    def __str__(self):
        return str(self.employee)

# 4) MANAGEMENT
class Management(models.Model):
    employee = models.OneToOneField(
        Employee,
        primary_key=True,
        on_delete=models.CASCADE,
        db_column="Employee_ID"
    )
    class Meta:
        managed = False
        db_table = "management"
    def __str__(self):
        return str(self.employee)

#5) CUSTOMER
class Customer(models.Model):
    customer_id = models.AutoField(
        primary_key=True,
        db_column="Customer_ID"
    )
    first = models.CharField(
        max_length=50,
        db_column="First"
    )
    last = models.CharField(
        max_length=50,
        db_column="Last"
    )
    class Meta:
        managed = False
        db_table = "customer"
    def __str__(self):
        return f"{self.first} {self.last}"
    
#6) RESTAURANT TABLE
class RestaurantTable(models.Model):
    STATUS_CHOICES = [
        ("Available", "Available"),
        ("Occupied", "Occupied"),
    ]
    table_id = models.AutoField(
        primary_key=True,
        db_column="Table_ID"
    )
    capacity = models.IntegerField(
        db_column="Capacity"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Available",
        db_column="Status"
    )
    class Meta:
        managed = False
        db_table = "restaurant_table"
    def __str__(self):
        return f"Table {self.table_id} - {self.status}"

#7) SEATS
class Seats(models.Model):
    pk = models.CompositePrimaryKey(
        "employee_id",
        "customer_id"
    )
    employee = models.ForeignKey(
        FOH,
        on_delete=models.RESTRICT,
        db_column="Employee_ID"
    )
    customer = models.OneToOneField(
        Customer,
        on_delete=models.CASCADE,
        db_column="Customer_ID"
    )
    table = models.ForeignKey(
        RestaurantTable,
        on_delete=models.RESTRICT,
        db_column="Table_ID"
    )
    class Meta:
        managed = False
        db_table = "seats"
    def __str__(self):
        return f"{self.customer} - Table {self.table_id}"

#8)INGREDIENT
class Ingredient(models.Model):
    ingredient_id = models.AutoField(
        primary_key=True,
        db_column="Ingredient_ID"
    )
    name = models.CharField(
        max_length=100,
        unique=True,
        db_column="Name"
    )
    unit_of_measure = models.CharField(
        max_length=30,
        db_column="Unit_Of_Measure"
    )
    class Meta:
        managed = False
        db_table = "ingredient"
    def __str__(self):
        return self.name

#9) MENU ITEM
class MenuItem(models.Model):
    menu_item_id = models.AutoField(
        primary_key=True,
        db_column="Menu_Item_ID"
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        db_column="Price"
    )
    availability = models.BooleanField(
        default=True,
        db_column="Availability"
    )
    name = models.CharField(
        max_length=100,
        db_column="Name"
    )
    description = models.TextField(
        null=True,
        blank=True,
        db_column="Description"
    )
    employee = models.ForeignKey(
        Management,
        on_delete=models.RESTRICT,
        db_column="Employee_ID"
    )
    class Meta:
        managed = False
        db_table = "menu_item"
    def __str__(self):
        return self.name

# 10)REQUIRES: menu item and ingredient relationship
class Requires(models.Model):
    pk = models.CompositePrimaryKey(
        "menu_item_id",
        "ingredient_id"
    )
    menu_item = models.ForeignKey(
        MenuItem,
        on_delete=models.CASCADE,
        db_column="Menu_Item_ID"
    )
    ingredient = models.ForeignKey(
        Ingredient,
        on_delete=models.RESTRICT,
        db_column="Ingredient_ID"
    )
    quantity_required = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        db_column="Quantity_Required"
    )
    class Meta:
        managed = False
        db_table = "requires"
    def __str__(self):
        return (
            f"{self.menu_item} requires "
            f"{self.quantity_required} "
            f"{self.ingredient}"
        )

#11) INVENTORY ENTRY
class InventoryEntry(models.Model):
    inventory_id = models.AutoField(
        primary_key=True,
        db_column="Inventory_ID"
    )
    quantity_on_hand = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=0,
        db_column="Quantity_On_Hand"
    )
    reorder_threshold = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=0,
        db_column="Reorder_Threshold"
    )
    last_updated = models.DateTimeField(
        auto_now=True,
        null=True,
        db_column="Last_Updated"
    )
    ingredient = models.OneToOneField(
        Ingredient,
        on_delete=models.RESTRICT,
        db_column="Ingredient_ID"
    )
    employee = models.ForeignKey(
        Management,
        on_delete=models.RESTRICT,
        db_column="Employee_ID"
    )
    class Meta:
        managed = False
        db_table = "inventory_entry"
    @property
    def stock_status(self):
        if self.quantity_on_hand == 0:
            return "Out of Stock"
        if self.quantity_on_hand <= self.reorder_threshold:
            return "Low Stock"
        return "In Stock"
    def __str__(self):
        return (
            f"{self.ingredient.name}: "
            f"{self.quantity_on_hand}"
        )

# 12) SUPPLIER
class Supplier(models.Model):
    supplier_id = models.AutoField(
        primary_key=True,
        db_column="Supplier_ID"
    )
    name = models.CharField(
        max_length=100,
        db_column="Name"
    )
    phone = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        db_column="Phone"
    )
    email = models.EmailField(
        max_length=100,
        null=True,
        blank=True,
        db_column="Email"
    )
    class Meta:
        managed = False
        db_table = "supplier"
    def __str__(self):
        return self.name

#13) SUPPLIER ADDRESS
class SupplierAddress(models.Model):
    pk = models.CompositePrimaryKey(
        "supplier_id",
        "address"
    )
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.CASCADE,
        db_column="Supplier_ID"
    )
    address = models.CharField(
        max_length=255,
        db_column="Address"
    )
    class Meta:
        managed = False
        db_table = "supplier_address"
    def __str__(self):
        return f"{self.supplier.name} - {self.address}"

# 14) SUPPLIES: supplier and ingredient relationship
class Supplies(models.Model):
    pk = models.CompositePrimaryKey(
        "supplier_id",
        "ingredient_id"
    )
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.CASCADE,
        db_column="Supplier_ID"
    )
    ingredient = models.ForeignKey(
        Ingredient,
        on_delete=models.CASCADE,
        db_column="Ingredient_ID"
    )
    class Meta:
        managed = False
        db_table = "supplies"
    def __str__(self):
        return f"{self.supplier} supplies {self.ingredient}"

# 15) ORDER
class Order(models.Model):
    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("In Progress", "In Progress"),
        ("Ready", "Ready"),
        ("Completed", "Completed"),
        ("Cancelled", "Cancelled"),
    ]
    order_id = models.AutoField(
        primary_key=True,
        db_column="Order_ID"
    )
    order_date_time = models.DateTimeField(
        default=timezone.now,
        db_column="Order_Date_Time"
    )
    order_status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Pending",
        db_column="Order_Status"
    )
    table = models.ForeignKey(
        RestaurantTable,
        on_delete=models.RESTRICT,
        null=True,
        blank=True,
        db_column="Table_ID"
    )
    customer = models.ForeignKey(
        Customer,
        on_delete=models.RESTRICT,
        db_column="Customer_ID"
    )
    employee = models.ForeignKey(
        Employee,
        on_delete=models.RESTRICT,
        db_column="Employee_ID"
    )
    boh_employee = models.ForeignKey(
        BOH,
        on_delete=models.RESTRICT,
        null=True,
        blank=True,
        db_column="BOH_Employee_ID"
    )
    class Meta:
        managed = False
        db_table = "order"
    def __str__(self):
        return f"Order #{self.order_id} - {self.order_status}"

# 16)ORDER ITEM: weak entity dependent on ORDER

class OrderItem(models.Model):
    pk = models.CompositePrimaryKey(
        "line_number",
        "order_id"
    )
    line_number = models.IntegerField(
        db_column="Line_Number"
    )
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        db_column="Order_ID"
    )
    special_instructions = models.TextField(
        null=True,
        blank=True,
        db_column="Special_Instructions"
    )
    quantity = models.IntegerField(
        db_column="Quantity"
    )
    menu_item = models.ForeignKey(
        MenuItem,
        on_delete=models.RESTRICT,
        db_column="Menu_Item_ID"
    )

    class Meta:
        managed = False
        db_table = "order_item"
    @property
    def subtotal(self):
        return self.quantity * self.menu_item.price
    def __str__(self):
        return (
            f"Order #{self.order_id} - "
            f"{self.menu_item.name} x {self.quantity}"
        )
