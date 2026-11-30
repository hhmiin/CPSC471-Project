SHOW TABLES;
CREATE DATABASE IF NOT EXISTS restaurant_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;
USE restaurant_db;

-- 1. EMPLOYEE

CREATE TABLE IF NOT EXISTS EMPLOYEE (
    Employee_ID INT AUTO_INCREMENT,
    First VARCHAR(50) NOT NULL,
    Last VARCHAR(50) NOT NULL,
    Email VARCHAR(100) NOT NULL UNIQUE,
    Phone VARCHAR(20),

    PRIMARY KEY (Employee_ID)
);

-- 2. FOH (Front of House)

CREATE TABLE IF NOT EXISTS FOH (
    Employee_ID INT,

    PRIMARY KEY (Employee_ID),

    FOREIGN KEY (Employee_ID)
        REFERENCES EMPLOYEE(Employee_ID)
        ON DELETE CASCADE
);

-- 3. BOH (Back of House)

CREATE TABLE IF NOT EXISTS BOH (
    Employee_ID INT,
    PRIMARY KEY (Employee_ID),
    FOREIGN KEY (Employee_ID)
        REFERENCES EMPLOYEE(Employee_ID)
        ON DELETE CASCADE
);

-- 4. MANAGEMENT

CREATE TABLE IF NOT EXISTS MANAGEMENT (
    Employee_ID INT,
    PRIMARY KEY (Employee_ID),
    FOREIGN KEY (Employee_ID)
        REFERENCES EMPLOYEE(Employee_ID)
        ON DELETE CASCADE
);

-- 5. CUSTOMER

CREATE TABLE IF NOT EXISTS CUSTOMER (
    Customer_ID INT AUTO_INCREMENT,
    First VARCHAR(50) NOT NULL,
    Last VARCHAR(50) NOT NULL,
    PRIMARY KEY (Customer_ID)
);


-- 6. RESTAURANT_TABLE

CREATE TABLE IF NOT EXISTS RESTAURANT_TABLE (
    Table_ID INT AUTO_INCREMENT,
    Capacity INT NOT NULL,
    Status ENUM(
        'Available',
        'Occupied'
    ) NOT NULL DEFAULT 'Available',
    PRIMARY KEY (Table_ID),
    CHECK (Capacity > 0)
);

-- 7. SEATS

CREATE TABLE IF NOT EXISTS SEATS (
    Employee_ID INT NOT NULL,
    Customer_ID INT NOT NULL,
    Table_ID INT NOT NULL,
    PRIMARY KEY (Employee_ID, Customer_ID),
    UNIQUE (Customer_ID),
    FOREIGN KEY (Employee_ID)
        REFERENCES FOH(Employee_ID)
        ON DELETE RESTRICT,
    FOREIGN KEY (Customer_ID)
        REFERENCES CUSTOMER(Customer_ID)
        ON DELETE CASCADE,
    FOREIGN KEY (Table_ID)
        REFERENCES RESTAURANT_TABLE(Table_ID)
        ON DELETE RESTRICT
);

-- 8. INGREDIENT

CREATE TABLE IF NOT EXISTS INGREDIENT (
    Ingredient_ID INT AUTO_INCREMENT,
    Name VARCHAR(100) NOT NULL UNIQUE,
    Unit_Of_Measure VARCHAR(30) NOT NULL,
    PRIMARY KEY (Ingredient_ID)
);

-- 9. MENU_ITEM

CREATE TABLE IF NOT EXISTS MENU_ITEM (
    Menu_Item_ID INT AUTO_INCREMENT,
    Price DECIMAL(10, 2) NOT NULL,
    Availability BOOLEAN NOT NULL DEFAULT TRUE,
    Name VARCHAR(100) NOT NULL,
    Description TEXT,
    Employee_ID INT NOT NULL,
    PRIMARY KEY (Menu_Item_ID),
    FOREIGN KEY (Employee_ID)
        REFERENCES MANAGEMENT(Employee_ID)
        ON DELETE RESTRICT,
    CHECK (Price >= 0)
);

-- 10. REQUIRES: Relationship between menu items and ingredients

CREATE TABLE IF NOT EXISTS REQUIRES (
    Menu_Item_ID INT NOT NULL,
    Ingredient_ID INT NOT NULL,
    Quantity_Required DECIMAL(10, 3) NOT NULL,
    PRIMARY KEY (Menu_Item_ID, Ingredient_ID),
    FOREIGN KEY (Menu_Item_ID)
        REFERENCES MENU_ITEM(Menu_Item_ID)
        ON DELETE CASCADE,
    FOREIGN KEY (Ingredient_ID)
        REFERENCES INGREDIENT(Ingredient_ID)
        ON DELETE RESTRICT,
    CHECK (Quantity_Required > 0)
);

-- 11. INVENTORY_ENTRY

CREATE TABLE IF NOT EXISTS INVENTORY_ENTRY (
    Inventory_ID INT AUTO_INCREMENT,
    Quantity_On_Hand DECIMAL(12, 3) NOT NULL DEFAULT 0,
    Reorder_Threshold DECIMAL(12, 3) NOT NULL DEFAULT 0,
    Last_Updated DATETIME
        DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    Ingredient_ID INT NOT NULL UNIQUE,
    Employee_ID INT NOT NULL,
    PRIMARY KEY (Inventory_ID),
    FOREIGN KEY (Ingredient_ID)
        REFERENCES INGREDIENT(Ingredient_ID)
        ON DELETE RESTRICT,
    FOREIGN KEY (Employee_ID)
        REFERENCES MANAGEMENT(Employee_ID)
        ON DELETE RESTRICT,
    CHECK (Quantity_On_Hand >= 0),
    CHECK (Reorder_Threshold >= 0)
);

-- 12. SUPPLIER

CREATE TABLE IF NOT EXISTS SUPPLIER (
    Supplier_ID INT AUTO_INCREMENT,
    Name VARCHAR(100) NOT NULL,
    Phone VARCHAR(20),
    Email VARCHAR(100),
    PRIMARY KEY (Supplier_ID)
);

-- 13. SUPPLIER_ADDRESS: Multivalued attribute of SUPPLIER
CREATE TABLE IF NOT EXISTS SUPPLIER_ADDRESS (
    Supplier_ID INT NOT NULL,
    Address VARCHAR(255) NOT NULL,
    PRIMARY KEY (Supplier_ID, Address),
    FOREIGN KEY (Supplier_ID)
        REFERENCES SUPPLIER(Supplier_ID)
        ON DELETE CASCADE
);

-- 14. SUPPLIES: Relationship between suppliers and ingredients

CREATE TABLE IF NOT EXISTS SUPPLIES (
    Supplier_ID INT NOT NULL,
    Ingredient_ID INT NOT NULL,
    PRIMARY KEY (Supplier_ID, Ingredient_ID),
    FOREIGN KEY (Supplier_ID)
        REFERENCES SUPPLIER(Supplier_ID)
        ON DELETE CASCADE,
    FOREIGN KEY (Ingredient_ID)
        REFERENCES INGREDIENT(Ingredient_ID)
        ON DELETE CASCADE
);

-- 15. ORDER

CREATE TABLE IF NOT EXISTS `ORDER` (
    Order_ID INT AUTO_INCREMENT,
    Order_Date_Time DATETIME NOT NULL
        DEFAULT CURRENT_TIMESTAMP,
    Order_Status ENUM(
        'Pending',
        'In Progress',
        'Ready',
        'Completed',
        'Cancelled'
    ) NOT NULL DEFAULT 'Pending',
    Table_ID INT NULL,
    Customer_ID INT NOT NULL,
    Employee_ID INT NOT NULL,
    BOH_Employee_ID INT NULL,
    PRIMARY KEY (Order_ID),
    FOREIGN KEY (Table_ID)
        REFERENCES RESTAURANT_TABLE(Table_ID)
        ON DELETE RESTRICT,
    FOREIGN KEY (Customer_ID)
        REFERENCES CUSTOMER(Customer_ID)
        ON DELETE RESTRICT,
    FOREIGN KEY (Employee_ID)
        REFERENCES EMPLOYEE(Employee_ID)
        ON DELETE RESTRICT,
    FOREIGN KEY (BOH_Employee_ID)
        REFERENCES BOH(Employee_ID)
        ON DELETE RESTRICT
);

-- 16. ORDER_ITEM: Weak entity dependent on ORDER

CREATE TABLE IF NOT EXISTS ORDER_ITEM (
    Line_Number INT NOT NULL,
    Order_ID INT NOT NULL,
    Special_Instructions TEXT,
    Quantity INT NOT NULL,
    Menu_Item_ID INT NOT NULL,
    PRIMARY KEY (Line_Number, Order_ID),
    FOREIGN KEY (Order_ID)
        REFERENCES `ORDER`(Order_ID)
        ON DELETE CASCADE,
    FOREIGN KEY (Menu_Item_ID)
        REFERENCES MENU_ITEM(Menu_Item_ID)
        ON DELETE RESTRICT,
    CHECK (Quantity > 0),
    CHECK (Line_Number > 0)
);

-- Verify database creation

SHOW TABLES;
