USE restaurant_db;
START TRANSACTION;

-- 1)EMPLOYEES
INSERT INTO employee
    (Employee_ID, First, Last, Email, Phone)
VALUES
    (1, 'Sarah', 'Wilson', 'sarah@example.com', '4035550101'),
    (2, 'James', 'Brown', 'james@example.com', '4035550102'),
    (3, 'Emily', 'Clark', 'emily@example.com', '4035550103'),
    (4, 'Daniel', 'Lee', 'daniel@example.com', '4035550104'),
    (5, 'Olivia', 'Martin', 'olivia@example.com', '4035550105'),
    (6, 'Michael', 'Taylor', 'michael@example.com', '4035550106');

-- 2)foh
INSERT INTO foh (Employee_ID)
VALUES
    (1),
    (2);

-- 3)boh
INSERT INTO boh (Employee_ID)
VALUES
    (3),
    (4);

-- 4)MANAGEMENT
INSERT INTO management (Employee_ID)
VALUES
    (5),
    (6);

-- 5.customer data

INSERT INTO customer
    (Customer_ID, First, Last)
VALUES
    (1, 'John', 'Smith'),
    (2, 'Emma', 'Johnson'),
    (3, 'Noah', 'Williams'),
    (4, 'Sophia', 'Anderson'),
    (5, 'Liam', 'Thomas'),
    (6, 'Ava', 'Moore'),
    (7, 'Lucas', 'White'),
    (8, 'Mia', 'Harris'),
    (9, 'Walk-in', 'Customer'),
    (10, 'Takeout', 'Customer');

-- 6)tables in the restaurant

INSERT INTO restaurant_table
    (Table_ID, Capacity, Status)
VALUES
    (1, 2, 'Available'),
    (2, 2, 'Available'),
    (3, 4, 'Available'),
    (4, 4, 'Available'),
    (5, 4, 'Available'),
    (6, 6, 'Available'),
    (7, 6, 'Available'),
    (8, 8, 'Available');

-- 7)INGREDIENTS

INSERT INTO ingredient
    (Ingredient_ID, Name, Unit_Of_Measure)
VALUES
    (1, 'Beef Patty', 'pieces'),
    (2, 'Burger Bun', 'pieces'),
    (3, 'Lettuce', 'grams'),
    (4, 'Tomato', 'grams'),
    (5, 'Cheese', 'grams'),
    (6, 'Chicken Breast', 'grams'),
    (7, 'Potatoes', 'grams'),
    (8, 'Cooking Oil', 'ml'),
    (9, 'Pasta', 'grams'),
    (10, 'Tomato Sauce', 'ml'),
    (11, 'Pizza Dough', 'pieces'),
    (12, 'Coffee Beans', 'grams'),
    (13, 'Milk', 'ml'),
    (14, 'Orange Juice', 'ml'),
    (15, 'Cola', 'ml'),
    (16, 'Sugar', 'grams'),
    (17, 'Salad Dressing', 'ml'),
    (18, 'Bread', 'pieces'),
    (19, 'Chocolate', 'grams'),
    (20, 'Ice Cream', 'grams');

-- 8)MENU ITEMS

INSERT INTO menu_item
    (Menu_Item_ID, Name, Description,
     Price, Availability, Employee_ID)
VALUES
    (1, 'Classic Burger', 'Beef burger with lettuce and tomato', 14.99, TRUE, 5),
    (2, 'Cheeseburger', 'Classic burger with cheese', 16.49, TRUE, 5),
    (3, 'Chicken Sandwich', 'Grilled chicken sandwich', 13.99, TRUE, 5),
    (4, 'French Fries', 'Crispy golden fries', 5.99, TRUE, 5),
    (5, 'Tomato Pasta', 'Pasta served with tomato sauce', 17.99, TRUE, 5),
    (6, 'Margherita Pizza', 'Pizza with tomato sauce and cheese', 19.99, TRUE, 5),
    (7, 'Garden Salad', 'Fresh vegetables with salad dressing', 9.99, TRUE, 6),
    (8, 'Coffee', 'Freshly brewed coffee', 3.49, TRUE, 6),
    (9, 'Latte', 'Coffee with steamed milk', 5.49, TRUE, 6),
    (10, 'Orange Juice', 'Chilled orange juice', 4.49, TRUE, 6),
    (11, 'Cola', 'Carbonated soft drink', 3.49, TRUE, 6),
    (12, 'Chocolate Sundae', 'Ice cream with chocolate topping', 7.99, TRUE, 6);

-- 9)REQUIRES (MENU ITEM RECIPES)

INSERT INTO requires
    (Menu_Item_ID, Ingredient_ID, Quantity_Required)
VALUES

    -- classic burger
    (1, 1, 1),
    (1, 2, 1),
    (1, 3, 30),
    (1, 4, 40),
    (1, 8, 10),
    -- cheeseburger
    (2, 1, 1),
    (2, 2, 1),
    (2, 3, 30),
    (2, 4, 40),
    (2, 5, 25),
    (2, 8, 10),
    -- chicken sandwich
    (3, 6, 150),
    (3, 18, 2),
    (3, 3, 30),
    (3, 4, 40),
    (3, 8, 10),
    -- french fries
    (4, 7, 200),
    (4, 8, 30),
    -- tomato pasta
    (5, 9, 200),
    (5, 10, 150),
    (5, 5, 30),
    -- margherita izza
    (6, 11, 1),
    (6, 10, 100),
    (6, 5, 120),
    -- garden salad
    (7, 3, 100),
    (7, 4, 80),
    (7, 17, 30),
    -- coffee
    (8, 12, 18),
    -- Latte
    (9, 12, 18),
    (9, 13, 200),
    -- orange juice
    (10, 14, 250),
    -- Cola
    (11, 15, 355),
    -- Chocolate sundae
    (12, 19, 40),
    (12, 20, 150);

-- 10) inventory entries
INSERT INTO inventory_entry
    (Inventory_ID, Quantity_On_Hand,
     Reorder_Threshold, Ingredient_ID, Employee_ID)
VALUES
    (1, 100, 20, 1, 5),
    (2, 120, 25, 2, 5),
    (3, 5000, 1000, 3, 5),
    (4, 6000, 1200, 4, 5),
    (5, 4000, 800, 5, 5),
    (6, 15000, 3000, 6, 5),
    (7, 20000, 4000, 7, 5),
    (8, 10000, 2000, 8, 5),
    (9, 8000, 1500, 9, 5),
    (10, 7000, 1500, 10, 5),
    (11, 50, 10, 11, 5),
    (12, 3000, 500, 12, 6),
    (13, 10000, 2000, 13, 6),
    (14, 750, 1000, 14, 6),
    (15, 15000, 3000, 15, 6),
    (16, 5000, 1000, 16, 6),
    (17, 500, 750, 17, 6),
    (18, 100, 20, 18, 6),
    (19, 0, 500, 19, 6),
    (20, 5000, 1000, 20, 6);

-- 11)SUPPLIERS
INSERT INTO supplier
    (Supplier_ID, Name, Phone, Email)
VALUES
    (1, 'Prairie Food Supply', '4035550201', 'sales@prairie.example'),
    (2, 'Fresh Harvest Produce', '4035550202', 'sales@harvest.example'),
    (3, 'Western Beverage Distribution', '4035550203', 'sales@beverage.example'),
    (4, 'Golden Bakery Supply', '4035550204', 'sales@bakery.example'),
    (5, 'Alberta Dairy Supply', '4035550205', 'sales@dairy.example');

-- 12) SUPPLIER ADDRESSES
INSERT INTO supplier_address
    (Supplier_ID, Address)
VALUES
    (1, '100 Sample Avenue SE, Calgary, AB'),
    (1, '200 Sample Avenue NE, Calgary, AB'),
    (2, '300 Sample Street NE, Calgary, AB'),
    (3, '400 Sample Drive SE, Calgary, AB'),
    (4, '500 Sample Road NW, Calgary, AB'),
    (5, '600 Sample Boulevard SW, Calgary, AB');

-- 13)SUPPLIES
INSERT INTO supplies
    (Supplier_ID, Ingredient_ID)
VALUES
    (1, 1),
    (1, 6),
    (1, 8),
    (1, 9),
    (1, 10),
    (1, 16),
    (1, 17),
    (1, 19),
    (2, 3),
    (2, 4),
    (2, 7),
    (3, 12),
    (3, 14),
    (3, 15),
    (4, 2),
    (4, 11),
    (4, 18),
    (5, 5),
    (5, 13),
    (5, 20);

-- 14)SEATS
INSERT INTO seats
    (Employee_ID, Customer_ID, Table_ID)
VALUES
    (1, 1, 1),
    (1, 2, 1),
    (2, 3, 3),
    (2, 4, 3),
    (2, 5, 5);

UPDATE restaurant_table
SET Status = 'Occupied'
WHERE Table_ID IN (1, 3, 5);

-- 15)ORDERS
INSERT INTO `order`
    (Order_ID, Order_Date_Time, Order_Status,
     Table_ID, Customer_ID, Employee_ID,
     BOH_Employee_ID)
VALUES
    (1, NOW(), 'Pending', 1, 1, 1, NULL),
    (2, NOW(), 'Pending', 3, 3, 2, NULL),
    (3, NOW(), 'Pending', 5, 5, 2, NULL),
    (4, NOW(), 'Pending', NULL, 6, 1, NULL),
    (5, NOW(), 'Pending', NULL, 7, 2, NULL);

-- 16)ORDER ITEMS
INSERT INTO order_item
    (Line_Number, Order_ID, Menu_Item_ID,
     Quantity, Special_Instructions)
VALUES
    (1, 1, 1, 2, 'No onions'),
    (2, 1, 4, 1, NULL),
    (3, 1, 11, 2, NULL),
    (1, 2, 5, 1, 'Extra cheese'),
    (2, 2, 6, 1, NULL),
    (3, 2, 10, 2, NULL),
    (1, 3, 3, 1, NULL),
    (2, 3, 7, 1, 'Dressing on the side'),
    (1, 4, 2, 1, NULL),
    (2, 4, 4, 1, NULL),
    (3, 4, 11, 1, NULL),
    (1, 5, 8, 2, NULL),
    (2, 5, 9, 1, NULL);

COMMIT;
