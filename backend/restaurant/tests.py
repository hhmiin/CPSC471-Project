import json
from unittest.mock import patch, Mock
from django.test import SimpleTestCase, RequestFactory
from django.urls import resolve, reverse
from . import views
from .decorators import role_required

#url tests
class URLTests(SimpleTestCase):
    def test_health_url(self):
        url = reverse("restaurant:health_check")
        self.assertEqual(url, "/api/health/")
        self.assertEqual(
            resolve(url).func,
            views.health_check
        )

    def test_menu_url(self):
        self.assertEqual(
            reverse("restaurant:menu"),
            "/api/menu/"
        )

    def test_orders_url(self):
        self.assertEqual(
            reverse("restaurant:orders"),
            "/api/orders/"
        )

    def test_inventory_url(self):
        self.assertEqual(
            reverse("restaurant:inventory"),
            "/api/inventory/"
        )

    def test_order_detail_url(self):
        self.assertEqual(
            reverse(
                "restaurant:order_detail",
                args=[1]
            ),
            "/api/orders/1/"
        )

    def test_login_url(self):
        self.assertEqual(
            reverse("restaurant:login"),
            "/api/auth/login/"
        )

    def test_dashboard_url(self):
        self.assertEqual(
            reverse("restaurant:dashboard"),
            "/api/dashboard/"
        )

#tests for json responses
class ResponseTests(SimpleTestCase):
    def test_success_response(self):
        response = views.success_response(
            data={"name": "Test"},
            message="Success"
        )
        content = json.loads(response.content)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(content["success"])
        self.assertEqual(content["data"]["name"], "Test")

    def test_error_response(self):
        response = views.error_response(
            "Invalid request",
            400
        )
        content = json.loads(response.content)
        self.assertEqual(response.status_code, 400)
        self.assertFalse(content["success"])
        self.assertEqual(
            content["error"],
            "Invalid request"
        )

    def test_created_response(self):
        response = views.success_response(
            data={"id": 1},
            status=201
        )
        self.assertEqual(response.status_code, 201)

#remaining tests for request validation authentication and permissions

class RequestValidationTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def test_valid_json(self):
        request = self.factory.post(
            "/api/menu/",
            data=json.dumps({
                "name": "Burger",
                "price": 12.99
            }),
            content_type="application/json"
        )
        data = views.get_request_data(request)
        self.assertEqual(data["name"], "Burger")

    def test_invalid_json(self):
        request = self.factory.post(
            "/api/menu/",
            data="invalid json",
            content_type="application/json"
        )
        with self.assertRaises(ValueError):
            views.get_request_data(request)

    def test_json_array_rejected(self):
        request = self.factory.post(
            "/api/menu/",
            data=json.dumps([1, 2, 3]),
            content_type="application/json"
        )
        with self.assertRaises(ValueError):
            views.get_request_data(request)

#AUTHENTICATION AND PERMISSION TESTS
class PermissionTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def test_unauthenticated_employee(self):
        request = self.factory.get("/api/menu/")
        request.session = {}
        response = views.menu_view(request)
        self.assertEqual(response.status_code, 401)

    @patch("restaurant.decorators.get_employee_role")
    @patch("restaurant.decorators.Employee.objects.get")
    def test_management_permission(
        self,
        mock_employee,
        mock_role
    ):
        mock_employee.return_value = Mock(email="employee@example.com")
        mock_role.return_value = "Management"
        request = self.factory.get("/api/dashboard/")
        request.session = {"employee_id": 1}
        request.user = Mock(
            is_authenticated=True,
            is_active=True,
            username="employee@example.com"
        )

        @role_required("Management")
        def protected_view(request):
            return views.success_response()
        response = protected_view(request)
        self.assertEqual(response.status_code, 200)

    @patch("restaurant.decorators.get_employee_role")
    @patch("restaurant.decorators.Employee.objects.get")
    def test_foh_cannot_access_management(
        self,
        mock_employee,
        mock_role
    ):
        mock_employee.return_value = Mock(email="employee@example.com")
        mock_role.return_value = "FOH"
        request = self.factory.get("/api/dashboard/")
        request.session = {"employee_id": 1}
        request.user = Mock(
            is_authenticated=True,
            is_active=True,
            username="employee@example.com"
        )
        @role_required("Management")
        def protected_view(request):
            return views.success_response()
        response = protected_view(request)
        self.assertEqual(response.status_code, 403)

    @patch("restaurant.decorators.get_employee_role")
    @patch("restaurant.decorators.Employee.objects.get")
    def test_boh_cannot_access_foh(
        self,
        mock_employee,
        mock_role
    ):
        mock_employee.return_value = Mock(email="employee@example.com")
        mock_role.return_value = "BOH"
        request = self.factory.get("/api/customers/")
        request.session = {"employee_id": 2}
        request.user = Mock(
            is_authenticated=True,
            is_active=True,
            username="employee@example.com"
        )
        @role_required("FOH")
        def protected_view(request):
            return views.success_response()
        response = protected_view(request)
        self.assertEqual(response.status_code, 403)
    #reject requests without an authenticated Django user
    def test_session_without_authenticated_user(self):
        request = self.factory.get("/api/menu/")
        request.session = {"employee_id": 1}
        request.user = Mock(
            is_authenticated=False,
            is_active=False
        )
        response = views.menu_view(request)
        self.assertEqual(response.status_code, 401)

    #reject inactive employee accounts
    def test_inactive_employee(self):
        request = self.factory.get("/api/menu/")
        request.session = {"employee_id": 1}
        request.user = Mock(
            is_authenticated=True,
            is_active=False,
            username="employee@example.com"
        )
        response = views.menu_view(request)
        self.assertEqual(response.status_code, 401)

    #reject a user who does not match the employee record
    @patch("restaurant.decorators.Employee.objects.get")
    def test_employee_identity_mismatch(self, mock_employee):
        mock_employee.return_value = Mock(
            email="employee@example.com"
        )
        request = self.factory.get("/api/menu/")
        request.session = Mock()
        request.session.get.return_value = 1
        request.user = Mock(
            is_authenticated=True,
            is_active=True,
            username="different@example.com"
        )
        response = views.menu_view(request)
        self.assertEqual(response.status_code, 401)
        request.session.flush.assert_called_once()

    #reject employees who have not been assigned a role
    @patch("restaurant.decorators.get_employee_role")
    @patch("restaurant.decorators.Employee.objects.get")
    def test_unassigned_employee(
        self,
        mock_employee,
        mock_role
    ):
        mock_employee.return_value = Mock(
            email="employee@example.com"
        )
        mock_role.return_value = None
        request = self.factory.get("/api/menu/")
        request.session = {"employee_id": 1}
        request.user = Mock(
            is_authenticated=True,
            is_active=True,
            username="employee@example.com"
        )
        response = views.menu_view(request)
        self.assertEqual(response.status_code, 403)
        
#api tests for menu
class MenuTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()
    @patch("restaurant.views.services.get_menu")
    @patch("restaurant.decorators.get_employee_role")
    @patch("restaurant.decorators.Employee.objects.get")
    def test_get_menu(
        self,
        mock_employee,
        mock_role,
        mock_menu
    ):
        mock_employee.return_value = Mock(email="employee@example.com")
        mock_role.return_value = "FOH"
        mock_menu.return_value = [
            {
                "menu_item_id": 1,
                "name": "Burger",
                "price": "12.99",
                "availability": True
            }
        ]
        request = self.factory.get("/api/menu/")
        request.session = {"employee_id": 1}
        request.user = Mock(
            is_authenticated=True,
            is_active=True,
            username="employee@example.com"
        )
        response = views.menu_view(request)
        content = json.loads(response.content)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            content["data"][0]["name"],
            "Burger"
        )

#restaurant table api tests
class TableTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    @patch("restaurant.views.services.get_tables")
    @patch("restaurant.decorators.get_employee_role")
    @patch("restaurant.decorators.Employee.objects.get")
    def test_get_tables(
        self,
        mock_employee,
        mock_role,
        mock_tables
    ):
        mock_employee.return_value = Mock(email="employee@example.com")
        mock_role.return_value = "FOH"
        mock_tables.return_value = [
            {
                "table_id": 1,
                "capacity": 4,
                "status": "Available"
            }
        ]
        request = self.factory.get("/api/tables/")
        request.session = {"employee_id": 1}
        request.user = Mock(
            is_authenticated=True,
            is_active=True,
            username="employee@example.com"
        )
        response = views.tables_view(request)
        content = json.loads(response.content)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            content["data"][0]["status"],
            "Available"
        )

#check health
class HealthCheckTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    @patch("django.db.connection.ensure_connection")
    def test_health_check(self, mock_connection):
        request = self.factory.get("/api/health/")
        response = views.health_check(request)
        content = json.loads(response.content)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            content["data"]["backend"],
            "Running"
        )
        self.assertEqual(
            content["data"]["database"],
            "Connected"
        )
        mock_connection.assert_called_once()

#ingredient and supplier url tests
class IngredientSupplierURLTests(SimpleTestCase):
    def test_ingredient_detail_url(self):
        url = reverse(
            "restaurant:ingredient_detail",
            args=[1]
        )
        self.assertEqual(url, "/api/ingredients/1/")
        self.assertEqual(
            resolve(url).func,
            views.ingredient_detail
        )

    def test_ingredient_suppliers_url(self):
        url = reverse(
            "restaurant:ingredient_suppliers",
            args=[1]
        )
        self.assertEqual(url, "/api/ingredients/1/suppliers/")
        self.assertEqual(
            resolve(url).func,
            views.ingredient_suppliers_view
        )

    def test_supplier_ingredient_detail_url(self):
        url = reverse(
            "restaurant:supplier_ingredient_detail",
            args=[2, 1]
        )
        self.assertEqual(url, "/api/suppliers/2/ingredients/1/")
        self.assertEqual(
            resolve(url).func,
            views.supplier_ingredient_detail
        )

#ingredient api tests
class IngredientTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    @patch("restaurant.views.services.get_ingredient")
    @patch("restaurant.decorators.get_employee_role")
    @patch("restaurant.decorators.Employee.objects.get")
    def test_boh_can_view_ingredient(
        self,
        mock_employee,
        mock_role,
        mock_ingredient
    ):
        mock_employee.return_value = Mock(email="employee@example.com")
        mock_role.return_value = "BOH"
        mock_ingredient.return_value = Mock(
            ingredient_id=1,
            unit_of_measure="kg",
        )
        mock_ingredient.return_value.name = "Cheese"
        request = self.factory.get("/api/ingredients/1/")
        request.session = {"employee_id": 2}
        request.user = Mock(
            is_authenticated=True,
            is_active=True,
            username="employee@example.com"
        )
        response = views.ingredient_detail(request, 1)
        content = json.loads(response.content)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            content["data"]["name"],
            "Cheese"
        )

    @patch("restaurant.decorators.get_employee_role")
    @patch("restaurant.decorators.Employee.objects.get")
    def test_boh_cannot_delete_ingredient(
        self,
        mock_employee,
        mock_role
    ):
        mock_employee.return_value = Mock(email="employee@example.com")
        mock_role.return_value = "BOH"
        request = self.factory.delete("/api/ingredients/1/")
        request.session = {"employee_id": 2}
        request.user = Mock(
            is_authenticated=True,
            is_active=True,
            username="employee@example.com"
        )
        response = views.ingredient_detail(request, 1)
        self.assertEqual(response.status_code, 403)

    @patch("restaurant.views.services.delete_ingredient")
    @patch("restaurant.decorators.get_employee_role")
    @patch("restaurant.decorators.Employee.objects.get")
    def test_delete_ingredient_used_in_recipe(
        self,
        mock_employee,
        mock_role,
        mock_delete
    ):
        mock_employee.return_value = Mock(email="employee@example.com")
        mock_role.return_value = "Management"
        mock_delete.side_effect = ValueError(
            "Ingredient is used in a recipe"
        )
        request = self.factory.delete("/api/ingredients/1/")
        request.session = {"employee_id": 1}
        request.user = Mock(
            is_authenticated=True,
            is_active=True,
            username="employee@example.com"
        )
        response = views.ingredient_detail(request, 1)
        self.assertEqual(response.status_code, 400)

    @patch("restaurant.views.services.delete_ingredient")
    @patch("restaurant.decorators.get_employee_role")
    @patch("restaurant.decorators.Employee.objects.get")
    def test_delete_missing_ingredient(
        self,
        mock_employee,
        mock_role,
        mock_delete
    ):
        mock_employee.return_value = Mock(email="employee@example.com")
        mock_role.return_value = "Management"
        mock_delete.return_value = 0
        request = self.factory.delete("/api/ingredients/99/")
        request.session = {"employee_id": 1}
        request.user = Mock(
            is_authenticated=True,
            is_active=True,
            username="employee@example.com"
        )
        response = views.ingredient_detail(request, 99)
        self.assertEqual(response.status_code, 404)
        
#supplier api tests
class SupplierTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    @patch("restaurant.views.services.get_supplier")
    @patch("restaurant.decorators.get_employee_role")
    @patch("restaurant.decorators.Employee.objects.get")
    def test_management_can_view_supplier(
        self,
        mock_employee,
        mock_role,
        mock_supplier
    ):
        mock_employee.return_value = Mock(email="employee@example.com")
        mock_role.return_value = "Management"
        mock_supplier.return_value = {
            "supplier_id":1,
            "name": "Prarie Food Supply",
            "addresses": ["1 A st"],
            "ingredients": []
        }
        request = self.factory.get("/api/suppliers/1/")
        request.session = {"employee_id": 1}
        request.user = Mock(
            is_authenticated=True,
            is_active=True,
            username="employee@example.com"
        )
        response = views.supplier_detail(request, 1)
        content = json.loads(response.content)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            content["data"]["name"],
            "Prarie Food Supply"
        )

    @patch("restaurant.views.services.add_supplier_address")
    @patch("restaurant.decorators.get_employee_role")
    @patch("restaurant.decorators.Employee.objects.get")
    def test_add_supplier_address(
        self,
        mock_employee,
        mock_role,
        mock_add
    ):
        mock_employee.return_value = Mock(email="employee@example.com")
        mock_role.return_value = "Management"
        request = self.factory.post(
            "/api/suppliers/1/addresses/",
            data=json.dumps({"address": "3 C St"}),
            content_type="application/json"
        )
        request.session = {"employee_id": 1}
        request.user = Mock(
            is_authenticated=True,
            is_active=True,
            username="employee@example.com"
        )
        response = views.supplier_addresses_view(request, 1)
        self.assertEqual(response.status_code, 201)
        mock_add.assert_called_once_with(
            supplier_id=1,
            address="3 C St"
        )

    @patch("restaurant.views.services.remove_supplier_address")
    @patch("restaurant.decorators.get_employee_role")
    @patch("restaurant.decorators.Employee.objects.get")
    def test_cannot_remove_last_address(
        self,
        mock_employee,
        mock_role,
        mock_remove
    ):
        mock_employee.return_value = Mock(email="employee@example.com")
        mock_role.return_value = "Management"
        mock_remove.side_effect = ValueError(
            "supplier must have at leat one address"
    )
        request = self.factory.delete(
            "/api/suppliers/1/addresses/",
            data=json.dumps({"address": "1 A St"}),
            content_type="application/json"
        )
        request.session = {"employee_id": 1}
        request.user = Mock(
            is_authenticated=True,
            is_active=True,
            username="employee@example.com"
        )
        response = views.supplier_addresses_view(request, 1)
        self.assertEqual(response.status_code, 400)

    @patch("restaurant.decorators.get_employee_role")
    @patch("restaurant.decorators.Employee.objects.get")
    def test_foh_cannot_delete_supplier(
        self,
        mock_employee,
        mock_role
    ):
        mock_employee.return_value = Mock(email="employee@example.com")
        mock_role.return_value = "FOH"
        request = self.factory.delete("/api/suppliers/1/")
        request.session = {"employee_id": 3}
        request.user = Mock(
            is_authenticated=True,
            is_active=True,
            username="employee@example.com"
        )
        response = views.supplier_detail(request, 1)
        self.assertEqual(response.status_code, 403)

#order service test
class OrderServiceTests(SimpleTestCase):
    @patch("restaurant.services.call_procedure")
    def test_start_order(self, mock_procedure):
        from restaurant.services import start_order
        start_order(1, 3)
        mock_procedure.assert_called_once_with(
            "DeductInventory",
            [1, 3]
        )