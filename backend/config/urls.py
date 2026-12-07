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

    #MENU PAGE
    path(
        "menu.html",
        ensure_csrf_cookie(
            TemplateView.as_view(template_name="menu.html")
        ),
        name="menu"
    ),

    #admin page
    path(
        "admin.html",
        ensure_csrf_cookie(
            TemplateView.as_view(template_name="admin.html")
        ),
        name="admin"
    ),

    #login page
    path(
        "login.html",
        ensure_csrf_cookie(
            TemplateView.as_view(template_name="login.html")
        ),
        name="login"
    ),

    #signup page
    path(
        "signup.html",
        ensure_csrf_cookie(
            TemplateView.as_view(template_name="signup.html")
        ),
        name="signup"
    ),

    # recipes page
    path(
        "recipes.html",
        ensure_csrf_cookie(
            TemplateView.as_view(template_name="recipes.html")
        ),
        name="recipes"
    ),

    #restaurant api endpoints
    path("api/", include("restaurant.urls")),
]
