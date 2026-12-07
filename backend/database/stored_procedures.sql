USE restaurant_db;
DELIMITER $$

-- 1) create order
DROP PROCEDURE IF EXISTS CreateOrder$$
CREATE PROCEDURE CreateOrder(
    IN p_customer_id INT,
    IN p_employee_id INT,
    IN p_table_id INT
)
BEGIN
    INSERT INTO `ORDER` (
        Order_Date_Time,
        Order_Status,
        Table_ID,
        Customer_ID,
        Employee_ID
    )
    VALUES (
        NOW(),
        'Pending',
        p_table_id,
        p_customer_id,
        p_employee_id
    );
    SELECT LAST_INSERT_ID() AS Order_ID;
END$$

-- 2) ADD ORDER ITEM
DROP PROCEDURE IF EXISTS AddOrderItem$$
CREATE PROCEDURE AddOrderItem(
    IN p_order_id INT,
    IN p_menu_item_id INT,
    IN p_quantity INT,
    IN p_special_instructions TEXT
)
BEGIN
    DECLARE v_line_number INT;
    DECLARE v_order_id INT DEFAULT NULL;
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;
    START TRANSACTION;
    SELECT Order_ID
    INTO v_order_id
    FROM `ORDER`
    WHERE Order_ID = p_order_id
      AND Order_Status = 'Pending'
    FOR UPDATE;
    IF v_order_id IS NULL THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Order does not exist or is not pending';
    END IF;
    IF p_quantity IS NULL OR p_quantity <= 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Quantity must be greater than zero';
    END IF;
    IF NOT EXISTS (
        SELECT 1
        FROM MENU_ITEM
        WHERE Menu_Item_ID = p_menu_item_id
          AND Availability = TRUE
    ) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Menu item is unavailable';
    END IF;
    SELECT COALESCE(MAX(Line_Number), 0) + 1
    INTO v_line_number
    FROM ORDER_ITEM
    WHERE Order_ID = p_order_id;
    INSERT INTO ORDER_ITEM (
        Line_Number,
        Order_ID,
        Special_Instructions,
        Quantity,
        Menu_Item_ID
    )
    VALUES (
        v_line_number,
        p_order_id,
        p_special_instructions,
        p_quantity,
        p_menu_item_id
    );
    COMMIT;
END$$

-- 3) update order status
DROP PROCEDURE IF EXISTS UpdateOrderStatus$$
CREATE PROCEDURE UpdateOrderStatus(
    IN p_order_id INT,
    IN p_status VARCHAR(30)
)
BEGIN
    DECLARE v_status VARCHAR(30) DEFAULT NULL;
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;
    START TRANSACTION;
    SELECT Order_Status
    INTO v_status
    FROM `order`
    WHERE Order_ID = p_order_id
    FOR UPDATE;
    IF v_status IS NULL THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Order does not exist';
    END IF;
    IF p_status IS NULL OR p_status NOT IN (
        'Pending',
        'In Progress',
        'Ready',
        'Completed',
        'Cancelled'
    ) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Invalid order status';
    END IF;
    IF v_status <> p_status AND NOT (
        (v_status = 'Pending' AND p_status = 'Cancelled')
        OR
        (v_status = 'In Progress' AND p_status = 'Ready')
        OR
        (v_status = 'Ready' AND p_status IN (
            'Completed', 'In Progress'
        ))
    ) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Invalid order status transition';
    END IF;

    UPDATE `order`
    SET Order_Status = p_status
    WHERE Order_ID = p_order_id;
    COMMIT;
END$$

-- 4) get order details
DROP PROCEDURE IF EXISTS GetOrderDetails$$
CREATE PROCEDURE GetOrderDetails(
    IN p_order_id INT
)
BEGIN
    SELECT
        o.Order_ID,
        o.Order_Date_Time,
        o.Order_Status,
        o.Table_ID,
        CONCAT(c.First, ' ', c.Last) AS Customer_Name,
        oi.Line_Number,
        mi.Name AS Menu_Item,
        oi.Quantity,
        mi.Price,
        oi.Special_Instructions,
        oi.Quantity * mi.Price AS Subtotal
    FROM `ORDER` o
    JOIN CUSTOMER c
        ON o.Customer_ID = c.Customer_ID
    JOIN ORDER_ITEM oi
        ON o.Order_ID = oi.Order_ID
    JOIN MENU_ITEM mi
        ON oi.Menu_Item_ID = mi.Menu_Item_ID
    WHERE o.Order_ID = p_order_id;
END$$

-- 5) calculate the total of an order
DROP PROCEDURE IF EXISTS CalculateOrderTotal$$
CREATE PROCEDURE CalculateOrderTotal(
    IN p_order_id INT
)
BEGIN
    SELECT
        p_order_id AS Order_ID,
        COALESCE(
            SUM(oi.Quantity * mi.Price), 0
        ) AS Order_Total
    FROM ORDER_ITEM oi
    JOIN MENU_ITEM mi
        ON oi.Menu_Item_ID = mi.Menu_Item_ID
    WHERE oi.Order_ID = p_order_id;
END$$

-- 6)ASSIGN TABLE
DROP PROCEDURE IF EXISTS AssignTable$$
CREATE PROCEDURE AssignTable(
    IN p_employee_id INT,
    IN p_customer_id INT,
    IN p_table_id INT
)
BEGIN
    DECLARE v_capacity INT DEFAULT NULL;
    DECLARE v_customer_count INT;
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;
    START TRANSACTION;
    SELECT Capacity
    INTO v_capacity
    FROM RESTAURANT_TABLE
    WHERE Table_ID = p_table_id
    FOR UPDATE;
    IF v_capacity IS NULL THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Table does not exist';
    END IF;
    IF NOT EXISTS (
        SELECT 1
        FROM FOH
        WHERE Employee_ID = p_employee_id
    ) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Only FOH employees can assign tables';
    END IF;
    SELECT COUNT(*)
    INTO v_customer_count
    FROM SEATS
    WHERE Table_ID = p_table_id;
    IF v_customer_count >= v_capacity THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Table has reached maximum capacity';
    END IF;
    IF EXISTS (
        SELECT 1
        FROM SEATS
        WHERE Customer_ID = p_customer_id
    ) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Customer is already seated';
    END IF;
    INSERT INTO SEATS (
        Employee_ID,
        Customer_ID,
        Table_ID
    )
    VALUES (
        p_employee_id,
        p_customer_id,
        p_table_id
    );
    UPDATE RESTAURANT_TABLE
    SET Status = 'Occupied'
    WHERE Table_ID = p_table_id;
    COMMIT;
END$$

-- 7) unassign table
DROP PROCEDURE IF EXISTS UnassignTable$$
CREATE PROCEDURE UnassignTable(
    IN p_table_id INT
)
BEGIN
    DECLARE v_table_id INT DEFAULT NULL;
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;
    START TRANSACTION;
    SELECT Table_ID
    INTO v_table_id
    FROM RESTAURANT_TABLE
    WHERE Table_ID = p_table_id
    FOR UPDATE;
    IF v_table_id IS NULL THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Table does not exist';
    END IF;
    IF EXISTS (
        SELECT 1
        FROM `ORDER`
        WHERE Table_ID = p_table_id
          AND Order_Status IN (
              'Pending',
              'In Progress',
              'Ready'
          )
    ) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Table still has active orders';
    END IF;
    DELETE FROM SEATS
    WHERE Table_ID = p_table_id;
    UPDATE RESTAURANT_TABLE
    SET Status = 'Available'
    WHERE Table_ID = p_table_id;
    COMMIT;
END$$

-- 8) get available tables
DROP PROCEDURE IF EXISTS GetAvailableTables$$
CREATE PROCEDURE GetAvailableTables()
BEGIN
    SELECT
        Table_ID,
        Capacity,
        Status
    FROM RESTAURANT_TABLE
    WHERE Status = 'Available'
    ORDER BY Table_ID;
END

-- 9) get incoming orders
DROP PROCEDURE IF EXISTS GetIncomingOrders$$
CREATE PROCEDURE GetIncomingOrders()
BEGIN
    SELECT
        o.Order_ID,
        o.Table_ID,
        o.Order_Date_Time,
        o.Order_Status,
        oi.Line_Number,
        mi.Name AS Menu_Item,
        oi.Quantity,
        oi.Special_Instructions
    FROM `ORDER` o
    JOIN ORDER_ITEM oi
        ON o.Order_ID = oi.Order_ID
    JOIN MENU_ITEM mi
        ON oi.Menu_Item_ID = mi.Menu_Item_ID
    WHERE o.Order_Status IN (
        'Pending',
        'In Progress',
        'Ready'
    )
    ORDER BY o.Order_Date_Time, oi.Line_Number;
END$$

-- 10) restock ingredient
DROP PROCEDURE IF EXISTS RestockIngredient$$
CREATE PROCEDURE RestockIngredient(
    IN p_ingredient_id INT,
    IN p_quantity DECIMAL(12, 3)
)
BEGIN
    IF p_quantity IS NULL OR p_quantity <= 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Restock quantity must be positive';
    END IF;
    UPDATE INVENTORY_ENTRY
    SET
        Quantity_On_Hand = Quantity_On_Hand + p_quantity,
        Last_Updated = NOW()
    WHERE Ingredient_ID = p_ingredient_id;
    IF ROW_COUNT() = 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Inventory entry does not exist';
    END IF;
END$$

-- 11) get low stock ingredients
DROP PROCEDURE IF EXISTS GetLowStockIngredients$$
CREATE PROCEDURE GetLowStockIngredients()
BEGIN
    SELECT
        i.Ingredient_ID,
        i.Name AS Ingredient_Name,
        i.Unit_Of_Measure,
        inv.Quantity_On_Hand,
        inv.Reorder_Threshold,
        inv.Last_Updated
    FROM INVENTORY_ENTRY inv
    JOIN INGREDIENT i
        ON inv.Ingredient_ID = i.Ingredient_ID
    WHERE inv.Quantity_On_Hand <= inv.Reorder_Threshold
    ORDER BY
        inv.Quantity_On_Hand - inv.Reorder_Threshold;
END$$

-- 12)get full inventory
DROP PROCEDURE IF EXISTS GetInventory$$
CREATE PROCEDURE GetInventory()
BEGIN
    SELECT
        inv.Inventory_ID,
        i.Ingredient_ID,
        i.Name AS Ingredient_Name,
        i.Unit_Of_Measure,
        inv.Quantity_On_Hand,
        inv.Reorder_Threshold,
        inv.Last_Updated,
        CASE
            WHEN inv.Quantity_On_Hand = 0
                THEN 'Out of Stock'
            WHEN inv.Quantity_On_Hand <= inv.Reorder_Threshold
                THEN 'Low Stock'
            ELSE 'In Stock'
        END AS Stock_Status
    FROM INVENTORY_ENTRY inv
    JOIN INGREDIENT i
        ON inv.Ingredient_ID = i.Ingredient_ID
    ORDER BY i.Name;
END$$

-- 13) deduct inventory
DROP PROCEDURE IF EXISTS DeductInventory$$
CREATE PROCEDURE DeductInventory(
    IN p_order_id INT,
    IN p_boh_employee_id INT
)
BEGIN
    DECLARE v_status VARCHAR(30) DEFAULT NULL;
    DECLARE v_required_count INT;
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;
    START TRANSACTION;
    IF NOT EXISTS (
        SELECT 1
        FROM BOH
        WHERE Employee_ID = p_boh_employee_id
    ) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Invalid BOH employee';
    END IF;
    SELECT Order_Status
    INTO v_status
    FROM `ORDER`
    WHERE Order_ID = p_order_id
    FOR UPDATE;
    IF v_status IS NULL THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Order does not exist';
    END IF;
    IF v_status <> 'Pending' THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Only pending orders can deduct inventory';
    END IF;
    IF NOT EXISTS (
        SELECT 1
        FROM ORDER_ITEM
        WHERE Order_ID = p_order_id
    ) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Order contains no items';
    END IF;
    IF EXISTS (
        SELECT 1
        FROM ORDER_ITEM oi
        WHERE oi.Order_ID = p_order_id
          AND NOT EXISTS (
              SELECT 1
              FROM REQUIRES r
              WHERE r.Menu_Item_ID = oi.Menu_Item_ID
          )
    ) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'A menu item has no recipe';
    END IF;
    IF EXISTS (
        SELECT 1
        FROM (
            SELECT
                r.Ingredient_ID,
                SUM(
                    r.Quantity_Required * oi.Quantity
                ) AS Total_Required
            FROM ORDER_ITEM oi
            JOIN REQUIRES r
                ON oi.Menu_Item_ID = r.Menu_Item_ID
            WHERE oi.Order_ID = p_order_id
            GROUP BY r.Ingredient_ID
        ) AS required_stock
        LEFT JOIN INVENTORY_ENTRY inv
            ON required_stock.Ingredient_ID = inv.Ingredient_ID
        WHERE inv.Inventory_ID IS NULL
           OR inv.Quantity_On_Hand < required_stock.Total_Required
    ) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Insufficient inventory for this order';
    END IF;
    SELECT COUNT(DISTINCT r.Ingredient_ID)
    INTO v_required_count
    FROM ORDER_ITEM oi
    JOIN REQUIRES r
        ON oi.Menu_Item_ID = r.Menu_Item_ID
    WHERE oi.Order_ID = p_order_id;
    UPDATE INVENTORY_ENTRY inv
    JOIN (
        SELECT
            r.Ingredient_ID,
            SUM(
                r.Quantity_Required * oi.Quantity
            ) AS Total_Required
        FROM ORDER_ITEM oi
        JOIN REQUIRES r
            ON oi.Menu_Item_ID = r.Menu_Item_ID
        WHERE oi.Order_ID = p_order_id
        GROUP BY r.Ingredient_ID
    ) AS required_stock
        ON inv.Ingredient_ID = required_stock.Ingredient_ID
    SET
        inv.Quantity_On_Hand =
            inv.Quantity_On_Hand - required_stock.Total_Required,
        inv.Last_Updated = NOW()
    WHERE inv.Quantity_On_Hand >= required_stock.Total_Required;
    IF ROW_COUNT() <> v_required_count THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Insufficient inventory for this order';
    END IF;
    UPDATE `ORDER`
    SET Order_Status = 'In Progress',
        BOH_Employee_ID = p_boh_employee_id
    WHERE Order_ID = p_order_id;
    COMMIT;
END$$

-- 14)get supplier ingredients
DROP PROCEDURE IF EXISTS GetSupplierIngredients$$
CREATE PROCEDURE GetSupplierIngredients(
    IN p_supplier_id INT
)
BEGIN
    SELECT
        s.Supplier_ID,
        s.Name AS Supplier_Name,
        s.Phone,
        s.Email,
        i.Ingredient_ID,
        i.Name AS Ingredient_Name,
        i.Unit_Of_Measure
    FROM SUPPLIER s
    JOIN SUPPLIES sp
        ON s.Supplier_ID = sp.Supplier_ID
    JOIN INGREDIENT i
        ON sp.Ingredient_ID = i.Ingredient_ID
    WHERE s.Supplier_ID = p_supplier_id;
END$$

-- 15) get daily sales
DROP PROCEDURE IF EXISTS GetDailySales$$
CREATE PROCEDURE GetDailySales(
    IN p_date DATE
)
BEGIN
    SELECT
        p_date AS Sales_Date,
        COUNT(DISTINCT o.Order_ID)
            AS Total_Orders,
        COALESCE(SUM(oi.Quantity), 0)
            AS Total_Items_Sold,
        COALESCE(
            SUM(oi.Quantity * mi.Price), 0
        ) AS Total_Sales
    FROM `ORDER` o
    JOIN ORDER_ITEM oi
        ON o.Order_ID = oi.Order_ID
    JOIN MENU_ITEM mi
        ON oi.Menu_Item_ID = mi.Menu_Item_ID
    WHERE o.Order_Date_Time >= p_date
      AND o.Order_Date_Time < DATE_ADD(p_date, INTERVAL 1 DAY)
      AND o.Order_Status = 'Completed';
END$$

-- 16)GET DASHBOARD STATISTICS
DROP PROCEDURE IF EXISTS GetDashboardStatistics$$
CREATE PROCEDURE GetDashboardStatistics()
BEGIN
    SELECT
        (
            SELECT COUNT(*)
            FROM `ORDER`
            WHERE Order_Date_Time >= CURDATE()
              AND Order_Date_Time < CURDATE() + INTERVAL 1 DAY
        ) AS Orders_Today,
        (
            SELECT COUNT(*)
            FROM `ORDER`
            WHERE Order_Status IN (
                'Pending',
                'In Progress',
                'Ready'
            )
        ) AS Active_Orders,
        (
            SELECT COUNT(*)
            FROM RESTAURANT_TABLE
            WHERE Status = 'Available'
        ) AS Available_Tables,
        (
            SELECT COUNT(*)
            FROM RESTAURANT_TABLE
            WHERE Status = 'Occupied'
        ) AS Occupied_Tables,
        (
            SELECT COUNT(*)
            FROM INVENTORY_ENTRY
            WHERE Quantity_On_Hand <= Reorder_Threshold
        ) AS Low_Stock_Ingredients,
        (
            SELECT COALESCE(
                SUM(oi.Quantity * mi.Price), 0
            )
            FROM `ORDER` o
            JOIN ORDER_ITEM oi
                ON o.Order_ID = oi.Order_ID
            JOIN MENU_ITEM mi
                ON oi.Menu_Item_ID = mi.Menu_Item_ID
            WHERE o.Order_Status = 'Completed'
              AND o.Order_Date_Time >= CURDATE()
              AND o.Order_Date_Time < CURDATE() + INTERVAL 1 DAY
        ) AS Sales_Today;
END$$

DELIMITER ;
