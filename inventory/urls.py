from django.urls import path

from . import views

app_name = "inventory"

urlpatterns = [
    path("", views.asset_list, name="asset_list"),
    path("register/", views.asset_create, name="asset_create"),
    path("<int:pk>/", views.asset_detail, name="asset_detail"),
    path("<int:pk>/edit/", views.asset_update, name="asset_update"),
]
