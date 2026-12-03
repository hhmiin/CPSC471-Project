from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from django.views.decorators.csrf import ensure_csrf_cookie

urlpatterns = [
    #django administration
    path("admin/", admin.site.urls),

    #home page
    path(
        "",
        ensure_csrf_cookie(
            TemplateView.as_view(template_name="index.html")
        ),
        name="home"
    ),
    path(
        "index.html",
        ensure_csrf_cookie(
            TemplateView.as_view(template_name="index.html")
        ),
        name="index"
    ),

    #ORDERS PAGE
    path(
        "orders.html",
        ensure_csrf_cookie(
            TemplateView.as_view(template_name="orders.html")
        ),
        name="orders"
    ),

    #create and update orders page
    path(
        "updateOrder.html",
        ensure_csrf_cookie(
            TemplateView.as_view(template_name="updateOrder.html")
        ),
        name="update_order"
    ),

    #inventory page
    path(
        "inventory.html",
        ensure_csrf_cookie(
            TemplateView.as_view(template_name="inventory.html")
        ),
        name="inventory"
    ),

    #MENU PAHE
    path(
        "menu.html",
        ensure_csrf_cookie(
            TemplateView.as_view(template_name="menu.html")
        ),
        name="menu"
    ),

    #dashboard page
    path(
        "dashboard.html",
        ensure_csrf_cookie(
            TemplateView.as_view(template_name="dashboard.html")
        ),
        name="dashboard"
    ),

    #restaurant api endpoints
    path("api/", include("restaurant.urls")),
]
